from fastapi import APIRouter
from app.models.schemas import WorkflowCreate
from app.services.memory.memory_manager import MemoryManager

router = APIRouter(prefix="/api/workflows", tags=["workflows"])
memory = MemoryManager()


@router.get("/")
async def list_workflows():
    from app.services.memory.workflow_memory import WorkflowMemory
    wm = WorkflowMemory(memory)
    return await wm.list_workflows()


@router.post("/")
async def create_workflow(wf: WorkflowCreate):
    return await memory.save_workflow(
        name=wf.name,
        description=wf.description or "",
        steps=[s.dict() for s in wf.steps],
        triggers=wf.triggers,
    )


@router.delete("/{workflow_id}")
async def delete_workflow(workflow_id: str):
    from app.services.memory.workflow_memory import WorkflowMemory
    wm = WorkflowMemory(memory)
    success = await wm.delete_workflow(workflow_id)
    return {"success": success}


@router.get("/{name}")
async def get_workflow(name: str):
    from app.services.memory.workflow_memory import WorkflowMemory
    wm = WorkflowMemory(memory)
    return await wm.get_workflow(name)
