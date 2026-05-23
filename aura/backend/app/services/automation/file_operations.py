import shutil
from pathlib import Path
from typing import Optional

from app.utils.logger import aura_logger


class FileOperations:
    def __init__(self):
        self.logger = aura_logger

    def create_folder(self, path: str) -> dict:
        try:
            p = Path(path)
            p.mkdir(parents=True, exist_ok=True)
            return {"success": True, "message": f"Created folder: {p.name}", "path": str(p)}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def create_file(self, path: str, content: str = "") -> dict:
        try:
            p = Path(path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
            return {"success": True, "message": f"Created file: {p.name}", "path": str(p)}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def delete(self, path: str) -> dict:
        try:
            p = Path(path)
            if not p.exists():
                return {"success": False, "message": f"Not found: {path}"}
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
            return {"success": True, "message": f"Deleted: {p.name}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def copy(self, source: str, destination: str) -> dict:
        try:
            src = Path(source)
            dst = Path(destination)
            if src.is_dir():
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)
            return {"success": True, "message": f"Copied to {dst.name}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def move(self, source: str, destination: str) -> dict:
        try:
            src = Path(source)
            dst = Path(destination)
            shutil.move(str(src), str(dst))
            return {"success": True, "message": f"Moved to {dst.name}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def read_file(self, path: str) -> dict:
        try:
            p = Path(path)
            if not p.exists():
                return {"success": False, "message": f"File not found: {path}"}
            content = p.read_text(encoding="utf-8")
            return {"success": True, "content": content, "size": len(content)}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def list_directory(self, path: str = ".") -> dict:
        try:
            p = Path(path).expanduser().resolve()
            if not p.exists():
                return {"success": False, "message": f"Directory not found: {path}"}
            items = []
            for item in p.iterdir():
                items.append({
                    "name": item.name,
                    "type": "directory" if item.is_dir() else "file",
                    "size": item.stat().st_size if item.is_file() else 0,
                    "modified": item.stat().st_mtime,
                })
            return {"success": True, "items": items, "count": len(items), "path": str(p)}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def search_files(self, pattern: str, root: str = str(Path.home())) -> dict:
        try:
            root_path = Path(root).expanduser()
            if not root_path.exists():
                return {"success": False, "message": f"Directory not found: {root}"}
            matches = []
            for p in root_path.rglob(pattern):
                matches.append(str(p))
                if len(matches) >= 50:
                    break
            return {"success": True, "matches": matches, "count": len(matches)}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def get_desktop_path(self) -> Path:
        return Path.home() / "Desktop"

    def get_documents_path(self) -> Path:
        return Path.home() / "Documents"

    def get_downloads_path(self) -> Path:
        return Path.home() / "Downloads"
