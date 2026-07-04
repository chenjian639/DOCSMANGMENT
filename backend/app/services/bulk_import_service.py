import os
import sys
import tempfile
import subprocess
from typing import Optional
from sqlalchemy.orm import Session


class BulkImportService:
    def __init__(self, db: Session):
        self.db = db

    def import_from_file(self, file_path: str, filename: str, imported_by: Optional[str] = None, imported_userid: Optional[int] = None) -> dict:
        """Legacy: delegate to external bulk_importer.py script"""
        from app.config import get_settings
        settings = get_settings()

        host = settings.mysql_host
        port = settings.mysql_port
        user = settings.mysql_user
        password = settings.mysql_password
        database = settings.mysql_db
        db_url = f"mysql://{user}:{password}@{host}:{port}/{database}"

        script_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "bulk_importer.py")
        if not os.path.exists(script_path):
            # Fallback to old location
            script_path = os.path.join(os.getcwd(), "tools", "bulk_importer.py")

        cmd = [sys.executable, script_path, "--file", file_path, "--db-url", db_url, "--call-sp"]
        if imported_by:
            cmd.extend(["--imported-by", imported_by])
        if imported_userid:
            cmd.extend(["--imported-userid", str(imported_userid)])

        try:
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300, text=True)
            output = (proc.stdout or "") + "\n" + (proc.stderr or "")
            return {
                "success": proc.returncode == 0,
                "returncode": proc.returncode,
                "output": output,
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "returncode": -1, "output": "Import timed out"}
        except Exception as e:
            return {"success": False, "returncode": -1, "output": str(e)}
