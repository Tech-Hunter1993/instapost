from __future__ import annotations

import json
from pathlib import Path

from .models import ProjectData


class ProjectManager:
    @staticmethod
    def save(project: ProjectData, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(project.to_dict(), indent=2), encoding="utf-8")
        return target

    @staticmethod
    def load(path: str | Path) -> ProjectData:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return ProjectData.from_dict(data)
