# News Content Studio

A desktop workflow app for turning manually entered news into Instagram carousel slides, a vertical reel video, captions, and project files.

## Setup

### One-click on macOS

Double-click `Launch News Content Studio.command`.

The launcher creates the virtual environment if needed, installs requirements, starts the web app, and opens it in your browser.

Keep the Terminal window open while using the app. Close it to stop the app.

### Manual run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python web_app.py
```

MoviePy needs an available video backend. If MP4 export fails, install `ffmpeg` on your system and try again.

## Output

Exports are written to a project folder with this structure:

```text
project_name/
  slides/
    slide_01.png
    ...
    slide_10.png
  video/
    reel.mp4
  caption.txt
  project.json
```
