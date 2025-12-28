from fastapi import APIRouter
from .agent import router as agent_router

router = APIRouter(prefix="/api")
router.include_router(agent_router)

__all__ = ["router"]
