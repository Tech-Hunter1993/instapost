from __future__ import annotations

from datetime import date
import json
import random
import subprocess
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from news_content_studio.content_parser import ContentParser
from news_content_studio.models import DesignSettings, ProjectData
from news_content_studio.project_manager import ProjectManager
from news_content_studio.prompt_generator import PromptGenerator
from news_content_studio.rendering import CarouselRenderer, ReelRenderer
from news_content_studio.utils import compose_caption_text, ensure_output_dirs, latest_document_images, slugify


PORT = 8765
ROOT = Path(__file__).parent


INDEX_HTML = r"""
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>News Content Studio</title>
  <style>
    :root { color-scheme: light; --bg:#eef2f7; --panel:#fff; --ink:#111827; --muted:#64748b; --blue:#1d4ed8; --line:#d7dee9; --ok:#047857; --warn:#b45309; }
    * { box-sizing: border-box; }
    body { margin:0; font-family: Arial, sans-serif; background:var(--bg); color:var(--ink); }
    header { background:#111827; color:white; padding:16px 24px; display:flex; justify-content:space-between; align-items:center; position:sticky; top:0; z-index:2; box-shadow:0 8px 24px rgba(15,23,42,.22); }
    header h1 { font-size:24px; margin:0; }
    #status { color:#d1d5db; font-size:14px; }
    main { max-width:1280px; margin:0 auto; padding:18px; }
    section { background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:18px; margin:0 0 16px; box-shadow:0 1px 2px rgba(15,23,42,.04); }
    h2 { margin:0 0 14px; font-size:20px; }
    label { font-weight:700; display:block; margin:10px 0 6px; }
    input, select, textarea { width:100%; border:2px solid #9db4d6; border-radius:6px; background:#fffdf0; color:#111827; font:14px Arial; padding:10px; }
    textarea { min-height:130px; resize:vertical; line-height:1.45; }
    .grid3 { display:grid; grid-template-columns:2fr 1fr 1fr; gap:14px; }
    .grid2 { display:grid; grid-template-columns:1fr 1fr; gap:14px; }
    .settings { display:grid; grid-template-columns:repeat(4, 1fr); gap:12px; }
    button { border:0; border-radius:6px; background:var(--blue); color:white; padding:10px 14px; font-weight:700; cursor:pointer; margin:4px 6px 4px 0; }
    button:disabled { opacity:.55; cursor:not-allowed; }
    button.secondary { background:#475569; }
    button.danger { background:#a83232; }
    .prompt-card { border:1px solid var(--line); border-radius:8px; padding:10px; background:#f8fafc; }
    .prompt-card textarea { min-height:180px; background:white; }
    .log { min-height:120px; background:#0f172a; color:#dbeafe; }
    .small { color:var(--muted); font-size:13px; }
    .toolbar { display:flex; flex-wrap:wrap; align-items:center; gap:4px; margin-top:10px; }
    .badge { display:inline-block; border-radius:999px; padding:4px 9px; background:#e0ecff; color:#1e3a8a; font-size:12px; font-weight:700; margin-left:8px; }
    .hint { color:var(--muted); font-size:13px; margin-top:6px; }
    @media(max-width:900px){ .grid3,.grid2,.settings{grid-template-columns:1fr;} }
  </style>
</head>
<body>
<header><h1>News Content Studio</h1><div id="status">Ready</div></header>
<main>
  <section>
    <h2>Stage 1 - Prompt Generator</h2>
    <div class="grid3">
      <div><label>News Title</label><input id="title" placeholder="Paste news title"></div>
      <div><label>Category</label><select id="category"><option>World</option><option>Tech</option><option>Business</option><option>Politics</option><option>Sports</option><option>Local</option><option selected>General</option></select></div>
      <div><label>Tone</label><select id="tone"><option selected>Premium Editorial</option><option>Serious</option><option>Viral</option><option>Breaking News</option><option>Minimal Professional</option></select></div>
    </div>
    <div class="grid2">
      <div><label>Post Date Mode</label><select id="dateMode"><option selected>Current Date</option><option>Custom Date</option></select></div>
      <div><label>Post Date</label><input id="postDate" placeholder="DD-MM-YYYY"></div>
    </div>
    <label>News Description</label><textarea id="description" placeholder="Paste news description"></textarea>
    <div class="toolbar"><button onclick="generatePrompts()">Generate Prompts</button><button onclick="copyAllPrompts()" class="secondary">Copy All Prompts</button><button onclick="clearPrompts()" class="danger">Clear</button><span class="badge" id="promptBadge">0 prompts</span></div>
    <div class="grid2" id="promptGrid"></div>
  </section>

  <section>
    <h2>Stage 2 - AI Content Input</h2>
    <label>All AI Content</label><textarea id="aiBundle" placeholder="Paste the full AI response here, including Carousel, Caption, and Reel sections."></textarea>
    <div class="toolbar"><button onclick="insertAiBundle()">Insert AI Content At Once</button></div>
    <div class="grid2">
      <div><label>Carousel Content</label><textarea id="carousel" placeholder="Slide 1: ...&#10;...&#10;Slide 10: ..."></textarea></div>
      <div><label>Reel Script / Voiceover</label><textarea id="reelScript"></textarea></div>
      <div><label>Caption</label><textarea id="caption"></textarea></div>
      <div><label>Cover Text</label><textarea id="coverText"></textarea></div>
      <div><label>Instagram Tags</label><textarea id="instagramTags" placeholder="#news #breakingnews #worldnews"></textarea></div>
      <div><label>YouTube Title</label><textarea id="youtubeTitle" placeholder="Shorts title under 100 characters"></textarea></div>
      <div><label>YouTube Description</label><textarea id="youtubeDescription" placeholder="Searchable YouTube Shorts description"></textarea></div>
      <div><label>YouTube Tags</label><textarea id="youtubeTags" placeholder="news, breaking news, world news"></textarea></div>
    </div>
    <div class="toolbar"><button onclick="cleanContent()">Clean and Format Content</button><button onclick="validateContent()" class="secondary">Validate Content</button><span class="badge" id="slideBadge">Not validated</span></div>
  </section>

  <section>
    <h2>Design Settings</h2>
    <div class="settings">
      <div><label>Theme</label><select id="theme"><option>Premium Dark</option><option>Breaking News</option><option>Minimal Clean</option></select></div>
      <div><label>Font Size</label><input id="fontSize" type="number" value="58"></div>
      <div><label>Font Family</label><input id="fontFamily" value="Arial"></div>
      <div><label>Footer / Handle</label><input id="footerText" value="@yourhandle"></div>
      <div><label>Logo Text</label><input id="logoText" value="NEWS STUDIO"></div>
      <div><label>Alignment</label><select id="alignment"><option>Left</option><option>Center</option><option>Right</option></select></div>
      <div><label>Reel Animation Speed</label><input id="speed" type="number" step="0.1" value="1.0"></div>
      <div><label>Scene Duration</label><select id="durationMode"><option>Auto</option><option>Manual</option></select></div>
      <div><label>Manual Scene Duration</label><input id="manualDuration" type="number" step="0.5" min="2.5" value="4.0"></div>
      <div><label>Reel Background</label><select id="bgType"><option>Solid color</option><option selected>Gradient</option><option>Optional uploaded image</option></select></div>
      <div><label>Final Slide Override</label><input id="ctaOverride"></div>
      <div><label>Output Folder</label><input id="outputDir" value="exports"></div>
      <div><label>NCS / Music File Path</label><input id="musicPath" placeholder="/Users/you/Music/track.mp3"><button onclick="browseMusic()" class="secondary">Browse Music</button></div>
      <div><label>Music Volume</label><input id="musicVolume" type="number" min="0" max="1" step="0.05" value="0.18"></div>
      <div><label>First Slide AI Image Path</label><input id="coverImagePath" placeholder="/Users/you/Pictures/news-image.png"><button onclick="browseCoverImage()" class="secondary">Browse Image</button></div>
      <div><label>Image Source Folder</label><input id="imageSourceDir" value="~/Documents"><button onclick="browseImageFolder()" class="secondary">Browse Folder</button></div>
    </div>
    <label>Slide Image Paths</label><textarea id="slideImagePaths" placeholder="One image path per line. Auto capture uses the newest 10 images from Documents."></textarea>
    <div class="toolbar"><button onclick="captureLatestImages()" class="secondary">Auto Capture Latest 10 Images</button></div>
    <label><input id="highlight" type="checkbox" checked style="width:auto"> Highlight keywords</label>
    <label><input id="numbers" type="checkbox" checked style="width:auto"> Show slide numbers</label>
    <div class="hint">Tip: use Manual duration around 2.5-3.5 seconds while testing, then switch to Auto for final pacing. Add only music you have rights to use, such as properly licensed NCS tracks.</div>
  </section>

  <section>
    <h2>Export / Output</h2>
    <div class="toolbar">
      <button onclick="generateCarousel()">Generate Carousel</button>
      <button onclick="generateReel()">Generate Reel</button>
      <button onclick="generateBoth()">Generate Both</button>
      <button onclick="exportCaption()">Export Caption TXT</button>
      <button onclick="exportMetadata()">Export Platform Metadata</button>
      <button onclick="saveProject()">Save Project</button>
      <button onclick="loadProject()" class="secondary">Load Project From JSON Text</button>
    </div>
    <textarea id="projectJson" placeholder="Project JSON appears here after Save Project; paste JSON here then Load Project." class="log"></textarea>
    <label>Log</label><textarea id="log" class="log" readonly></textarea>
  </section>
</main>
<script>
const promptNames = ["Content Package", "Image Prompts"];
const promptGrid = document.getElementById("promptGrid");
function promptId(name){ return "prompt" + name.replace(/[^A-Za-z0-9]/g, ""); }
function promptLabel(name){ return name === "Image Prompts" ? "Image Prompts" : name + " Prompt"; }
for (const name of promptNames) {
  promptGrid.insertAdjacentHTML("beforeend", `<div class="prompt-card"><label>${promptLabel(name)}</label><textarea id="${promptId(name)}"></textarea><button onclick="copyPrompt('${name}')">Copy ${name}</button></div>`);
}
const now = new Date();
const todayIso = `${String(now.getDate()).padStart(2, "0")}-${String(now.getMonth() + 1).padStart(2, "0")}-${now.getFullYear()}`;
document.getElementById("postDate").value = todayIso;
const savedFieldIds = ["category","tone","dateMode","postDate","theme","fontSize","fontFamily","footerText","logoText","alignment","speed","durationMode","manualDuration","bgType","ctaOverride","outputDir","musicPath","musicVolume","coverImagePath","imageSourceDir","slideImagePaths","highlight","numbers"];
const tagBlockPattern = /\n*Tags with #:\n[\s\S]*?\n\nTags without #:\n[\s\S]*$/;
function status(msg){ document.getElementById("status").textContent = msg; log(msg); }
function log(msg){ const box=document.getElementById("log"); box.value += msg + "\n"; box.scrollTop = box.scrollHeight; }
function val(id){ return document.getElementById(id).value; }
function checked(id){ return document.getElementById(id).checked; }
function set(id,v){ const el=document.getElementById(id); if(el.type === "checkbox") el.checked = Boolean(v); else el.value = v || ""; }
function formatImagePrompts(text){
  const normalized = (text || "").replace(/\r\n?/g, "\n").trim();
  if (!normalized) return "";
  const prompts = normalized.split(/\n\s*\n+/).flatMap(block => {
    const lines = block.split("\n").map(line => line.trim()).filter(Boolean);
    if (lines.length <= 1) return lines;
    if (lines.every(line => /^Create image of\b/i.test(line))) return lines;
    return [lines.join(" ")];
  });
  return prompts.map(prompt => prompt.replace(/\s+/g, " ").trim()).filter(Boolean).join("\n\n");
}
function tagItems(){
  const seen = new Set();
  const raw = `${val("instagramTags")}\n${val("youtubeTags")}`;
  return raw.split(/[,\n]+/).flatMap(part => part.includes("#") ? part.trim().split(/\s+/) : [part.trim()]).map(tag => {
    const plain = tag.replace(/^#+/, "").replace(/[^A-Za-z0-9 _-]/g, "").replace(/\s+/g, " ").trim();
    const hash = plain.replace(/[^A-Za-z0-9_-]/g, "");
    return {plain, hash};
  }).filter(tag => {
    const key = tag.plain.toLowerCase();
    if (!key || seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}
function captionWithoutTagBlock(){ return val("caption").replace(tagBlockPattern, "").trim(); }
function captionWithTags(){
  const tags = tagItems();
  const base = captionWithoutTagBlock();
  if (!tags.length) return base;
  return `${base}\n\nTags with #:\n${tags.map(tag => "#" + tag.hash).join(", ")}\n\nTags without #:\n${tags.map(tag => tag.plain).join(", ")}`.trim();
}
function syncCaptionTags(){ set("caption", captionWithTags()); }
function saveLastSettings(){
  const data = {};
  for (const id of savedFieldIds) {
    const el = document.getElementById(id);
    data[id] = el.type === "checkbox" ? el.checked : el.value;
  }
  localStorage.setItem("newsContentStudioSettings", JSON.stringify(data));
}
function loadLastSettings(){
  try {
    const data = JSON.parse(localStorage.getItem("newsContentStudioSettings") || "{}");
    for (const [id, value] of Object.entries(data)) if (document.getElementById(id)) set(id, value);
  } catch (_e) {}
}
async function post(path, data){
  const res = await fetch(path, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)});
  const out = await res.json();
  if(!res.ok || out.error){ throw new Error(out.error || "Request failed"); }
  return out;
}
function setBusy(isBusy, label){
  document.querySelectorAll("button").forEach(btn => btn.disabled = isBusy);
  if (isBusy) document.getElementById("status").textContent = label || "Working...";
}
function payload(){
  syncCaptionTags();
  saveLastSettings();
  const postDate = val("dateMode") === "Current Date" ? todayIso : val("postDate");
  return {
    title: val("title"), description: val("description"), category: val("category"), tone: val("tone"), post_date: postDate,
    carousel_content: val("carousel"), reel_script: val("reelScript"), caption: val("caption"), cover_text: val("coverText"),
    instagram_tags: val("instagramTags"), youtube_title: val("youtubeTitle"), youtube_description: val("youtubeDescription"), youtube_tags: val("youtubeTags"),
    prompts: Object.fromEntries(promptNames.map(n => [n, val(promptId(n))])),
    design: {
      theme: val("theme"), font_size: Number(val("fontSize") || 58), font_family: val("fontFamily"), footer_text: val("footerText"),
      logo_text: val("logoText"), alignment: val("alignment"), reel_animation_speed: Number(val("speed") || 1),
      duration_mode: val("durationMode"), manual_scene_duration: Number(val("manualDuration") || 4),
      highlight_keywords: checked("highlight"), show_slide_numbers: checked("numbers"), reel_background_type: val("bgType"),
      reel_background_image: "", background_music_path: val("musicPath"), background_music_volume: Number(val("musicVolume") || 0.18),
      cta_override: val("ctaOverride"), post_date: postDate, cover_image_path: val("coverImagePath"),
      slide_image_paths: val("slideImagePaths").split("\n").map(v => v.trim()).filter(Boolean).slice(0, 10),
      image_source_dir: val("imageSourceDir")
    },
    output_dir: val("outputDir")
  };
}
async function generatePrompts(){
  setBusy(true, "Generating prompts...");
  try { const out = await post("/api/prompts", payload()); for(const [k,v] of Object.entries(out.prompts)) set(promptId(k), v); document.getElementById("promptBadge").textContent = "1 prompt"; status("Prompt generated."); }
  catch(e){ status("ERROR: "+e.message); alert(e.message); }
  finally { setBusy(false); }
}
async function cleanContent(){
  setBusy(true, "Cleaning content...");
  try { const out = await post("/api/clean", payload()); set("carousel", out.formatted); document.getElementById("slideBadge").textContent = out.slides.length + " slides"; status(out.warnings.length ? out.warnings.join(" ") : "Content cleaned into 10 slides."); }
  catch(e){ status("ERROR: "+e.message); alert(e.message); }
  finally { setBusy(false); }
}
async function validateContent(){
  setBusy(true, "Validating...");
  try { const out = await post("/api/validate", payload()); document.getElementById("slideBadge").textContent = out.slides.length + " slides"; status(out.warnings.length ? out.warnings.join(" ") : "Content is valid: 10 slides detected."); if(out.warnings.length) alert(out.warnings.join("\n")); }
  catch(e){ status("ERROR: "+e.message); alert(e.message); }
  finally { setBusy(false); }
}
async function insertAiBundle(){
  setBusy(true, "Inserting AI content...");
  try {
    const out = await post("/api/parse_bundle", {text: val("aiBundle")});
    if(out.parts.carousel) set("carousel", out.parts.carousel);
    if(out.parts.reel) set("reelScript", out.parts.reel);
    if(out.parts.caption) set("caption", out.parts.caption);
    if(out.parts.cover) set("coverText", out.parts.cover);
    if(out.parts.instagram_tags) set("instagramTags", out.parts.instagram_tags);
    if(out.parts.youtube_title) set("youtubeTitle", out.parts.youtube_title);
    if(out.parts.youtube_description) set("youtubeDescription", out.parts.youtube_description);
    if(out.parts.youtube_tags) set("youtubeTags", out.parts.youtube_tags);
    if(out.parts.images) set(promptId("Image Prompts"), formatImagePrompts(out.parts.images));
    syncCaptionTags();
    saveLastSettings();
    if(out.parts.date){ set("dateMode", "Custom Date"); set("postDate", out.parts.date.split("\\n")[0].trim()); }
    status(out.parts.images ? "AI content inserted. Image prompts captured." : "AI content inserted.");
  }
  catch(e){ status("ERROR: "+e.message); alert(e.message); }
  finally { setBusy(false); }
}
async function captureLatestImages(){
  setBusy(true, "Capturing latest images...");
  try {
    const out = await post("/api/capture_images", {folder: val("imageSourceDir")});
    set("slideImagePaths", out.paths.join("\n"));
    if(out.paths.length && !val("coverImagePath")) set("coverImagePath", out.paths[0]);
    saveLastSettings();
    status(out.paths.length ? `Captured ${out.paths.length} latest image(s).` : "No images found in Documents.");
  }
  catch(e){ status("ERROR: "+e.message); alert(e.message); }
  finally { setBusy(false); }
}
async function browseCoverImage(){
  try { const out = await post("/api/browse_file", {kind: "image"}); if(out.path){ set("coverImagePath", out.path); saveLastSettings(); } }
  catch(e){ status("ERROR: "+e.message); alert(e.message); }
}
async function browseMusic(){
  try { const out = await post("/api/browse_file", {kind: "music"}); if(out.path){ set("musicPath", out.path); saveLastSettings(); } }
  catch(e){ status("ERROR: "+e.message); alert(e.message); }
}
async function browseImageFolder(){
  try { const out = await post("/api/browse_dir", {}); if(out.path){ set("imageSourceDir", out.path); saveLastSettings(); await captureLatestImages(); } }
  catch(e){ status("ERROR: "+e.message); alert(e.message); }
}
async function generateCarousel(){ await runExport("/api/carousel"); }
async function generateReel(){ await runExport("/api/reel"); }
async function generateBoth(){ await runExport("/api/both"); }
async function exportCaption(){ await runExport("/api/caption"); }
async function exportMetadata(){ await runExport("/api/metadata"); }
async function runExport(path){
  setBusy(true, path.includes("reel") || path.includes("both") ? "Rendering video... this can take a minute" : "Exporting...");
  try { const out = await post(path, payload()); status(out.message); if (out.details) log(out.details.join("\n")); }
  catch(e){ status("ERROR: "+e.message); alert(e.message); }
  finally { setBusy(false); }
}
async function saveProject(){
  setBusy(true, "Saving project...");
  try { const out = await post("/api/save_project", payload()); set("projectJson", out.project_json); status(out.message); }
  catch(e){ status("ERROR: "+e.message); alert(e.message); }
  finally { setBusy(false); }
}
function loadProject(){
  const data = JSON.parse(val("projectJson"));
  set("title", data.title); set("description", data.description); set("category", data.category); set("tone", data.tone);
  set("dateMode", data.post_date ? "Custom Date" : "Current Date"); set("postDate", data.post_date || todayIso);
  set("carousel", data.carousel_content); set("reelScript", data.reel_script); set("caption", data.caption); set("coverText", data.cover_text);
  set("instagramTags", data.instagram_tags); set("youtubeTitle", data.youtube_title); set("youtubeDescription", data.youtube_description); set("youtubeTags", data.youtube_tags);
  for(const n of promptNames) set(promptId(n), (data.prompts||{})[n] || "");
  const d=data.design||{}; set("theme", d.theme); set("fontSize", d.font_size); set("fontFamily", d.font_family); set("footerText", d.footer_text);
  set("logoText", d.logo_text); set("alignment", d.alignment); set("speed", d.reel_animation_speed); set("durationMode", d.duration_mode);
  set("manualDuration", d.manual_scene_duration); set("bgType", d.reel_background_type); set("ctaOverride", d.cta_override);
  set("musicPath", d.background_music_path); set("musicVolume", d.background_music_volume); set("coverImagePath", d.cover_image_path); set("imageSourceDir", d.image_source_dir || "~/Documents");
  set("slideImagePaths", (d.slide_image_paths || []).join("\n"));
  syncCaptionTags();
  saveLastSettings();
  document.getElementById("promptBadge").textContent = Object.keys(data.prompts || {}).length + " prompts";
  status("Project loaded from JSON text.");
}
function copyPrompt(name){ navigator.clipboard.writeText(val(promptId(name))); status(name+" prompt copied."); }
function copyAllPrompts(){ navigator.clipboard.writeText(promptNames.map(n => "## "+n+" Prompt\n"+val(promptId(n))).join("\n\n")); status("All prompts copied."); }
function clearPrompts(){ for(const n of promptNames) set(promptId(n),""); status("Prompt outputs cleared."); }
loadLastSettings();
document.getElementById("instagramTags").addEventListener("input", syncCaptionTags);
document.getElementById("youtubeTags").addEventListener("input", syncCaptionTags);
for (const id of savedFieldIds) {
  const el = document.getElementById(id);
  el.addEventListener("input", saveLastSettings);
  el.addEventListener("change", saveLastSettings);
}
</script>
</body>
</html>
"""


