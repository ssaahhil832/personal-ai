from fastapi import APIRouter, HTTPException, Request
from app.models.schemas import CommandRequest, CommandResponse
from app.core.ai_orchestrator import AIOrchestrator
from app.utils.helpers import timestamp

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _get_orch(request: Request) -> AIOrchestrator:
    return request.app.state.orchestrator


@router.post("/command", response_model=CommandResponse)
async def process_command(request: Request, cmd: CommandRequest):
    orchestrator = _get_orch(request)
    if not cmd.text:
        raise HTTPException(400, "Command text is required")

    result = await orchestrator.process_text_command(
        text=cmd.text,
        session_id=cmd.session_id,
        require_confirmation=cmd.require_confirmation,
    )

    return CommandResponse(
        id=result["id"],
        text=result["text"],
        intent=result.get("intent"),
        status=result["status"],
        execution_plan=result.get("execution_plan"),
        result=result.get("result"),
        duration_ms=result.get("duration_ms"),
        risk_level=result.get("risk_level", "low"),
        requires_confirmation=result.get("requires_confirmation", False),
        confirmation_message=result.get("confirmation_message"),
        created_at=result.get("created_at", timestamp()),
    )


@router.post("/confirm/{command_id}")
async def confirm_command(request: Request, command_id: str):
    orchestrator = _get_orch(request)
    result = await orchestrator.confirm_command(command_id)
    return result


@router.post("/cancel/{command_id}")
async def cancel_command(command_id: str):
    from app.models.database import db
    db.execute("UPDATE commands SET status = 'cancelled' WHERE id = ?", (command_id,))
    db.commit()
    return {"status": "cancelled", "id": command_id}
