from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class DesignSettings:
    theme: str = "Premium Dark"
    font_size: int = 58
    font_family: str = "Arial"
    footer_text: str = "@yourhandle"
    logo_text: str = "NEWS STUDIO"
    alignment: str = "Left"
    reel_animation_speed: float = 1.0
    duration_mode: str = "Auto"
    manual_scene_duration: float = 4.0
    highlight_keywords: bool = True
    show_slide_numbers: bool = True
    reel_background_type: str = "Gradient"
    reel_background_image: str = ""
    background_music_path: str = ""
    background_music_volume: float = 0.18
    cta_override: str = ""
    post_date: str = ""
    cover_image_path: str = ""
    slide_image_paths: list[str] = field(default_factory=list)
    image_source_dir: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "DesignSettings":
        if not data:
            return cls()
        valid = {field.name for field in cls.__dataclass_fields__.values()}
        return cls(**{key: value for key, value in data.items() if key in valid})


@dataclass
class ProjectData:
    title: str = ""
    description: str = ""
    category: str = "General"
    tone: str = "Premium Editorial"
    post_date: str = ""
    prompts: dict[str, str] = field(default_factory=dict)
    carousel_content: str = ""
    reel_script: str = ""
    caption: str = ""
    cover_text: str = ""
    instagram_tags: str = ""
    youtube_title: str = ""
    youtube_description: str = ""
    youtube_tags: str = ""
    slides: list[str] = field(default_factory=list)
    design: DesignSettings = field(default_factory=DesignSettings)
    export_paths: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["design"] = self.design.to_dict()
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ProjectData":
        project = cls()
        project.title = data.get("title", "")
        project.description = data.get("description", "")
        project.category = data.get("category", "General")
        project.tone = data.get("tone", "Premium Editorial")
        project.post_date = data.get("post_date", "")
        project.prompts = data.get("prompts", {})
        project.carousel_content = data.get("carousel_content", "")
        project.reel_script = data.get("reel_script", "")
        project.caption = data.get("caption", "")
        project.cover_text = data.get("cover_text", "")
        project.instagram_tags = data.get("instagram_tags", "")
        project.youtube_title = data.get("youtube_title", "")
        project.youtube_description = data.get("youtube_description", "")
        project.youtube_tags = data.get("youtube_tags", "")
        project.slides = data.get("slides", [])
        project.design = DesignSettings.from_dict(data.get("design"))
        project.export_paths = data.get("export_paths", {})
        return project