def project_from_payload(data: dict) -> ProjectData:
    design = DesignSettings.from_dict(data.get("design") or {})
    design.post_date = data.get("post_date", "") or design.post_date
    return ProjectData(
        title=data.get("title", ""),
        description=data.get("description", ""),
        category=data.get("category", "General"),
        tone=data.get("tone", "Premium Editorial"),
        post_date=data.get("post_date", ""),
        prompts=data.get("prompts", {}),
        carousel_content=data.get("carousel_content", ""),
        reel_script=data.get("reel_script", ""),
        caption=data.get("caption", ""),
        cover_text=data.get("cover_text", ""),
        instagram_tags=data.get("instagram_tags", ""),
        youtube_title=data.get("youtube_title", ""),
        youtube_description=data.get("youtube_description", ""),
        youtube_tags=data.get("youtube_tags", ""),
        design=design,
        export_paths={"output_dir": data.get("output_dir", "exports")},
    )


def output_dirs(project: ProjectData) -> dict[str, Path]:
    requested = project.export_paths.get("output_dir", "exports").strip() or "exports"
    base_root = Path(requested).expanduser()
    if not base_root.is_absolute():
        base_root = ROOT / base_root
    base = base_root / slugify(project.title or "news_project")
    return ensure_output_dirs(base)


