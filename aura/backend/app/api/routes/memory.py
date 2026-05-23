from fastapi import APIRouter
from app.models.schemas import PreferenceCreate
from app.services.memory.memory_manager import MemoryManager

router = APIRouter(prefix="/api/memory", tags=["memory"])
memory = MemoryManager()


@router.get("/preferences")
async def get_preferences():
    return await memory.search("", top_k=100)


@router.get("/preferences/{key}")
async def get_preference(key: str):
    return await memory.get_preference(key)


@router.post("/preferences")
async def store_preference(pref: PreferenceCreate):
    success = await memory.store_preference(pref.key, pref.value, {"category": pref.category})
    return {"success": success}


@router.get("/commands/recent")
async def recent_commands(limit: int = 20):
    return await memory.get_recent_commands(limit)


@router.get("/stats")
async def usage_stats():
    return await memory.get_usage_stats()
