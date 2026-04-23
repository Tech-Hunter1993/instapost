from __future__ import annotations

import os
import random
import re
import subprocess
import sys
from pathlib import Path

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".avif"}


def slugify(value: str, fallback: str = "news_project") -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip().lower()).strip("_")
    return slug or fallback


def ensure_output_dirs(base_dir: Path) -> dict[str, Path]:
    slides = base_dir / "slides"
    video = base_dir / "video"
    slides.mkdir(parents=True, exist_ok=True)
    video.mkdir(parents=True, exist_ok=True)
    return {"base": base_dir, "slides": slides, "video": video}


def latest_document_images(limit: int = 10, folder: str | Path | None = None, fill: bool = True) -> list[str]:
    source = Path(folder).expanduser() if folder else Path.home() / "Documents"
    if not source.exists():
        return []
    images = [
        path
        for path in source.rglob("*")
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    ]
    images.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    selected = [str(path) for path in images[:limit]]
    if fill and selected and len(selected) < limit:
        selected.extend(random.choice(selected) for _ in range(limit - len(selected)))
    return selected


def open_folder(path: str | Path) -> None:
    folder = str(path)
    if sys.platform == "darwin":
        subprocess.Popen(["open", folder])
    elif os.name == "nt":
        os.startfile(folder)  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["xdg-open", folder])


def split_tag_entries(raw: str) -> list[str]:
    entries: list[str] = []
    for part in raw.replace("\n", ",").split(","):
        part = part.strip()
        if not part:
            continue
        if "#" in part:
            entries.extend(item for item in part.split() if item.strip())
        else:
            entries.append(part)
    return entries


def normalized_tag_items(*values: str) -> list[tuple[str, str]]:
    seen: set[str] = set()
    items: list[tuple[str, str]] = []
    for entry in split_tag_entries("\n".join(values)):
        plain = entry.lstrip("#").strip()
        plain = " ".join("".join(char for char in plain if char.isalnum() or char in " _-").split())
        hash_tag = "".join(char for char in plain if char.isalnum() or char in "_-")
        key = plain.lower()
        if plain and key not in seen:
            seen.add(key)
            items.append((plain, hash_tag))
    return items


def compose_caption_text(caption: str, instagram_tags: str = "", youtube_tags: str = "") -> str:
    base = caption.strip()
    marker = "\nTags with #:\n"
    if marker in base:
        base = base.split(marker, 1)[0].strip()
    tags = normalized_tag_items(instagram_tags, youtube_tags)
    if not tags:
        return base + ("\n" if base else "")
    hashed = ", ".join(f"#{hash_tag}" for _plain, hash_tag in tags)
    plain = ", ".join(plain_tag for plain_tag, _hash_tag in tags)
    return f"{base}\n\nTags with #:\n{hashed}\n\nTags without #:\n{plain}\n"


def estimate_scene_duration(text: str) -> float:
    words = len(text.split())
    if words <= 14:
        return 3.2
    if words <= 32:
        return 4.4
    return min(6.5, 4.8 + (words - 32) * 0.05)


def highlight_terms(text: str) -> list[str]:
    strong_words = ["surge", "ban", "crash", "war", "record", "major"]
    pattern = re.compile(
        r"(\$[\d,.]+[bmktBMKT]?|\d+(?:\.\d+)?%|\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\b|"
        + "|".join(strong_words)
        + r")",
        re.IGNORECASE,
    )
    return list(dict.fromkeys(match.group(0) for match in pattern.finditer(text)))[:5]