def human_size(path: Path) -> str:
    size = path.stat().st_size
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024 or unit == "GB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{size} B"
        size /= 1024
    return f"{path.stat().st_size} B"


def caption_text(project: ProjectData) -> str:
    return compose_caption_text(project.caption, project.instagram_tags, project.youtube_tags)


def platform_metadata_text(project: ProjectData) -> str:
    sections = [
        ("Instagram Caption", caption_text(project).strip()),
        ("Instagram Tags", project.instagram_tags),
        ("YouTube Title", project.youtube_title),
        ("YouTube Description", project.youtube_description),
        ("YouTube Tags", project.youtube_tags),
    ]
    return "\n\n".join(f"{title}\n{'=' * len(title)}\n{value.strip()}" for title, value in sections if value.strip()) + "\n"


def browse_file(kind: str) -> str:
    if kind == "music":
        title = "Choose Music File"
        extensions = ["mp3", "wav", "m4a", "aac", "ogg"]
    else:
        title = "Choose Image"
        extensions = ["png", "jpg", "jpeg", "webp", "avif"]
    if sys.platform == "darwin":
        ext_list = "{" + ",".join(extensions) + "}"
        script = f'POSIX path of (choose file with prompt "{title}" of type {ext_list})'
        return subprocess.check_output(["osascript", "-e", script], text=True).strip()
    from tkinter import Tk, filedialog
    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    filetypes = [(title, " ".join(f"*.{ext}" for ext in extensions)), ("All files", "*.*")]
    try:
        return filedialog.askopenfilename(title=title, filetypes=filetypes) or ""
    finally:
        root.destroy()


