import json
from datetime import datetime
from typing import Optional, Any

from app.models.database import db
from app.utils.helpers import generate_id, timestamp
from app.utils.logger import aura_logger


class MemoryManager:
    def __init__(self):
        self.logger = aura_logger
        self.logger.info("Memory manager initialized")

    async def store_preference(self, key: str, value: str, metadata: Optional[dict] = None) -> bool:
        try:
            existing = db.fetch_one(
                "SELECT id FROM memory_preferences WHERE key = ?", (key,)
            )
            data = json.dumps({"value": value, **(metadata or {})})
            if existing:
                db.execute(
                    "UPDATE memory_preferences SET value = ?, updated_at = ?, confidence = MIN(confidence + 0.1, 1.0) WHERE key = ?",
                    (data, timestamp(), key),
                )
            else:
                db.execute(
                    "INSERT INTO memory_preferences (id, key, value, category, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (generate_id(), key, data, metadata.get("category", "general") if metadata else "general", timestamp(), timestamp()),
                )
            db.commit()
            self.logger.debug(f"Stored preference: {key}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to store preference: {e}")
            return False

    async def get_preference(self, key: str) -> Optional[dict]:
        try:
            result = db.fetch_one(
                "SELECT * FROM memory_preferences WHERE key = ?", (key,)
            )
            if result:
                result["value"] = json.loads(result["value"]) if isinstance(result["value"], str) else result["value"]
                return result
            return None
        except Exception as e:
            self.logger.error(f"Failed to get preference: {e}")
            return None

    async def search(self, query: str, top_k: int = 5) -> list[dict]:
        try:
            results = db.fetch_all(
                "SELECT * FROM memory_preferences WHERE key LIKE ? OR value LIKE ? ORDER BY confidence DESC LIMIT ?",
                (f"%{query}%", f"%{query}%", top_k),
            )
            for r in results:
                if isinstance(r.get("value"), str):
                    try:
                        r["value"] = json.loads(r["value"])
                    except (json.JSONDecodeError, TypeError):
                        pass
            return results
        except Exception as e:
            self.logger.error(f"Memory search failed: {e}")
            return []

    async def store_command_history(self, command_text: str, intent: str, result: str) -> bool:
        try:
            key = f"cmd:{intent}:{generate_id()[:8]}"
            data = json.dumps({"command": command_text, "intent": intent, "result": result})
            db.execute(
                "INSERT INTO memory_preferences (id, key, value, category) VALUES (?, ?, ?, ?)",
                (generate_id(), key, data, "command_history"),
            )
            db.commit()
            return True
        except Exception as e:
            self.logger.error(f"Failed to store command history: {e}")
            return False

    async def find_matching_workflows(self, text: str) -> list[dict]:
        try:
            results = db.fetch_all(
                "SELECT * FROM memory_workflows WHERE ? LIKE '%' || name || '%' OR ? LIKE '%' || description || '%' ORDER BY usage_count DESC LIMIT 3",
                (text, text),
            )
            for r in results:
                if isinstance(r.get("steps"), str):
                    r["steps"] = json.loads(r["steps"])
                if isinstance(r.get("triggers"), str):
                    r["triggers"] = json.loads(r["triggers"])
            return results
        except Exception as e:
            self.logger.error(f"Workflow search failed: {e}")
            return []

    async def save_workflow(self, name: str, description: str, steps: list[dict], triggers: Optional[list[str]] = None) -> dict:
        try:
            existing = db.fetch_one(
                "SELECT id FROM memory_workflows WHERE name = ?", (name,)
            )
            if existing:
                db.execute(
                    "UPDATE memory_workflows SET description = ?, steps = ?, triggers = ?, updated_at = ? WHERE id = ?",
                    (description, json.dumps(steps), json.dumps(triggers or []), timestamp(), existing["id"]),
                )
                db.commit()
                return {"success": True, "id": existing["id"], "message": f"Updated workflow: {name}"}

            wid = generate_id()
            db.execute(
                "INSERT INTO memory_workflows (id, name, description, steps, triggers) VALUES (?, ?, ?, ?, ?)",
                (wid, name, description, json.dumps(steps), json.dumps(triggers or [])),
            )
            db.commit()
            self.logger.info(f"Saved workflow: {name}")
            return {"success": True, "id": wid, "message": f"Saved workflow: {name}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def increment_workflow_usage(self, workflow_id: str) -> bool:
        try:
            db.execute(
                "UPDATE memory_workflows SET usage_count = usage_count + 1, last_used_at = ? WHERE id = ?",
                (timestamp(), workflow_id),
            )
            db.commit()
            return True
        except Exception as e:
            return False

    async def get_recent_commands(self, limit: int = 20) -> list[dict]:
        try:
            return db.fetch_all(
                "SELECT id, text, intent, status, duration_ms, created_at FROM commands ORDER BY created_at DESC LIMIT ?",
                (limit,),
            )
        except Exception as e:
            self.logger.error(f"Failed to get recent commands: {e}")
            return []

    async def get_usage_stats(self) -> dict:
        try:
            total = db.fetch_one("SELECT COUNT(*) as count FROM commands")
            by_intent = db.fetch_all(
                "SELECT intent, COUNT(*) as count FROM commands WHERE intent IS NOT NULL GROUP BY intent ORDER BY count DESC"
            )
            avg_duration = db.fetch_one("SELECT AVG(duration_ms) as avg FROM commands WHERE duration_ms IS NOT NULL")
            top_apps = db.fetch_all(
                "SELECT name, launch_count FROM app_registry ORDER BY launch_count DESC LIMIT 10"
            )
            return {
                "total_commands": total["count"] if total else 0,
                "by_intent": by_intent,
                "avg_duration_ms": round(avg_duration["avg"], 2) if avg_duration and avg_duration["avg"] else 0,
                "top_apps": top_apps,
            }
        except Exception as e:
            self.logger.error(f"Failed to get usage stats: {e}")
            return {"error": str(e)}
