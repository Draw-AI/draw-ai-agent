"""
Custom Memory Session for OpenAI Agent SDK

This module provides a custom memory session implementation that extends
the OpenAI Agents SDK SQLAlchemySession to provide optimized memory usage
for long conversations with automatic limitation to recent conversation items.
"""

import json
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine
from agents.extensions.memory.sqlalchemy_session import SQLAlchemySession, TResponseInputItem
from src.app.core.logging import logger
from src.db.database import async_engine


class CustomMemorySession(SQLAlchemySession):
    """
    Custom memory session for agents with limited conversation history.

    This class extends the OpenAI Agents SDK SQLAlchemySession to provide:
    - Automatic limitation to latest N conversation items
    - Filtering of function calls to reduce context cognitive load
    - Optimized memory usage for long conversations
    - Agent-specific session management

    Features:
    - Inherits all SQLAlchemySession functionality (full storage)
    - Overrides get_items() to filter out function_call and function_call_output
    - Maintains full conversation history in database for auditing
    - Only returns user/assistant messages for context
    """

    DEFAULT_MEMORY_LIMIT = 100

    # Message types to filter out when retrieving for context
    FILTERED_TYPES = {"function_call", "function_call_output"}

    def __init__(
        self,
        session_id: str,
        engine: AsyncEngine,
        memory_limit: int = DEFAULT_MEMORY_LIMIT,
        create_tables: bool = False,
        filter_function_calls: bool = True,
    ):
        """
        Initialize Custom Memory Session.

        Args:
            session_id: Unique identifier for the conversation session
            engine: SQLAlchemy AsyncEngine instance
            memory_limit: Maximum number of recent user/assistant items to return (default: 100)
            create_tables: Whether to create tables if they don't exist (default: False)
            filter_function_calls: Whether to filter out function calls from get_items() (default: True)
        """
        # Initialize parent with custom table prefix
        super().__init__(
            session_id=session_id,
            engine=engine,
            create_tables=create_tables,
        )

        self.memory_limit = memory_limit
        self.filter_function_calls = filter_function_calls

    def _is_function_call_item(self, item: TResponseInputItem) -> bool:
        """
        Check if an item is a function call or function call output.

        Args:
            item: The conversation item to check

        Returns:
            True if the item is a function call type, False otherwise
        """
        if isinstance(item, dict):
            item_type = item.get("type", "")
            return item_type in self.FILTERED_TYPES
        return False

    async def get_items(self, limit: Optional[int] = None) -> List[TResponseInputItem]:
        """
        Get recent conversation items in chronological order, filtering out function calls.

        This method filters out function_call and function_call_output items to reduce
        context cognitive load. The full history (including function calls) is preserved
        in the database via add_items().

        Args:
            limit: Number of recent user/assistant messages to fetch. If None, uses self.memory_limit

        Returns:
            List of conversation items in chronological order (oldest first),
            excluding function call items

        Note:
            - Fetches extra items from DB to compensate for filtered function calls
            - Returns only user messages and assistant responses
            - Full history including function calls is still stored in DB
        """
        effective_limit = limit if limit is not None else self.memory_limit

        logger.debug(f"Getting {effective_limit} recent conversation items (filtering function calls)")

        await self._ensure_tables()

        async with self._session_factory() as sess:
            if self.filter_function_calls:
                # Fetch more items to account for function calls that will be filtered
                # Multiplier of 3x should be sufficient (user + function_call + function_output + assistant)
                fetch_limit = effective_limit * 3

                stmt = (
                    select(self._messages.c.message_data)
                    .where(self._messages.c.session_id == self.session_id)
                    .order_by(self._messages.c.created_at.desc())
                    .limit(fetch_limit)
                )

                result = await sess.execute(stmt)
                rows: List[str] = [row[0] for row in result.all()]

                # Reverse to get chronological order (oldest first)
                rows.reverse()

                # Deserialize and filter items
                filtered_items: List[TResponseInputItem] = []
                for raw in rows:
                    try:
                        item = await self._deserialize_item(raw)
                        # Skip function call items
                        if not self._is_function_call_item(item):
                            filtered_items.append(item)
                            # Stop once we have enough items
                            if len(filtered_items) >= effective_limit:
                                break
                    except json.JSONDecodeError:
                        logger.warning(f"Skipping corrupted message in session {self.session_id}")
                        continue

                logger.debug(f"Retrieved {len(filtered_items)} conversation items (filtered from {len(rows)} total)")
                return filtered_items
            else:
                # No filtering - return all items up to limit
                stmt = (
                    select(self._messages.c.message_data)
                    .where(self._messages.c.session_id == self.session_id)
                    .order_by(self._messages.c.created_at.desc())
                    .limit(effective_limit)
                )

                result = await sess.execute(stmt)
                rows: List[str] = [row[0] for row in result.all()]

                rows.reverse()

                items: List[TResponseInputItem] = []
                for raw in rows:
                    try:
                        item = await self._deserialize_item(raw)
                        items.append(item)
                    except json.JSONDecodeError:
                        logger.warning(f"Skipping corrupted message in session {self.session_id}")
                        continue

                logger.debug(f"Retrieved {len(items)} conversation items")
                return items


async def get_or_create_memory_session(
    session_id: str,
    filter_function_calls: bool = True,
    memory_limit: int = CustomMemorySession.DEFAULT_MEMORY_LIMIT,
) -> CustomMemorySession:
    """
    Get or create a memory session for the given session ID.

    This function utilizes the existing database engine from your codebase
    to create a CustomMemorySession instance.

    Args:
        session_id: Unique identifier for the conversation session
        filter_function_calls: Whether to filter out function calls from get_items() (default: True)
        memory_limit: Maximum number of recent items to return (default: 100)

    Returns:
        CustomMemorySession instance
    """
    # Use the existing async engine from your database setup
    engine = async_engine

    session = CustomMemorySession(
        session_id=session_id,
        engine=engine,
        create_tables=True,
        filter_function_calls=filter_function_calls,
        memory_limit=memory_limit,
    )

    logger.info(f"Memory session created/retrieved for: {session_id} (filter_function_calls={filter_function_calls})")
    return session
