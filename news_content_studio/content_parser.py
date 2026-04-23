from __future__ import annotations

import re


class ContentParser:
    SECTION_RE = re.compile(
        r"(?im)^\s*(?:slide|scene)\s*0*(\d{1,2})\s*[:.)-]\s*"
    )
    BUNDLE_HEADING_RE = re.compile(
        r"(?im)^\s*(?:#{1,4}\s*)?\[?\s*(date|instagram\s+carousel(?:\s*-\s*10\s+slides)?|carousel|reel\s*/\s*youtube\s+short\s+script|reel|caption|instagram\s*\+\s*youtube\s+caption|instagram\s+tags?|youtube\s+fields?|youtube\s+metadata|youtube\s+title|youtube\s+description|youtube\s+tags?|cover\s+text\s+options|cover(?:\s+text)?|hashtags?|image\s+generation\s+prompts(?:\s*-\s*10\s+unique)?|image)\s*\]?\s*[:\-]?\s*$"
    )

    @classmethod
    def parse(cls, text: str) -> tuple[list[str], list[str]]:
        cleaned = text.strip()
        warnings: list[str] = []
        if not cleaned:
            return [], ["Carousel content is empty."]

        matches = list(cls.SECTION_RE.finditer(cleaned))
        if not matches:
            return [cleaned], ["No Slide/Scene labels found. Use labels like Slide 1: ... through Slide 10: ..."]

        sections: list[tuple[int, str]] = []
        for index, match in enumerate(matches):
            number = int(match.group(1))
            start = match.end()
            end = matches[index + 1].start() if index + 1 < len(matches) else len(cleaned)
            body = cls._normalize_body(cleaned[start:end])
            sections.append((number, body))

        found = len(sections)
        if found != 10:
            warnings.append(f"Expected exactly 10 slides/scenes, found {found}.")

        numbers = [number for number, _ in sections]
        if sorted(numbers) != list(range(1, found + 1)) and found == 10:
            warnings.append("Slide/scene labels are not sequential from 1 to 10.")

        by_number = {number: body for number, body in sections}
        ordered = [by_number[number] for number in sorted(by_number)]
        if len(by_number) != found:
            warnings.append("Duplicate slide/scene numbers were found.")

        if len(ordered) == 10 and any(not item for item in ordered):
            warnings.append("One or more slides are empty.")

        return ordered, warnings

    @classmethod
    def clean_format(cls, text: str) -> tuple[str, list[str], list[str]]:
        slides, warnings = cls.parse(text)
        formatted = "\n\n".join(f"Slide {index}: {body}" for index, body in enumerate(slides, 1))
        return formatted, slides, warnings

    @classmethod
    def parse_bundle(cls, text: str) -> dict[str, str]:
        cleaned = text.strip()
        if not cleaned:
            return cls._empty_bundle_parts()

        matches = list(cls.BUNDLE_HEADING_RE.finditer(cleaned))
        parts = cls._empty_bundle_parts()
        key_map = {
            "date": "date",
            "instagram carousel": "carousel",
            "instagram carousel - 10 slides": "carousel",
            "carousel": "carousel",
            "reel / youtube short script": "reel",
            "reel": "reel",
            "instagram + youtube caption": "caption",
            "caption": "caption",
            "instagram tag": "instagram_tags",
            "instagram tags": "instagram_tags",
            "youtube field": "youtube_fields",
            "youtube fields": "youtube_fields",
            "youtube metadata": "youtube_fields",
            "youtube title": "youtube_title",
            "youtube description": "youtube_description",
            "youtube tag": "youtube_tags",
            "youtube tags": "youtube_tags",
            "cover text options": "cover",
            "cover": "cover",
            "cover text": "cover",
            "hashtag": "instagram_tags",
            "hashtags": "instagram_tags",
            "image generation prompts": "images",
            "image generation prompts - 10 unique": "images",
            "image": "images",
        }

        for index, match in enumerate(matches):
            heading = re.sub(r"\s+", " ", match.group(1).lower()).strip()
            key = key_map.get(heading, "")
            if not key:
                continue
            start = match.end()
            end = matches[index + 1].start() if index + 1 < len(matches) else len(cleaned)
            section_text = cleaned[start:end].strip()
            value = section_text if key == "youtube_fields" else cls._strip_section_scaffolding(section_text)
            if value and not parts[key]:
                parts[key] = value

        if parts["youtube_fields"]:
            cls._parse_youtube_fields(parts, parts["youtube_fields"])

        if not any(parts.values()):
            slides, slide_warnings = cls.parse(cleaned)
            if slides and not slide_warnings:
                parts["carousel"] = "\n\n".join(f"Slide {index}: {body}" for index, body in enumerate(slides, 1))
            elif "scene 1" in cleaned.lower():
                parts["reel"] = cleaned
            else:
                parts["caption"] = cleaned

        if parts["carousel"]:
            formatted, _slides, _warnings = cls.clean_format(parts["carousel"])
            parts["carousel"] = formatted
        return parts

    @staticmethod
    def _empty_bundle_parts() -> dict[str, str]:
        return {
            "date": "",
            "carousel": "",
            "reel": "",
            "caption": "",
            "cover": "",
            "instagram_tags": "",
            "youtube_fields": "",
            "youtube_title": "",
            "youtube_description": "",
            "youtube_tags": "",
            "images": "",
        }

    @classmethod
    def _parse_youtube_fields(cls, parts: dict[str, str], text: str) -> None:
        labels = {
            "youtube_title": r"YouTube\s+Title",
            "youtube_description": r"YouTube\s+Description",
            "youtube_tags": r"YouTube\s+Tags?",
        }
        for key, label in labels.items():
            if parts[key]:
                continue
            match = re.search(
                rf"(?ims)^\s*{label}\s*:\s*(.*?)(?=^\s*(?:YouTube\s+Title|YouTube\s+Description|YouTube\s+Tags?)\s*:|\Z)",
                text,
            )
            if match:
                parts[key] = match.group(1).strip()

    @staticmethod
    def _normalize_body(text: str) -> str:
        lines = [line.strip() for line in text.strip().splitlines()]
        compact = " ".join(line for line in lines if line)
        return re.sub(r"\s+", " ", compact).strip()

    @staticmethod
    def _strip_section_scaffolding(text: str) -> str:
        lines = []
        for line in text.splitlines():
            stripped = line.strip()
            if not stripped or set(stripped) <= {"-"}:
                continue
            if stripped.startswith("- "):
                continue
            if stripped in {
                "Script:",
                "Caption:",
                "Hashtags:",
                "Instagram Tags:",
                "YouTube Title:",
                "YouTube Description:",
                "YouTube Tags:",
                "FORMAT:",
                "IMPORTANT RULES:",
            }:
                continue
            if stripped.startswith("(") and stripped.endswith(")"):
                continue
            lines.append(line)
        return "\n".join(lines).strip()
