from __future__ import annotations

import argparse
import re


PROMPT_PATTERNS = [
    "a cinematic, low-angle shot of {primary_place}, dramatic blue and gold lighting, high-contrast, editorial photography style",
    "a photorealistic aerial view of {strategic_scene}, dramatic lighting, deep shadows, premium news editorial style",
    "a moody, dimly lit boardroom in {secondary_place}, {officials} gathered around a map, cinematic shadows",
    "a close-up of a high-end television screen displaying a generic breaking news graphic about {main_subject}, blurred newsroom background, photorealistic",
    "a symbolic chess set where the king piece is missing, with the remaining pieces grouped tightly together in a defensive formation, dramatic lighting",
    "a silhouette of an unidentified leader looking out of a window overlooking {skyline_place} at dusk, glowing city lights, cinematic atmosphere",
    "a photorealistic texture of {cultural_surface} with a modern tactical map laid over it, a compass and gold coins on top, editorial style",
    "a wide cinematic shot of a deserted high-level diplomatic summit room in {secondary_place}, empty chairs, relevant national flags in the background without readable text",
    "a dramatic split-screen composition showing {public_side} on one side and {strategy_side} on the other, cinematic contrast",
    "a macro shot of a seal being pressed into wax on an official-looking document, symbolizing {symbolic_phrase}, warm candlelight, high detail",
]


def clean_text(value: str) -> str:
    value = re.sub(r"\s+", " ", value.strip())
    return value or "the news story"


def generate_image_prompts(
    story: str,
    primary_place: str = "",
    secondary_place: str = "",
    main_subject: str = "",
    officials: str = "",
    strategic_scene: str = "",
    skyline_place: str = "",
    cultural_surface: str = "",
    public_side: str = "",
    strategy_side: str = "",
    symbolic_phrase: str = "",
) -> list[str]:
    story = clean_text(story)
    fields = {
        "primary_place": clean_text(primary_place or f"a major location tied to {story}"),
        "secondary_place": clean_text(secondary_place or "a key diplomatic city"),
        "main_subject": clean_text(main_subject or story),
        "officials": clean_text(officials or "a group of diverse officials in suits and traditional wear"),
        "strategic_scene": clean_text(strategic_scene or f"a tense strategic scene connected to {story}"),
        "skyline_place": clean_text(skyline_place or "the city skyline connected to the story"),
        "cultural_surface": clean_text(cultural_surface or "a culturally relevant woven rug or textured table surface"),
        "public_side": clean_text(public_side or f"public reaction to {story}"),
        "strategy_side": clean_text(strategy_side or "a quiet, high-stakes command or diplomatic room"),
        "symbolic_phrase": clean_text(symbolic_phrase or "the central proposal or decision"),
    }

    return [f"Create image of {pattern.format(**fields)}, 4:5 aspect ratio." for pattern in PROMPT_PATTERNS]


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate 10 cinematic 4:5 news image prompts.")
    parser.add_argument("story", help="Short story/topic, for example: JD Vance in Pakistan and Iran proposal")
    parser.add_argument("--primary-place", default="")
    parser.add_argument("--secondary-place", default="")
    parser.add_argument("--main-subject", default="")
    parser.add_argument("--officials", default="")
    parser.add_argument("--strategic-scene", default="")
    parser.add_argument("--skyline-place", default="")
    parser.add_argument("--cultural-surface", default="")
    parser.add_argument("--public-side", default="")
    parser.add_argument("--strategy-side", default="")
    parser.add_argument("--symbolic-phrase", default="")
    args = parser.parse_args()

    prompts = generate_image_prompts(**vars(args))
    print("\n\n".join(prompts))


if __name__ == "__main__":
    main()
