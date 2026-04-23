# News Content Studio - Future Updates

## Current Working Mode

The reliable UI is the local browser app:

```bash
.venv-tk/bin/python web_app.py
```

Then open:

```text
http://127.0.0.1:8765
```

The original CustomTkinter desktop UI exists in the codebase, but this Mac's Apple Tk 8.5 runtime does not paint editable fields correctly. The browser UI uses the same Python backend and is the recommended path for now.

## Implemented

- Prompt generator for carousel, image, caption, reel script, cover text, and hashtags.
- Carousel content parser for `Slide 1:` / `Scene 1:` through `10`.
- 10-slide PNG carousel export at `1080x1350`.
- Vertical reel MP4 export at `1080x1920`.
- Scene-based reel rendering with fade and upward motion.
- Caption TXT export.
- Project JSON save/load via the browser UI.
- Theme controls, typography controls, footer/logo text, CTA override.
- Keyword highlighting and slide numbers.
- Background music support for local NCS/royalty-free audio files.
- Safer video export through temp file validation.

## Known Issues

- CustomTkinter/Tk desktop window is not reliable on the current macOS Python/Tk setup.
- Browser UI does not yet support file-picker upload for music/background images; it accepts local paths.
- Reel generation can take time because frames are rendered at full `1080x1920`.
- There is no live visual preview in the browser UI yet.

## High-Value Next Updates

1. Add browser file upload for:
   - background music
   - reel background image
   - optional logo image

2. Add export progress updates:
   - current scene number
   - frame/render percentage
   - estimated remaining time

3. Add a live preview panel:
   - selected carousel slide preview
   - selected reel scene preview
   - theme preview before export

4. Improve reel audio:
   - fade music in/out
   - trim start offset
   - optional voiceover audio file
   - music + voiceover mixing

5. Add design presets:
   - Premium Dark Editorial
   - Breaking Red Alert
   - Minimal White Newsroom
   - Finance/Business
   - Sports Scoreboard

6. Add better carousel layouts:
   - cover slide variants
   - stat-focused slide variant
   - quote/reaction slide variant
   - CTA slide variants

7. Add one-click output folder open from the browser app.

8. Add packaged app options:
   - PyInstaller browser-server launcher
   - Tauri/Electron wrapper around the local web UI
   - replace Tk desktop UI entirely if packaging is desired

## Development Notes

- Main browser app: `web_app.py`
- Renderer: `news_content_studio/rendering.py`
- Parser: `news_content_studio/content_parser.py`
- Prompt templates: `news_content_studio/prompt_generator.py`
- Project model: `news_content_studio/models.py`
- Output default: `exports/<project_slug>/`

## Testing Checklist

Before calling an update done:

```bash
.venv-tk/bin/python -m compileall .
```

Then test:

- Generate prompts
- Clean and validate exactly 10 slides
- Generate carousel
- Generate reel without music
- Generate reel with music
- Export caption
- Save/load project JSON