def browse_dir() -> str:
    if sys.platform == "darwin":
        script = 'POSIX path of (choose folder with prompt "Choose Image Source Folder")'
        return subprocess.check_output(["osascript", "-e", script], text=True).strip().rstrip("/")
    from tkinter import Tk, filedialog
    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        return filedialog.askdirectory(title="Choose Image Source Folder") or ""
    finally:
        root.destroy()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if urlparse(self.path).path == "/":
            self.respond_html(INDEX_HTML)
        else:
            self.respond_json({"error": "Not found"}, 404)

    def do_HEAD(self) -> None:
        if urlparse(self.path).path == "/":
            body = INDEX_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length) or b"{}")
            project = project_from_payload(data)
            path = urlparse(self.path).path
            if path == "/api/prompts":
                if not project.title.strip():
                    raise ValueError("News title cannot be empty.")
                if not project.description.strip():
                    raise ValueError("News description cannot be empty for prompt generation.")
                self.respond_json(
                    {
                        "prompts": PromptGenerator.generate(
                            project.title,
                            project.description,
                            project.category,
                            project.tone,
                            project.post_date,
                        )
                    }
                )
            elif path == "/api/clean":
                formatted, slides, warnings = ContentParser.clean_format(project.carousel_content)
                self.respond_json({"formatted": formatted, "slides": slides, "warnings": warnings})
            elif path == "/api/validate":
                slides, warnings = ContentParser.parse(project.carousel_content)
                self.respond_json({"slides": slides, "warnings": warnings, "valid": len(slides) == 10 and not warnings})
            elif path == "/api/parse_bundle":
                self.respond_json({"parts": ContentParser.parse_bundle(data.get("text", ""))})
            elif path == "/api/capture_images":
                self.respond_json({"paths": latest_document_images(10, data.get("folder") or None, fill=True)})
            elif path == "/api/browse_file":
                self.respond_json({"path": browse_file(data.get("kind", "image"))})
            elif path == "/api/browse_dir":
                self.respond_json({"path": browse_dir()})
            elif path in {"/api/carousel", "/api/reel", "/api/both", "/api/caption", "/api/metadata"}:
                self.handle_export(path, project)
            elif path == "/api/save_project":
                dirs = output_dirs(project)
                project_path = ProjectManager.save(project, dirs["base"] / "project.json")
                self.respond_json({"message": f"Saved project: {project_path}", "project_json": json.dumps(project.to_dict(), indent=2)})
            else:
                self.respond_json({"error": "Not found"}, 404)
        except Exception as exc:
            self.respond_json({"error": str(exc)}, 400)

    def handle_export(self, path: str, project: ProjectData) -> None:
        dirs = output_dirs(project)
        if path == "/api/caption":
            caption_path = dirs["base"] / "caption.txt"
            caption_path.write_text(caption_text(project), encoding="utf-8")
            self.respond_json({"message": f"Exported caption: {caption_path}"})
            return
        if path == "/api/metadata":
            metadata_path = dirs["base"] / "platform_metadata.txt"
            metadata_path.write_text(platform_metadata_text(project), encoding="utf-8")
            self.respond_json({"message": f"Exported platform metadata: {metadata_path}"})
            return
        slides, warnings = ContentParser.parse(project.carousel_content)
        if warnings or len(slides) != 10:
            raise ValueError("Carousel content must contain exactly 10 valid slides/scenes. " + " ".join(warnings))
        if project.design.slide_image_paths and len(project.design.slide_image_paths) < 10:
            project.design.slide_image_paths.extend(
                random.choice(project.design.slide_image_paths)
                for _ in range(10 - len(project.design.slide_image_paths))
            )
        if not project.design.slide_image_paths:
            project.design.slide_image_paths = latest_document_images(10, project.design.image_source_dir or None, fill=True)
        if project.design.slide_image_paths and not project.design.cover_image_path:
            project.design.cover_image_path = project.design.slide_image_paths[0]
        messages: list[str] = []
        details: list[str] = []
        if path in {"/api/carousel", "/api/both"}:
            paths = CarouselRenderer().render(slides, project.design, dirs["slides"])
            messages.append(f"Generated {len(paths)} slides in {dirs['slides']}")
            details.extend(f"{item.name}: {human_size(item)}" for item in paths)
        if path in {"/api/reel", "/api/both"}:
            video_path = ReelRenderer().render(slides, project.design, dirs["video"] / "reel.mp4")
            messages.append(f"Generated reel: {video_path}")
            details.append(f"{video_path.name}: {human_size(video_path)}")
        self.respond_json({"message": " | ".join(messages), "details": details})

    def respond_html(self, html: str) -> None:
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def respond_json(self, data: dict, status: int = 200) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        return


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://127.0.0.1:{PORT}"
    print(f"News Content Studio running at {url}")
    webbrowser.open(url)
    server.serve_forever()


if __name__ == "__main__":
    main()
