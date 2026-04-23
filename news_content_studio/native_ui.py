from __future__ import annotations

from datetime import date
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from PIL import Image, ImageTk

from .content_parser import ContentParser
from .models import DesignSettings, ProjectData
from .project_manager import ProjectManager
from .prompt_generator import PromptGenerator
from .rendering import CarouselRenderer, ReelRenderer
from .theme_manager import ThemeManager
from .utils import compose_caption_text, ensure_output_dirs, open_folder, slugify


def today_display() -> str:
    return date.today().strftime("%d-%m-%Y")


class NativeAppUI(tk.Tk):
    CATEGORIES = ["World", "Tech", "Business", "Politics", "Sports", "Local", "General"]
    TONES = ["Premium Editorial", "Serious", "Viral", "Breaking News", "Minimal Professional"]

    def __init__(self) -> None:
        super().__init__()
        self.title("News Content Studio")
        self.geometry("1320x860")
        self.minsize(1100, 720)
        self.configure(bg="#0b0d12")

        self.prompts: dict[str, str] = {}
        self.parsed_slides: list[str] = []
        self.last_output_dir = Path.cwd() / "exports"
        self.carousel_renderer = CarouselRenderer()
        self.reel_renderer = ReelRenderer()
        self.preview_image_ref = None

        self._style()
        self._build()
        self._set_status("Ready. Native Tk compatibility mode is active.")

    def _style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background="#0b0d12", foreground="#f3f0e8", fieldbackground="#101620", font=("Arial", 13))
        style.configure("TFrame", background="#0b0d12")
        style.configure("Panel.TFrame", background="#121620")
        style.configure("TLabel", background="#0b0d12", foreground="#f3f0e8")
        style.configure("Panel.TLabel", background="#121620", foreground="#f3f0e8")
        style.configure("TButton", background="#1f5f8f", foreground="#ffffff", padding=8)
        style.configure("TNotebook", background="#0b0d12", borderwidth=0)
        style.configure("TNotebook.Tab", background="#1b2230", foreground="#f3f0e8", padding=(16, 8))
        style.map("TNotebook.Tab", background=[("selected", "#2d5d8a")])

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        shell = ttk.Frame(self, style="TFrame")
        shell.grid(row=0, column=0, sticky="nsew", padx=14, pady=14)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(1, weight=1)

        header = ttk.Frame(shell, style="TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(header, text="News Content Studio", font=("Arial", 28, "bold")).pack(side="left")
        self.status_var = tk.StringVar(value="")
        ttk.Label(header, textvariable=self.status_var, foreground="#aeb4c2").pack(side="right")

        self.tabs = ttk.Notebook(shell)
        self.tabs.grid(row=1, column=0, sticky="nsew")

        self._build_prompt_tab()
        self._build_content_tab()
        self._build_design_tab()
        self._build_export_tab()

    def _tab(self, name: str) -> ttk.Frame:
        frame = ttk.Frame(self.tabs, style="Panel.TFrame", padding=14)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        self.tabs.add(frame, text=name)
        return frame

    def _text(self, parent, height: int = 8) -> scrolledtext.ScrolledText:
        return scrolledtext.ScrolledText(
            parent,
            height=height,
            wrap="word",
            bg="#0f131c",
            fg="#f3f0e8",
            insertbackground="#f3f0e8",
            selectbackground="#2d5d8a",
            relief="flat",
            padx=10,
            pady=10,
            font=("Arial", 13),
        )

    def _build_prompt_tab(self) -> None:
        tab = self._tab("Prompt Generator")
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(0, weight=1)

        left = ttk.Frame(tab, style="Panel.TFrame", padding=14)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        left.columnconfigure(0, weight=1)
        ttk.Label(left, text="News Title", style="Panel.TLabel").grid(row=0, column=0, sticky="w")
        self.title_entry = ttk.Entry(left)
        self.title_entry.grid(row=1, column=0, sticky="ew", pady=(4, 12))
        ttk.Label(left, text="News Description", style="Panel.TLabel").grid(row=2, column=0, sticky="w")
        self.description_box = self._text(left, 9)
        self.description_box.grid(row=3, column=0, sticky="ew", pady=(4, 12))
        ttk.Label(left, text="Category", style="Panel.TLabel").grid(row=4, column=0, sticky="w")
        self.category_var = tk.StringVar(value="General")
        ttk.Combobox(left, textvariable=self.category_var, values=self.CATEGORIES, state="readonly").grid(row=5, column=0, sticky="ew", pady=(4, 12))
        ttk.Label(left, text="Tone", style="Panel.TLabel").grid(row=6, column=0, sticky="w")
        self.tone_var = tk.StringVar(value="Premium Editorial")
        ttk.Combobox(left, textvariable=self.tone_var, values=self.TONES, state="readonly").grid(row=7, column=0, sticky="ew", pady=(4, 16))
        ttk.Label(left, text="Post Date", style="Panel.TLabel").grid(row=8, column=0, sticky="w")
        self.date_mode_var = tk.StringVar(value="Current Date")
        ttk.Combobox(left, textvariable=self.date_mode_var, values=["Current Date", "Custom Date"], state="readonly").grid(row=9, column=0, sticky="ew", pady=(4, 8))
        self.post_date_var = tk.StringVar(value=today_display())
        ttk.Entry(left, textvariable=self.post_date_var).grid(row=10, column=0, sticky="ew", pady=(0, 16))
        ttk.Button(left, text="Generate Prompts", command=self.generate_prompts).grid(row=11, column=0, sticky="ew", pady=5)
        ttk.Button(left, text="Copy All Prompts", command=self.copy_all_prompts).grid(row=12, column=0, sticky="ew", pady=5)
        ttk.Button(left, text="Clear", command=self.clear_prompts).grid(row=13, column=0, sticky="ew", pady=5)

        prompt_tabs = ttk.Notebook(tab)
        prompt_tabs.grid(row=0, column=1, sticky="nsew")
        self.prompt_boxes: dict[str, scrolledtext.ScrolledText] = {}
        for name in ["Content Package"]:
            frame = ttk.Frame(prompt_tabs, style="Panel.TFrame", padding=8)
            frame.columnconfigure(0, weight=1)
            frame.rowconfigure(0, weight=1)
            prompt_tabs.add(frame, text=name)
            box = self._text(frame, 20)
            box.grid(row=0, column=0, sticky="nsew")
            ttk.Button(frame, text=f"Copy {name} Prompt", command=lambda n=name: self.copy_prompt(n)).grid(row=1, column=0, sticky="e", pady=(8, 0))
            self.prompt_boxes[name] = box

    def _build_content_tab(self) -> None:
        tab = self._tab("AI Content Input")
        for col in range(2):
            tab.columnconfigure(col, weight=1)
        for row in range(4):
            tab.rowconfigure(row, weight=1)
        self.carousel_input = self._labeled_text(tab, "Carousel Content", 0, 0)
        self.reel_input = self._labeled_text(tab, "Reel Script / Voiceover", 0, 1)
        self.caption_input = self._labeled_text(tab, "Caption", 1, 0)
        self.cover_input = self._labeled_text(tab, "Cover Text", 1, 1)
        self.instagram_tags_input = self._labeled_text(tab, "Instagram Tags", 2, 0)
        self.youtube_title_input = self._labeled_text(tab, "YouTube Title", 2, 1)
        self.youtube_description_input = self._labeled_text(tab, "YouTube Description", 3, 0)
        self.youtube_tags_input = self._labeled_text(tab, "YouTube Tags", 3, 1)
        buttons = ttk.Frame(tab, style="Panel.TFrame")
        buttons.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(buttons, text="Clean and Format Content", command=self.clean_content).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Validate Content", command=self.validate_content).pack(side="left")

    def _labeled_text(self, parent, label: str, row: int, column: int) -> scrolledtext.ScrolledText:
        holder = ttk.Frame(parent, style="Panel.TFrame", padding=10)
        holder.grid(row=row, column=column, sticky="nsew", padx=7, pady=7)
        holder.columnconfigure(0, weight=1)
        holder.rowconfigure(1, weight=1)
        ttk.Label(holder, text=label, style="Panel.TLabel", font=("Arial", 14, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 6))
        box = self._text(holder, 9)
        box.grid(row=1, column=0, sticky="nsew")
        return box

    def _build_design_tab(self) -> None:
        tab = self._tab("Design Settings")
        tab.columnconfigure(1, weight=1)
        controls = ttk.Frame(tab, style="Panel.TFrame", padding=14)
        controls.grid(row=0, column=0, sticky="nsw", padx=(0, 16))
        controls.columnconfigure(1, weight=1)

        self.theme_var = self._combo_row(controls, "Theme", list(ThemeManager.THEMES), "Premium Dark", 0)
        self.font_size_var = self._spin_row(controls, "Font Size", 34, 82, 58, 1)
        self.font_family_var = self._entry_row(controls, "Font Family", "Arial", 2)
        self.footer_var = self._entry_row(controls, "Footer / Handle", "@yourhandle", 3)
        self.logo_var = self._entry_row(controls, "Logo Text", "NEWS STUDIO", 4)
        self.align_var = self._combo_row(controls, "Text Alignment", ["Left", "Center", "Right"], "Left", 5)
        self.speed_var = self._spin_row(controls, "Reel Animation Speed", 0.5, 2.0, 1.0, 6, increment=0.1)
        self.duration_var = self._combo_row(controls, "Scene Duration", ["Auto", "Manual"], "Auto", 7)
        self.manual_duration_var = self._spin_row(controls, "Manual Duration", 2.5, 8.0, 4.0, 8, increment=0.5)
        self.highlight_var = tk.BooleanVar(value=True)
        self.number_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(controls, text="Highlight keywords", variable=self.highlight_var, command=self.update_preview).grid(row=9, column=0, columnspan=2, sticky="w", pady=7)
        ttk.Checkbutton(controls, text="Show slide numbers", variable=self.number_var, command=self.update_preview).grid(row=10, column=0, columnspan=2, sticky="w", pady=7)
        self.bg_var = self._combo_row(controls, "Reel Background", ["Solid color", "Gradient", "Optional uploaded image"], "Gradient", 11)
        ttk.Button(controls, text="Choose Background Image", command=self.choose_background_image).grid(row=12, column=0, columnspan=2, sticky="ew", pady=8)
        self.bg_image_var = tk.StringVar(value="")
        ttk.Label(controls, textvariable=self.bg_image_var, style="Panel.TLabel", wraplength=360).grid(row=13, column=0, columnspan=2, sticky="w")
        self.cta_var = self._entry_row(controls, "Final Slide Override", "", 14)
        ttk.Button(controls, text="Refresh Preview", command=self.update_preview).grid(row=15, column=0, columnspan=2, sticky="ew", pady=14)

        preview = ttk.Frame(tab, style="Panel.TFrame", padding=14)
        preview.grid(row=0, column=1, sticky="nsew")
        preview.columnconfigure(0, weight=1)
        ttk.Label(preview, text="Live Theme Preview", style="Panel.TLabel", font=("Arial", 18, "bold")).grid(row=0, column=0, sticky="w")
        self.preview_label = ttk.Label(preview, style="Panel.TLabel")
        self.preview_label.grid(row=1, column=0, pady=18)
        self.after(250, self.update_preview)

    def _combo_row(self, parent, label, values, value, row):
        ttk.Label(parent, text=label, style="Panel.TLabel").grid(row=row, column=0, sticky="w", pady=6)
        var = tk.StringVar(value=value)
        combo = ttk.Combobox(parent, textvariable=var, values=values, state="readonly")
        combo.grid(row=row, column=1, sticky="ew", padx=(12, 0), pady=6)
        combo.bind("<<ComboboxSelected>>", lambda _e: self.update_preview())
        return var

    def _entry_row(self, parent, label, value, row):
        ttk.Label(parent, text=label, style="Panel.TLabel").grid(row=row, column=0, sticky="w", pady=6)
        var = tk.StringVar(value=value)
        entry = ttk.Entry(parent, textvariable=var)
        entry.grid(row=row, column=1, sticky="ew", padx=(12, 0), pady=6)
        entry.bind("<KeyRelease>", lambda _e: self.update_preview())
        return var

    def _spin_row(self, parent, label, start, end, value, row, increment=1):
        ttk.Label(parent, text=label, style="Panel.TLabel").grid(row=row, column=0, sticky="w", pady=6)
        var = tk.DoubleVar(value=value)
        spin = ttk.Spinbox(parent, from_=start, to=end, increment=increment, textvariable=var, command=self.update_preview)
        spin.grid(row=row, column=1, sticky="ew", padx=(12, 0), pady=6)
        return var

    def _build_export_tab(self) -> None:
        tab = self._tab("Export / Output")
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(3, weight=1)
        self.output_dir_var = tk.StringVar(value=str(self.last_output_dir))
        ttk.Label(tab, text="Output Folder", style="Panel.TLabel", font=("Arial", 14, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 6))
        ttk.Entry(tab, textvariable=self.output_dir_var).grid(row=1, column=0, sticky="ew")
        ttk.Button(tab, text="Choose Folder", command=self.choose_output_folder).grid(row=1, column=1, padx=(10, 0))
        buttons = ttk.Frame(tab, style="Panel.TFrame")
        buttons.grid(row=2, column=0, columnspan=2, sticky="ew", pady=18)
        actions = [
            ("Generate Carousel", self.generate_carousel), ("Generate Reel", self.generate_reel), ("Generate Both", self.generate_both),
            ("Export Caption TXT", self.export_caption), ("Export Platform Metadata", self.export_metadata), ("Save Project", self.save_project), ("Load Project", self.load_project),
            ("Open Output Folder", self.open_output),
        ]
        for i, (label, command) in enumerate(actions):
            ttk.Button(buttons, text=label, command=command).grid(row=i // 3, column=i % 3, sticky="ew", padx=6, pady=6)
            buttons.columnconfigure(i % 3, weight=1)
        self.export_log = self._text(tab, 14)
        self.export_log.grid(row=3, column=0, columnspan=2, sticky="nsew")

    def generate_prompts(self) -> None:
        title = self.title_entry.get().strip()
        description = self.description_box.get("1.0", "end").strip()
        if not title:
            self._error("News title cannot be empty.")
            return
        if not description:
            self._error("News description cannot be empty for prompt generation.")
            return
        self.prompts = PromptGenerator.generate(title, description, self.category_var.get(), self.tone_var.get(), self.get_post_date())
        for name, prompt in self.prompts.items():
            self._replace_text(self.prompt_boxes[name], prompt)
        self._set_status("Prompts generated.")

    def copy_prompt(self, name: str) -> None:
        self.clipboard_clear()
        self.clipboard_append(self.prompt_boxes[name].get("1.0", "end").strip())
        self._set_status(f"{name} prompt copied.")

    def copy_all_prompts(self) -> None:
        text = "\n\n".join(f"## {name} Prompt\n{box.get('1.0', 'end').strip()}" for name, box in self.prompt_boxes.items())
        self.clipboard_clear()
        self.clipboard_append(text)
        self._set_status("All prompts copied.")

    def clear_prompts(self) -> None:
        for box in self.prompt_boxes.values():
            self._replace_text(box, "")
        self.prompts = {}
        self._set_status("Prompt outputs cleared.")

    def clean_content(self) -> None:
        formatted, slides, warnings = ContentParser.clean_format(self.carousel_input.get("1.0", "end"))
        self.parsed_slides = slides
        self._replace_text(self.carousel_input, formatted)
        self._set_status("Content cleaned. " + " ".join(warnings) if warnings else "Content cleaned into 10 slides.")

    def validate_content(self) -> bool:
        slides, warnings = ContentParser.parse(self.carousel_input.get("1.0", "end"))
        self.parsed_slides = slides
        if warnings:
            self._error(" ".join(warnings))
            return False
        if len(slides) != 10:
            self._error(f"Expected exactly 10 slides/scenes, found {len(slides)}.")
            return False
        self._set_status("Content is valid: 10 slides detected.")
        return True

    def get_settings(self) -> DesignSettings:
        return DesignSettings(
            theme=self.theme_var.get(),
            font_size=int(float(self.font_size_var.get())),
            font_family=self.font_family_var.get().strip() or "Arial",
            footer_text=self.footer_var.get().strip(),
            logo_text=self.logo_var.get().strip(),
            alignment=self.align_var.get(),
            reel_animation_speed=float(self.speed_var.get()),
            duration_mode=self.duration_var.get(),
            manual_scene_duration=float(self.manual_duration_var.get()),
            highlight_keywords=bool(self.highlight_var.get()),
            show_slide_numbers=bool(self.number_var.get()),
            reel_background_type=self.bg_var.get(),
            reel_background_image=self.bg_image_var.get(),
            cta_override=self.cta_var.get().strip(),
            post_date=self.get_post_date(),
        )

    def get_project(self) -> ProjectData:
        return ProjectData(
            title=self.title_entry.get().strip(),
            description=self.description_box.get("1.0", "end").strip(),
            category=self.category_var.get(),
            tone=self.tone_var.get(),
            post_date=self.get_post_date(),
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
            design=self.get_settings(),
            export_paths={"output_dir": self.output_dir_var.get()},
        )

    def output_dirs(self) -> dict[str, Path]:
        base = Path(self.output_dir_var.get()).expanduser() / slugify(self.title_entry.get().strip() or "news_project")
        self.last_output_dir = base
        return ensure_output_dirs(base)

    def _validated_slides(self) -> list[str] | None:
        return self.parsed_slides if self.validate_content() and len(self.parsed_slides) == 10 else None

    def generate_carousel(self) -> None:
        slides = self._validated_slides()
        if not slides:
            return
        dirs = self.output_dirs()
        try:
            paths = self.carousel_renderer.render(slides, self.get_settings(), dirs["slides"])
        except Exception as exc:
            self._error(str(exc))
            return
        self._log(f"Generated {len(paths)} carousel PNGs in {dirs['slides']}")
        self._set_status("Carousel generated.")

    def generate_reel(self) -> None:
        slides = self._validated_slides()
        if not slides:
            return
        dirs = self.output_dirs()
        try:
            path = self.reel_renderer.render(slides, self.get_settings(), dirs["video"] / "reel.mp4")
        except Exception as exc:
            self._error(str(exc))
            return
        self._log(f"Generated reel video: {path}")
        self._set_status("Reel generated.")

    def generate_both(self) -> None:
        slides = self._validated_slides()
        if not slides:
            return
        dirs = self.output_dirs()
        try:
            slide_paths = self.carousel_renderer.render(slides, self.get_settings(), dirs["slides"])
            video_path = self.reel_renderer.render(slides, self.get_settings(), dirs["video"] / "reel.mp4")
        except Exception as exc:
            self._error(str(exc))
            return
        self._log(f"Generated {len(slide_paths)} slides and reel video: {video_path}")
        self._set_status("Carousel and reel generated.")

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
        self._log(f"Exported caption: {path}")
        self._set_status("Caption exported.")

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
        self._log(f"Exported platform metadata: {path}")
        self._set_status("Platform metadata exported.")

    def save_project(self) -> None:
        dirs = self.output_dirs()
        path = filedialog.asksaveasfilename(initialdir=str(dirs["base"]), initialfile="project.json", defaultextension=".json", filetypes=[("JSON Project", "*.json")])
        if path:
            ProjectManager.save(self.get_project(), path)
            self._set_status("Project saved.")

    def load_project(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("JSON Project", "*.json")])
        if not path:
            return
        try:
            self.apply_project(ProjectManager.load(path))
        except Exception as exc:
            self._error(f"Could not load project: {exc}")
            return
        self._set_status("Project loaded.")

    def apply_project(self, project: ProjectData) -> None:
        self.title_entry.delete(0, "end")
        self.title_entry.insert(0, project.title)
        self._replace_text(self.description_box, project.description)
        self.category_var.set(project.category)
        self.tone_var.set(project.tone)
        self.date_mode_var.set("Custom Date" if project.post_date else "Current Date")
        self.post_date_var.set(project.post_date or today_display())
        for name, box in self.prompt_boxes.items():
            self._replace_text(box, project.prompts.get(name, ""))
        self._replace_text(self.carousel_input, project.carousel_content)
        self._replace_text(self.reel_input, project.reel_script)
        self._replace_text(self.caption_input, project.caption)
        self._replace_text(self.cover_input, project.cover_text)
        self._replace_text(self.instagram_tags_input, project.instagram_tags)
        self._replace_text(self.youtube_title_input, project.youtube_title)
        self._replace_text(self.youtube_description_input, project.youtube_description)
        self._replace_text(self.youtube_tags_input, project.youtube_tags)
        self._replace_text(self.caption_input, compose_caption_text(project.caption, project.instagram_tags, project.youtube_tags))
        self.parsed_slides = project.slides
        self.theme_var.set(project.design.theme)
        self.font_size_var.set(project.design.font_size)
        self.font_family_var.set(project.design.font_family)
        self.footer_var.set(project.design.footer_text)
        self.logo_var.set(project.design.logo_text)
        self.align_var.set(project.design.alignment)
        self.speed_var.set(project.design.reel_animation_speed)
        self.duration_var.set(project.design.duration_mode)
        self.manual_duration_var.set(project.design.manual_scene_duration)
        self.highlight_var.set(project.design.highlight_keywords)
        self.number_var.set(project.design.show_slide_numbers)
        self.bg_var.set(project.design.reel_background_type)
        self.bg_image_var.set(project.design.reel_background_image)
        self.cta_var.set(project.design.cta_override)
        if project.export_paths.get("output_dir"):
            self.output_dir_var.set(project.export_paths["output_dir"])
        self.update_preview()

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
        try:
            open_folder(path)
        except Exception as exc:
            self._error(f"Could not open folder: {exc}")

    def update_preview(self) -> None:
        if not hasattr(self, "preview_label"):
            return
        sample = self.parsed_slides[0] if self.parsed_slides else "Major update reshapes the story and what comes next"
        image = self.carousel_renderer._render_slide(1, sample, self.get_settings())
        image.thumbnail((360, 450), Image.Resampling.LANCZOS)
        self.preview_image_ref = ImageTk.PhotoImage(image)
        self.preview_label.configure(image=self.preview_image_ref)

    def _replace_text(self, box, value: str) -> None:
        box.delete("1.0", "end")
        if value:
            box.insert("1.0", value)

    def get_post_date(self) -> str:
        if self.date_mode_var.get() == "Current Date":
            today = today_display()
            self.post_date_var.set(today)
            return today
        return self.post_date_var.get().strip()

    def _set_status(self, message: str) -> None:
        self.status_var.set(message)
        self._log(message)

    def _error(self, message: str) -> None:
        self.status_var.set(message)
        self._log("ERROR: " + message)
        messagebox.showerror("News Content Studio", message)

    def _log(self, message: str) -> None:
        if hasattr(self, "export_log"):
            self.export_log.insert("end", message + "\n")
            self.export_log.see("end")
