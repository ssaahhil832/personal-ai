from typing import Optional, Any

from app.services.memory.memory_manager import MemoryManager
from app.utils.helpers import generate_id
from app.utils.logger import aura_logger


class WorkflowMemory:
    def __init__(self, memory_manager: MemoryManager):
        self.memory = memory_manager
        self.logger = aura_logger

    async def learn_workflow(self, command_text: str, steps: list[dict]) -> dict:
        name = self._generate_workflow_name(command_text)
        return await self.memory.save_workflow(
            name=name,
            description=f"Auto-learned from: {command_text}",
            steps=steps,
            triggers=[command_text.lower()],
        )

    async def get_workflow(self, name: str) -> Optional[dict]:
        workflows = await self.memory.find_matching_workflows(name)
        return workflows[0] if workflows else None

    async def list_workflows(self) -> list[dict]:
        from app.models.database import db
        try:
            return db.fetch_all(
                "SELECT id, name, description, usage_count, last_used_at, created_at FROM memory_workflows ORDER BY usage_count DESC"
            )
        except Exception as e:
            self.logger.error(f"Failed to list workflows: {e}")
            return []

    async def delete_workflow(self, workflow_id: str) -> bool:
        from app.models.database import db
        try:
            db.execute("DELETE FROM memory_workflows WHERE id = ?", (workflow_id,))
            db.commit()
            return True
        except Exception as e:
            self.logger.error(f"Failed to delete workflow: {e}")
            return False

    def _generate_workflow_name(self, text: str) -> str:
        words = text.lower().split()
        key_words = [w for w in words if len(w) > 3][:3]
        if key_words:
            return "_".join(key_words)
        return f"workflow_{generate_id()[:6]}"
