"""Managed file listing and filesystem actions."""

from __future__ import annotations

import os
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

from src.domain.models import FileCategory, FileRecord
from src.utils.constants import (
    APP_DATA_ROOT,
    EXPORTS_EXCEL_DIR,
    EXPORTS_PDF_DIR,
    EXPORTS_SCREENSHOTS_DIR,
)

_MANAGED_FILE_EXTENSIONS = {
    "excel": {".xlsx", ".xlsm", ".xls"},
    "screenshots": {".png", ".jpg", ".jpeg"},
    "pdf": {".pdf"},
}


def _is_lock_artifact(file_path: Path) -> bool:
    name = file_path.name.lower()
    return (
        name.startswith("~$")
        or name.startswith(".~lock.")
        or name.endswith(".tmp")
        or name.endswith(".bak")
        or name.endswith("#")
    )


class ManagedFileGateway:
    """Managed filesystem access for export browsing and cleanup."""

    def storage_root(self) -> Path:
        return APP_DATA_ROOT

    def folder_for_category(self, category: FileCategory) -> Path:
        mapping: dict[FileCategory, Path] = {
            "excel": EXPORTS_EXCEL_DIR,
            "screenshots": EXPORTS_SCREENSHOTS_DIR,
            "pdf": EXPORTS_PDF_DIR,
        }
        folder = mapping[category]
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def list_files(self, category: FileCategory, limit: int = 20) -> list[FileRecord]:
        folder = self.folder_for_category(category)
        allowed_extensions = _MANAGED_FILE_EXTENSIONS.get(category, set())
        files = [
            file_path
            for file_path in folder.iterdir()
            if file_path.is_file()
            and file_path.suffix.lower() in allowed_extensions
            and not _is_lock_artifact(file_path)
        ]
        files = sorted(files, key=lambda path: path.stat().st_mtime, reverse=True)[:limit]
        kind = {
            "excel": "Excel",
            "screenshots": "Screenshot",
            "pdf": "PDF",
        }[category]
        return [
            FileRecord(
                category=category,
                kind=kind,
                path=file_path,
                size_bytes=file_path.stat().st_size,
                modified_at=datetime.fromtimestamp(file_path.stat().st_mtime),
            )
            for file_path in files
        ]

    def open_path(self, path: Path) -> None:
        if os.name == "nt":
            os.startfile(str(path))
            return
        subprocess.Popen(["xdg-open", str(path)], shell=False)

    def delete_file(self, path: Path) -> bool:
        try:
            Path(path).unlink(missing_ok=False)
            return True
        except Exception:
            return False

    def delete_files_older_than(self, root: Path, days: int) -> int:
        if days < 0 or not root.exists():
            return 0
        cutoff = datetime.now() - timedelta(days=days)
        removed = 0
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            if datetime.fromtimestamp(path.stat().st_mtime) < cutoff:
                try:
                    path.unlink()
                    removed += 1
                except Exception:
                    continue
        return removed
