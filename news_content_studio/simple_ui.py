from __future__ import annotations

from datetime import date
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

from .content_parser import ContentParser
from .models import DesignSettings, ProjectData
from .project_manager import ProjectManager
from .prompt_generator import PromptGenerator
from .rendering import CarouselRenderer, ReelRenderer
from .theme_manager import ThemeManager
from .utils import compose_caption_text, ensure_output_dirs, open_folder, slugify


def today_display() -> str:
    return date.today().strftime("%d-%m-%Y")


class SimpleAppUI(tk.Tk):
    CATEGORIES = ["World", "Tech", "Business", "Politics", "Sports", "Local", "General"]
    TONES = ["Premium Editorial", "Serious", "Viral", "Breaking News", "Minimal Professional"]

    def __init__(self) -> None:
        super().__init__()
        self.title("News Content Studio")
        self.geometry("1280x900")
        self.configure(bg="#eef2f7")

        self.carousel_renderer = CarouselRenderer()
        self.reel_renderer = ReelRenderer()
        self.parsed_slides: list[str] = []
        self.prompts: dict[str, str] = {}

        self._build()
        self.status("Ready. Compatibility UI loaded.")

    def _build(self) -> None:
        header = tk.Frame(self, bg="#111827", height=64)
        header.pack(fill="x")
        tk.Label(header, text="News Content Studio", bg="#111827", fg="white", font=("Arial", 24, "bold")).pack(side="left", padx=18, pady=14)
        self.status_var = tk.StringVar()
        tk.Label(header, textvariable=self.status_var, bg="#111827", fg="#d1d5db", font=("Arial", 12)).pack(side="right", padx=18)

        canvas = tk.Canvas(self, bg="#eef2f7", highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient="vertical", command=canvas.yview)
        self.scroll_body = tk.Frame(canvas, bg="#eef2f7")
        self.scroll_body.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.scroll_body, anchor="nw", width=1220)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self._prompt_section()
        self._content_section()
        self._design_section()
        self._export_section()

    def section(self, title: str) -> tk.LabelFrame:
        frame = tk.LabelFrame(
            self.scroll_body,
            text=title,
            bg="white",
            fg="#111827",
            font=("Arial", 16, "bold"),
            bd=2,
            relief="groove",
            padx=14,
            pady=12,
        )
        frame.pack(fill="x", padx=18, pady=12)
        return frame

    def text(self, parent, height: int = 6, width: int = 52) -> tk.Text:
        box = tk.Text(
            parent,
            height=height,
            width=width,
            wrap="word",
            bg="#fff7cc",
            fg="#111827",
            insertbackground="#111827",
            bd=3,
            relief="solid",
            highlightthickness=2,
            highlightbackground="#2563eb",
            highlightcolor="#1d4ed8",
            font=("Arial", 13),
            padx=8,
            pady=8,
        )
        return box

    def entry(self, parent, width: int = 44) -> tk.Entry:
        return tk.Entry(
            parent,
            width=width,
            bg="#fff7cc",
            fg="#111827",
            insertbackground="#111827",
            bd=3,
            relief="solid",
            highlightthickness=2,
            highlightbackground="#2563eb",
            highlightcolor="#1d4ed8",
            font=("Arial", 13),
        )

    def button(self, parent, text: str, command) -> tk.Button:
        return tk.Button(parent, text=text, command=command, bg="#1d4ed8", fg="white", activebackground="#1e40af", activeforeground="white", bd=0, padx=12, pady=8, font=("Arial", 11, "bold"))

    def dropdown(self, parent, var: tk.StringVar, values: list[str]) -> tk.OptionMenu:
        menu = tk.OptionMenu(parent, var, *values)
        menu.configure(bg="#e5e7eb", fg="#111827", font=("Arial", 12), bd=1, relief="solid")
        return menu

    def field_label(self, parent, text: str, row: int, col: int) -> None:
        tk.Label(parent, text=text, bg="white", fg="#111827", anchor="w", font=("Arial", 12, "bold")).grid(row=row, column=col, sticky="w", pady=(8, 3))

    def _prompt_section(self) -> None:
        frame = self.section("Stage 1 - Prompt Generator")
        frame.columnconfigure(1, weight=1)

        self.field_label(frame, "News Title", 0, 0)
        self.title_entry = self.text(frame, 1, 56)
        self.title_entry.insert("1.0", "Type or paste news title here")
        self.title_entry.grid(row=1, column=0, sticky="ew", padx=(0, 14))

        self.field_label(frame, "Category", 0, 1)
        self.category_var = tk.StringVar(value="General")
        self.dropdown(frame, self.category_var, self.CATEGORIES).grid(row=1, column=1, sticky="ew")

        self.field_label(frame, "Tone", 0, 2)
        self.tone_var = tk.StringVar(value="Premium Editorial")
        self.dropdown(frame, self.tone_var, self.TONES).grid(row=1, column=2, sticky="ew", padx=(14, 0))

        self.field_label(frame, "Post Date", 2, 0)
        self.date_mode_var = tk.StringVar(value="Current Date")
        self.dropdown(frame, self.date_mode_var, ["Current Date", "Custom Date"]).grid(row=3, column=0, sticky="ew", padx=(0, 14))
        self.post_date_var = tk.StringVar(value=today_display())
        date_entry = self.entry(frame, 28)
        date_entry.configure(textvariable=self.post_date_var)
        date_entry.grid(row=3, column=1, sticky="ew")

        self.field_label(frame, "News Description", 4, 0)
        self.description_box = self.text(frame, 5, 112)
        self.description_box.insert("1.0", "Paste the news description here")
        self.description_box.grid(row=5, column=0, columnspan=3, sticky="ew")

        actions = tk.Frame(frame, bg="white")
        actions.grid(row=6, column=0, columnspan=3, sticky="w", pady=10)
        self.button(actions, "Generate Prompts", self.generate_prompts).pack(side="left", padx=(0, 8))
        self.button(actions, "Copy All Prompts", self.copy_all_prompts).pack(side="left", padx=8)
        self.button(actions, "Clear", self.clear_prompts).pack(side="left", padx=8)

        prompts = tk.Frame(frame, bg="white")
        prompts.grid(row=7, column=0, columnspan=3, sticky="ew")
        self.prompt_boxes: dict[str, tk.Text] = {}
        for i, name in enumerate(["Content Package"]):
            holder = tk.LabelFrame(prompts, text=name, bg="white", fg="#111827", font=("Arial", 12, "bold"), padx=8, pady=8)
            holder.grid(row=i // 2, column=i % 2, sticky="nsew", padx=6, pady=6)
            box = self.text(holder, 7, 54)
            box.pack(fill="both", expand=True)
            self.button(holder, f"Copy {name}", lambda n=name: self.copy_prompt(n)).pack(anchor="e", pady=(6, 0))
            self.prompt_boxes[name] = box

    def _content_section(self) -> None:
        frame = self.section("Stage 2 - AI Content Input")
        self.carousel_input = self.labeled_text(frame, "Carousel Content (Slide 1: ... Slide 10: ...)", 0, 0)
        self.reel_input = self.labeled_text(frame, "Reel Script / Voiceover", 0, 1)
        self.caption_input = self.labeled_text(frame, "Caption", 1, 0)
        self.cover_input = self.labeled_text(frame, "Cover Text", 1, 1)
        self.instagram_tags_input = self.labeled_text(frame, "Instagram Tags", 2, 0)
        self.youtube_title_input = self.labeled_text(frame, "YouTube Title", 2, 1)
        self.youtube_description_input = self.labeled_text(frame, "YouTube Description", 3, 0)
        self.youtube_tags_input = self.labeled_text(frame, "YouTube Tags", 3, 1)
        actions = tk.Frame(frame, bg="white")
        actions.grid(row=4, column=0, columnspan=2, sticky="w", pady=10)
        self.button(actions, "Clean and Format Content", self.clean_content).pack(side="left", padx=(0, 8))
        self.button(actions, "Validate Content", self.validate_content).pack(side="left")

    def labeled_text(self, parent, label: str, row: int, col: int) -> tk.Text:
        holder = tk.LabelFrame(parent, text=label, bg="white", fg="#111827", font=("Arial", 12, "bold"), padx=8, pady=8)
        holder.grid(row=row, column=col, sticky="nsew", padx=6, pady=6)
        box = self.text(holder, 8, 56)
        box.pack(fill="both", expand=True)
        return box

    def _design_section(self) -> None:
        frame = self.section("Design Settings")
        self.theme_var = self.setting_dropdown(frame, "Theme", list(ThemeManager.THEMES), "Premium Dark", 0, 0)
        self.font_size_var = self.setting_entry(frame, "Font Size", "58", 0, 1)
        self.font_family_var = self.setting_entry(frame, "Font Family", "Arial", 0, 2)
        self.footer_var = self.setting_entry(frame, "Footer / Handle", "@yourhandle", 1, 0)
        self.logo_var = self.setting_entry(frame, "Logo Text", "NEWS STUDIO", 1, 1)
        self.align_var = self.setting_dropdown(frame, "Text Alignment", ["Left", "Center", "Right"], "Left", 1, 2)
        self.speed_var = self.setting_entry(frame, "Reel Animation Speed", "1.0", 2, 0)
        self.duration_var = self.setting_dropdown(frame, "Scene Duration", ["Auto", "Manual"], "Auto", 2, 1)
        self.manual_duration_var = self.setting_entry(frame, "Manual Duration", "4.0", 2, 2)
        self.bg_var = self.setting_dropdown(frame, "Reel Background", ["Solid color", "Gradient", "Optional uploaded image"], "Gradient", 3, 0)
        self.cta_var = self.setting_entry(frame, "Final Slide Override", "", 3, 1)
        self.highlight_var = tk.BooleanVar(value=True)
        self.number_var = tk.BooleanVar(value=True)
        tk.Checkbutton(frame, text="Highlight keywords", variable=self.highlight_var, bg="white", font=("Arial", 12)).grid(row=4, column=0, sticky="w", pady=8)
        tk.Checkbutton(frame, text="Show slide numbers", variable=self.number_var, bg="white", font=("Arial", 12)).grid(row=4, column=1, sticky="w", pady=8)
        self.bg_image_var = tk.StringVar(value="")
        self.button(frame, "Choose Background Image", self.choose_background_image).grid(row=4, column=2, sticky="ew", padx=6)

    def setting_entry(self, parent, label: str, value: str, row: int, col: int) -> tk.StringVar:
        holder = tk.Frame(parent, bg="white")
        holder.grid(row=row, column=col, sticky="ew", padx=6, pady=6)
        tk.Label(holder, text=label, bg="white", fg="#111827", font=("Arial", 12, "bold")).pack(anchor="w")
        var = tk.StringVar(value=value)
        ent = self.entry(holder, 28)
        ent.configure(textvariable=var)
        ent.pack(fill="x", pady=(3, 0))
        return var

    def setting_dropdown(self, parent, label: str, values: list[str], value: str, row: int, col: int) -> tk.StringVar:
        holder = tk.Frame(parent, bg="white")
        holder.grid(row=row, column=col, sticky="ew", padx=6, pady=6)
        tk.Label(holder, text=label, bg="white", fg="#111827", font=("Arial", 12, "bold")).pack(anchor="w")
        var = tk.StringVar(value=value)
        self.dropdown(holder, var, values).pack(fill="x", pady=(3, 0))
        return var

    def _export_section(self) -> None:
        frame = self.section("Export / Output")
        self.output_dir_var = tk.StringVar(value=str(Path.cwd() / "exports"))
        tk.Label(frame, text="Output Folder", bg="white", fg="#111827", font=("Arial", 12, "bold")).grid(row=0, column=0, sticky="w")
        ent = self.entry(frame, 90)
        ent.configure(textvariable=self.output_dir_var)
        ent.grid(row=1, column=0, sticky="ew", pady=(3, 8))
        self.button(frame, "Choose Folder", self.choose_output_folder).grid(row=1, column=1, padx=8)

        actions = tk.Frame(frame, bg="white")
        actions.grid(row=2, column=0, columnspan=2, sticky="w", pady=8)
        for text, command in [
            ("Generate Carousel", self.generate_carousel),
            ("Generate Reel", self.generate_reel),
            ("Generate Both", self.generate_both),
            ("Export Caption TXT", self.export_caption),
            ("Export Platform Metadata", self.export_metadata),
            ("Save Project", self.save_project),
            ("Load Project", self.load_project),
            ("Open Output Folder", self.open_output),
        ]:
            self.button(actions, text, command).pack(side="left", padx=4, pady=4)

        self.export_log = self.text(frame, 8, 112)
        self.export_log.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))

    def generate_prompts(self) -> None:
        title = self.title_text()
        description = self.description_box.get("1.0", "end").strip()
        if title == "Type or paste news title here":
            title = ""
        if description == "Paste the news description here":
            description = ""
        if not title:
            self.error("News title cannot be empty.")
            return
        if not description:
            self.error("News description cannot be empty for prompt generation.")
            return
        self.prompts = PromptGenerator.generate(title, description, self.category_var.get(), self.tone_var.get(), self.post_date())
        for name, prompt in self.prompts.items():
            self.replace(self.prompt_boxes[name], prompt)
        self.status("Prompts generated.")

    def copy_prompt(self, name: str) -> None:
        self.clipboard_clear()
        self.clipboard_append(self.prompt_boxes[name].get("1.0", "end").strip())
        self.status(f"{name} prompt copied.")

    def copy_all_prompts(self) -> None:
        text = "\n\n".join(f"## {name} Prompt\n{box.get('1.0', 'end').strip()}" for name, box in self.prompt_boxes.items())
        self.clipboard_clear()
        self.clipboard_append(text)
        self.status("All prompts copied.")

    def clear_prompts(self) -> None:
        for box in self.prompt_boxes.values():
            self.replace(box, "")
        self.prompts = {}
        self.status("Prompt outputs cleared.")

    def clean_content(self) -> None:
        formatted, slides, warnings = ContentParser.clean_format(self.carousel_input.get("1.0", "end"))
        self.parsed_slides = slides
        self.replace(self.carousel_input, formatted)
        self.status("Content cleaned. " + " ".join(warnings) if warnings else "Content cleaned into 10 slides.")

    def validate_content(self) -> bool:
        slides, warnings = ContentParser.parse(self.carousel_input.get("1.0", "end"))
        self.parsed_slides = slides
        if warnings:
            self.error(" ".join(warnings))
            return False
        if len(slides) != 10:
            self.error(f"Expected exactly 10 slides/scenes, found {len(slides)}.")
            return False
        self.status("Content is valid: 10 slides detected.")
        return True

    def settings(self) -> DesignSettings:
        return DesignSettings(
            theme=self.theme_var.get(),
            font_size=self.to_int(self.font_size_var.get(), 58),
            font_family=self.font_family_var.get().strip() or "Arial",
            footer_text=self.footer_var.get().strip(),
            logo_text=self.logo_var.get().strip(),
            alignment=self.align_var.get(),
            reel_animation_speed=self.to_float(self.speed_var.get(), 1.0),
            duration_mode=self.duration_var.get(),
            manual_scene_duration=self.to_float(self.manual_duration_var.get(), 4.0),
            highlight_keywords=bool(self.highlight_var.get()),
            show_slide_numbers=bool(self.number_var.get()),
            reel_background_type=self.bg_var.get(),
            reel_background_image=self.bg_image_var.get(),
            cta_override=self.cta_var.get().strip(),
            post_date=self.post_date(),
        )

    def project(self) -> ProjectData:
        return ProjectData(
            title=self.title_text(),
            description=self.description_box.get("1.0", "end").strip(),
            category=self.category_var.get(),
            tone=self.tone_var.get(),
            post_date=self.post_date(),
            prompts={name: box.get("1.0", "end").strip() for name, box in self.prompt_boxes.items()},
            carousel_content=self.carousel_input.get("1.0", "end").strip(),
            reel_script=self.reel_input.get("1.0", "end").strip(),
            caption=self.caption_input.get("1.0", "end").strip(),
            cover_text=self.cover_input.get("1.0", "end").strip(),
            instagram_tags=self.instagram_tags_input.get("1.0", "end").strip(),
            youtube_title=self.youtube_title_input.get("1.0", "end").strip(),
            youtube_description=self.youtube_description_input.get("1.0", "end").strip(),
            youtube_tags=self.youtube_tags_input.get("1.0", "end").strip(),
            slides=self.parsed_slides,
            design=self.settings(),
            export_paths={"output_dir": self.output_dir_var.get()},
        )

    def output_dirs(self) -> dict[str, Path]:
        base = Path(self.output_dir_var.get()).expanduser() / slugify(self.title_text() or "news_project")
        return ensure_output_dirs(base)

    def valid_slides(self) -> list[str] | None:
        return self.parsed_slides if self.validate_content() and len(self.parsed_slides) == 10 else None

    def generate_carousel(self) -> None:
        slides = self.valid_slides()
        if not slides:
            return
        dirs = self.output_dirs()
        try:
            paths = self.carousel_renderer.render(slides, self.settings(), dirs["slides"])
        except Exception as exc:
            self.error(str(exc))
            return
        self.log(f"Generated {len(paths)} carousel PNGs in {dirs['slides']}")
        self.status("Carousel generated.")

    def generate_reel(self) -> None:
        slides = self.valid_slides()
        if not slides:
            return
        dirs = self.output_dirs()
        try:
            path = self.reel_renderer.render(slides, self.settings(), dirs["video"] / "reel.mp4")
        except Exception as exc:
            self.error(str(exc))
            return
        self.log(f"Generated reel video: {path}")
        self.status("Reel generated.")

    def generate_both(self) -> None:
        slides = self.valid_slides()
        if not slides:
            return
        dirs = self.output_dirs()
        try:
            slide_paths = self.carousel_renderer.render(slides, self.settings(), dirs["slides"])
            video_path = self.reel_renderer.render(slides, self.settings(), dirs["video"] / "reel.mp4")
        except Exception as exc:
            self.error(str(exc))
            return
        self.log(f"Generated {len(slide_paths)} slides and reel video: {video_path}")
        self.status("Carousel and reel generated.")

    def export_caption(self) -> None:
        dirs = self.output_dirs()
        path = dirs["base"] / "caption.txt"
        path.write_text(
            compose_caption_text(
                self.caption_input.get("1.0", "end").strip(),
                self.instagram_tags_input.get("1.0", "end").strip(),
                self.youtube_tags_input.get("1.0", "end").strip(),
            ),
            encoding="utf-8",
        )
        self.log(f"Exported caption: {path}")
        self.status("Caption exported.")

    def export_metadata(self) -> None:
        dirs = self.output_dirs()
        fields = [
            ("Instagram Caption", self.caption_input.get("1.0", "end").strip()),
            ("Instagram Tags", self.instagram_tags_input.get("1.0", "end").strip()),
            ("YouTube Title", self.youtube_title_input.get("1.0", "end").strip()),
            ("YouTube Description", self.youtube_description_input.get("1.0", "end").strip()),
            ("YouTube Tags", self.youtube_tags_input.get("1.0", "end").strip()),
        ]
        text = "\n\n".join(f"{label}\n{'=' * len(label)}\n{value}" for label, value in fields if value)
        path = dirs["base"] / "platform_metadata.txt"
        path.write_text(text + "\n", encoding="utf-8")
        self.log(f"Exported platform metadata: {path}")
        self.status("Platform metadata exported.")

    def save_project(self) -> None:
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON Project", "*.json")])
        if path:
            ProjectManager.save(self.project(), path)
            self.status("Project saved.")

    def load_project(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("JSON Project", "*.json")])
        if not path:
            return
        project = ProjectManager.load(path)
        self.replace(self.title_entry, project.title)
        self.replace(self.description_box, project.description)
        self.category_var.set(project.category)
        self.tone_var.set(project.tone)
        self.date_mode_var.set("Custom Date" if project.post_date else "Current Date")
        self.post_date_var.set(project.post_date or today_display())
        for name, box in self.prompt_boxes.items():
            self.replace(box, project.prompts.get(name, ""))
        self.replace(self.carousel_input, project.carousel_content)
        self.replace(self.reel_input, project.reel_script)
        self.replace(self.caption_input, project.caption)
        self.replace(self.cover_input, project.cover_text)
        self.replace(self.instagram_tags_input, project.instagram_tags)
        self.replace(self.youtube_title_input, project.youtube_title)
        self.replace(self.youtube_description_input, project.youtube_description)
        self.replace(self.youtube_tags_input, project.youtube_tags)
        self.replace(self.caption_input, compose_caption_text(project.caption, project.instagram_tags, project.youtube_tags))
        self.parsed_slides = project.slides
        self.status("Project loaded.")

    def choose_output_folder(self) -> None:
        path = filedialog.askdirectory()
        if path:
            self.output_dir_var.set(path)

    def choose_background_image(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.webp"), ("All files", "*.*")])
        if path:
            self.bg_image_var.set(path)
            self.bg_var.set("Optional uploaded image")

    def open_output(self) -> None:
        path = Path(self.output_dir_var.get()).expanduser()
        path.mkdir(parents=True, exist_ok=True)
        open_folder(path)

    def replace(self, box: tk.Text, value: str) -> None:
        box.delete("1.0", "end")
        if value:
            box.insert("1.0", value)

    def title_text(self) -> str:
        return self.title_entry.get("1.0", "end").strip()

    def post_date(self) -> str:
        if self.date_mode_var.get() == "Current Date":
            today = today_display()
            self.post_date_var.set(today)
            return today
        return self.post_date_var.get().strip()

    def status(self, message: str) -> None:
        self.status_var.set(message)
        self.log(message)

    def error(self, message: str) -> None:
        self.status_var.set(message)
        self.log("ERROR: " + message)
        messagebox.showerror("News Content Studio", message)

    def log(self, message: str) -> None:
        if hasattr(self, "export_log"):
            self.export_log.insert("end", message + "\n")
            self.export_log.see("end")

    @staticmethod
    def to_float(value: str, fallback: float) -> float:
        try:
            return float(value)
        except ValueError:
            return fallback

    @staticmethod
    def to_int(value: str, fallback: int) -> int:
        try:
            return int(float(value))
        except ValueError:
            return fallback
