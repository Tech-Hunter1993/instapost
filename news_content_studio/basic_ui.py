from __future__ import annotations

from datetime import date
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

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


class BasicAppUI(tk.Tk):
    CATEGORIES = ["World", "Tech", "Business", "Politics", "Sports", "Local", "General"]
    TONES = ["Premium Editorial", "Serious", "Viral", "Breaking News", "Minimal Professional"]

    def __init__(self) -> None:
        super().__init__()
        self.title("News Content Studio")
        self.geometry("1320x860")
        self.minsize(1080, 700)
        self.configure(bg="#f4f6f8")
        self.lift()
        self.focus_force()

        self.prompts: dict[str, str] = {}
        self.parsed_slides: list[str] = []
        self.last_output_dir = Path.cwd() / "exports"
        self.carousel_renderer = CarouselRenderer()
        self.reel_renderer = ReelRenderer()
        self.preview_ref = None

        self.colors = {
            "bg": "#f4f6f8",
            "sidebar": "#111827",
            "panel": "#ffffff",
            "text": "#111827",
            "muted": "#4b5563",
            "accent": "#1d4ed8",
            "danger": "#b91c1c",
            "input": "#ffffff",
        }
        self._build()
        self.show_page("Prompt Generator")
        self.after(250, self.update_preview)
        self.set_status("Ready. Plain Tk compatibility mode is active.")

    def _build(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        sidebar = tk.Frame(self, bg=self.colors["sidebar"], width=230)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        tk.Label(sidebar, text="News Content\nStudio", bg=self.colors["sidebar"], fg="white", font=("Arial", 26, "bold"), justify="left").pack(
            anchor="w", padx=20, pady=(26, 18)
        )
        self.nav_buttons: dict[str, tk.Button] = {}
        for name in ["Prompt Generator", "AI Content Input", "Design Settings", "Export / Output"]:
            btn = tk.Button(
                sidebar,
                text=name,
                anchor="w",
                bg="#1f2937",
                fg="white",
                activebackground="#2563eb",
                activeforeground="white",
                relief="flat",
                padx=14,
                pady=12,
                command=lambda n=name: self.show_page(n),
                font=("Arial", 13, "bold"),
            )
            btn.pack(fill="x", padx=14, pady=5)
            self.nav_buttons[name] = btn
        self.status_var = tk.StringVar(value="")
        tk.Label(sidebar, textvariable=self.status_var, bg=self.colors["sidebar"], fg="#d1d5db", wraplength=190, justify="left").pack(
            side="bottom", fill="x", padx=20, pady=22
        )

        self.content = tk.Frame(self, bg=self.colors["bg"])
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)
        self.pages: dict[str, tk.Frame] = {}
        self.pages["Prompt Generator"] = self._prompt_page()
        self.pages["AI Content Input"] = self._content_page()
        self.pages["Design Settings"] = self._design_page()
        self.pages["Export / Output"] = self._export_page()

    def page_base(self, title: str) -> tuple[tk.Frame, tk.Frame]:
        page = tk.Frame(self.content, bg=self.colors["bg"])
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)
        tk.Label(page, text=title, bg=self.colors["bg"], fg=self.colors["text"], font=("Arial", 26, "bold")).grid(
            row=0, column=0, sticky="w", padx=22, pady=(18, 8)
        )
        body = tk.Frame(page, bg=self.colors["bg"])
        body.grid(row=1, column=0, sticky="nsew", padx=18, pady=12)
        return page, body

    def panel(self, parent) -> tk.Frame:
        return tk.Frame(parent, bg=self.colors["panel"], highlightbackground="#d8dee8", highlightthickness=1)

    def label(self, parent, text: str, **kwargs) -> tk.Label:
        return tk.Label(parent, text=text, bg=kwargs.pop("bg", self.colors["panel"]), fg=self.colors["text"], anchor="w", **kwargs)

    def text_box(self, parent, height: int = 8) -> tk.Text:
        frame = tk.Frame(parent, bg=self.colors["input"], highlightbackground="#cbd5e1", highlightthickness=1)
        text = tk.Text(frame, height=height, wrap="word", bg=self.colors["input"], fg=self.colors["text"], insertbackground=self.colors["text"], relief="flat", padx=10, pady=10, font=("Arial", 13))
        scroll = tk.Scrollbar(frame, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        text.wrapper = frame  # type: ignore[attr-defined]
        return text

    def entry(self, parent, textvariable: tk.StringVar | None = None) -> tk.Entry:
        return tk.Entry(parent, textvariable=textvariable, bg=self.colors["input"], fg=self.colors["text"], relief="solid", bd=1, font=("Arial", 13))

    def button(self, parent, text: str, command) -> tk.Button:
        return tk.Button(parent, text=text, command=command, bg=self.colors["accent"], fg="white", activebackground="#1e40af", activeforeground="white", relief="flat", padx=12, pady=9, font=("Arial", 12, "bold"))

    def option(self, parent, variable: tk.StringVar, values: list[str]) -> tk.OptionMenu:
        menu = tk.OptionMenu(parent, variable, *values)
        menu.configure(bg="#e5e7eb", fg=self.colors["text"], activebackground="#dbeafe", relief="flat", font=("Arial", 12))
        return menu

    def show_page(self, name: str) -> None:
        for page in self.pages.values():
            page.grid_forget()
        self.pages[name].grid(row=0, column=0, sticky="nsew")
        for label, btn in self.nav_buttons.items():
            btn.configure(bg="#2563eb" if label == name else "#1f2937")

    def _prompt_page(self) -> tk.Frame:
        page, body = self.page_base("Prompt Generator")
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        left = self.panel(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        left.grid_columnconfigure(0, weight=1)
        self.label(left, "News Title", font=("Arial", 12, "bold")).grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 4))
        self.title_entry = self.entry(left)
        self.title_entry.grid(row=1, column=0, sticky="ew", padx=14)
        self.label(left, "News Description", font=("Arial", 12, "bold")).grid(row=2, column=0, sticky="ew", padx=14, pady=(12, 4))
        self.description_box = self.text_box(left, 9)
        self.description_box.wrapper.grid(row=3, column=0, sticky="ew", padx=14)
        self.category_var = tk.StringVar(value="General")
        self.tone_var = tk.StringVar(value="Premium Editorial")
        self.label(left, "Category", font=("Arial", 12, "bold")).grid(row=4, column=0, sticky="ew", padx=14, pady=(12, 4))
        self.option(left, self.category_var, self.CATEGORIES).grid(row=5, column=0, sticky="ew", padx=14)
        self.label(left, "Tone", font=("Arial", 12, "bold")).grid(row=6, column=0, sticky="ew", padx=14, pady=(12, 4))
        self.option(left, self.tone_var, self.TONES).grid(row=7, column=0, sticky="ew", padx=14)
        self.date_mode_var = tk.StringVar(value="Current Date")
        self.post_date_var = tk.StringVar(value=today_display())
        self.label(left, "Post Date", font=("Arial", 12, "bold")).grid(row=8, column=0, sticky="ew", padx=14, pady=(12, 4))
        self.option(left, self.date_mode_var, ["Current Date", "Custom Date"]).grid(row=9, column=0, sticky="ew", padx=14)
        self.entry(left, self.post_date_var).grid(row=10, column=0, sticky="ew", padx=14, pady=(8, 0))
        self.button(left, "Generate Prompts", self.generate_prompts).grid(row=11, column=0, sticky="ew", padx=14, pady=(18, 6))
        self.button(left, "Copy All Prompts", self.copy_all_prompts).grid(row=12, column=0, sticky="ew", padx=14, pady=6)
        self.button(left, "Clear", self.clear_prompts).grid(row=13, column=0, sticky="ew", padx=14, pady=6)

        right = self.panel(body)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        tabbar = tk.Frame(right, bg=self.colors["panel"])
        tabbar.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 0))
        self.prompt_stack = tk.Frame(right, bg=self.colors["panel"])
        self.prompt_stack.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        self.prompt_stack.grid_columnconfigure(0, weight=1)
        self.prompt_stack.grid_rowconfigure(0, weight=1)
        self.prompt_frames: dict[str, tk.Frame] = {}
        self.prompt_boxes: dict[str, tk.Text] = {}
        for name in ["Content Package"]:
            tk.Button(tabbar, text=name, command=lambda n=name: self.show_prompt(n), bg="#e5e7eb", relief="flat", padx=10, pady=6).pack(side="left", padx=3)
            frame = tk.Frame(self.prompt_stack, bg=self.colors["panel"])
            frame.grid_columnconfigure(0, weight=1)
            frame.grid_rowconfigure(0, weight=1)
            box = self.text_box(frame, 18)
            box.wrapper.grid(row=0, column=0, sticky="nsew")
            self.button(frame, f"Copy {name} Prompt", lambda n=name: self.copy_prompt(n)).grid(row=1, column=0, sticky="e", pady=(8, 0))
            self.prompt_frames[name] = frame
            self.prompt_boxes[name] = box
        self.show_prompt("Carousel")
        return page

    def show_prompt(self, name: str) -> None:
        for frame in self.prompt_frames.values():
            frame.grid_forget()
        self.prompt_frames[name].grid(row=0, column=0, sticky="nsew")

    def _content_page(self) -> tk.Frame:
        page, body = self.page_base("AI Content Input")
        body.grid_columnconfigure((0, 1), weight=1)
        body.grid_rowconfigure((0, 1, 2, 3), weight=1)
        self.carousel_input = self.labeled_text(body, "Carousel Content", 0, 0)
        self.reel_input = self.labeled_text(body, "Reel Script / Voiceover", 0, 1)
        self.caption_input = self.labeled_text(body, "Caption", 1, 0)
        self.cover_input = self.labeled_text(body, "Cover Text", 1, 1)
        self.instagram_tags_input = self.labeled_text(body, "Instagram Tags", 2, 0)
        self.youtube_title_input = self.labeled_text(body, "YouTube Title", 2, 1)
        self.youtube_description_input = self.labeled_text(body, "YouTube Description", 3, 0)
        self.youtube_tags_input = self.labeled_text(body, "YouTube Tags", 3, 1)
        actions = tk.Frame(body, bg=self.colors["bg"])
        actions.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.button(actions, "Clean and Format Content", self.clean_content).pack(side="left", padx=(0, 8))
        self.button(actions, "Validate Content", self.validate_content).pack(side="left")
        return page

    def labeled_text(self, parent, title: str, row: int, column: int) -> tk.Text:
        holder = self.panel(parent)
        holder.grid(row=row, column=column, sticky="nsew", padx=7, pady=7)
        holder.grid_columnconfigure(0, weight=1)
        holder.grid_rowconfigure(1, weight=1)
        self.label(holder, title, font=("Arial", 13, "bold")).grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))
        box = self.text_box(holder, 9)
        box.wrapper.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        return box

    def _design_page(self) -> tk.Frame:
        page, body = self.page_base("Design Settings")
        body.grid_columnconfigure(1, weight=1)
        controls = self.panel(body)
        controls.grid(row=0, column=0, sticky="nsw", padx=(0, 14))
        controls.grid_columnconfigure(1, weight=1)
        self.theme_var = self.row_option(controls, "Theme", list(ThemeManager.THEMES), "Premium Dark", 0)
        self.font_size_var = self.row_entry(controls, "Font Size", "58", 1)
        self.font_family_var = self.row_entry(controls, "Font Family", "Arial", 2)
        self.footer_var = self.row_entry(controls, "Footer / Handle", "@yourhandle", 3)
        self.logo_var = self.row_entry(controls, "Logo Text", "NEWS STUDIO", 4)
        self.align_var = self.row_option(controls, "Text Alignment", ["Left", "Center", "Right"], "Left", 5)
        self.speed_var = self.row_entry(controls, "Reel Animation Speed", "1.0", 6)
        self.duration_var = self.row_option(controls, "Scene Duration", ["Auto", "Manual"], "Auto", 7)
        self.manual_duration_var = self.row_entry(controls, "Manual Duration", "4.0", 8)
        self.highlight_var = tk.BooleanVar(value=True)
        self.number_var = tk.BooleanVar(value=True)
        tk.Checkbutton(controls, text="Highlight keywords", variable=self.highlight_var, bg=self.colors["panel"], anchor="w").grid(row=9, column=0, columnspan=2, sticky="w", padx=12, pady=7)
        tk.Checkbutton(controls, text="Show slide numbers", variable=self.number_var, bg=self.colors["panel"], anchor="w").grid(row=10, column=0, columnspan=2, sticky="w", padx=12, pady=7)
        self.bg_var = self.row_option(controls, "Reel Background", ["Solid color", "Gradient", "Optional uploaded image"], "Gradient", 11)
        self.button(controls, "Choose Background Image", self.choose_background_image).grid(row=12, column=0, columnspan=2, sticky="ew", padx=12, pady=8)
        self.bg_image_var = tk.StringVar(value="")
        self.label(controls, "", textvariable=self.bg_image_var, wraplength=360).grid(row=13, column=0, columnspan=2, sticky="w", padx=12)
        self.cta_var = self.row_entry(controls, "Final Slide Override", "", 14)
        self.button(controls, "Refresh Preview", self.update_preview).grid(row=15, column=0, columnspan=2, sticky="ew", padx=12, pady=12)

        preview = self.panel(body)
        preview.grid(row=0, column=1, sticky="nsew")
        preview.grid_columnconfigure(0, weight=1)
        self.label(preview, "Live Theme Preview", font=("Arial", 18, "bold")).grid(row=0, column=0, sticky="w", padx=14, pady=14)
        self.preview_label = tk.Label(preview, bg=self.colors["panel"])
        self.preview_label.grid(row=1, column=0, pady=12)
        return page

    def row_entry(self, parent, label: str, value: str, row: int) -> tk.StringVar:
        self.label(parent, label).grid(row=row, column=0, sticky="w", padx=12, pady=6)
        var = tk.StringVar(value=value)
        self.entry(parent, var).grid(row=row, column=1, sticky="ew", padx=12, pady=6)
        return var

    def row_option(self, parent, label: str, values: list[str], value: str, row: int) -> tk.StringVar:
        self.label(parent, label).grid(row=row, column=0, sticky="w", padx=12, pady=6)
        var = tk.StringVar(value=value)
        self.option(parent, var, values).grid(row=row, column=1, sticky="ew", padx=12, pady=6)
        return var

    def _export_page(self) -> tk.Frame:
        page, body = self.page_base("Export / Output")
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(3, weight=1)
        panel = self.panel(body)
        panel.grid(row=0, column=0, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(3, weight=1)
        self.output_dir_var = tk.StringVar(value=str(self.last_output_dir))
        self.label(panel, "Output Folder", font=("Arial", 13, "bold")).grid(row=0, column=0, sticky="w", padx=14, pady=(14, 6))
        self.entry(panel, self.output_dir_var).grid(row=1, column=0, sticky="ew", padx=14)
        self.button(panel, "Choose Folder", self.choose_output_folder).grid(row=1, column=1, padx=14)
        actions = tk.Frame(panel, bg=self.colors["panel"])
        actions.grid(row=2, column=0, columnspan=2, sticky="ew", padx=14, pady=16)
        for col in range(3):
            actions.grid_columnconfigure(col, weight=1)
        buttons = [
            ("Generate Carousel", self.generate_carousel), ("Generate Reel", self.generate_reel), ("Generate Both", self.generate_both),
            ("Export Caption TXT", self.export_caption), ("Export Platform Metadata", self.export_metadata), ("Save Project", self.save_project), ("Load Project", self.load_project),
            ("Open Output Folder", self.open_output),
        ]
        for index, (text, command) in enumerate(buttons):
            self.button(actions, text, command).grid(row=index // 3, column=index % 3, sticky="ew", padx=6, pady=6)
        self.export_log = self.text_box(panel, 14)
        self.export_log.wrapper.grid(row=3, column=0, columnspan=2, sticky="nsew", padx=14, pady=(0, 14))
        return page

    def generate_prompts(self) -> None:
        title = self.title_entry.get().strip()
        description = self.description_box.get("1.0", "end").strip()
        if not title:
            self.error("News title cannot be empty.")
            return
        if not description:
            self.error("News description cannot be empty for prompt generation.")
            return
        self.prompts = PromptGenerator.generate(title, description, self.category_var.get(), self.tone_var.get(), self.post_date())
        for name, prompt in self.prompts.items():
            self.replace_text(self.prompt_boxes[name], prompt)
        self.set_status("Prompts generated.")

    def copy_prompt(self, name: str) -> None:
        self.clipboard_clear()
        self.clipboard_append(self.prompt_boxes[name].get("1.0", "end").strip())
        self.set_status(f"{name} prompt copied.")

    def copy_all_prompts(self) -> None:
        text = "\n\n".join(f"## {name} Prompt\n{box.get('1.0', 'end').strip()}" for name, box in self.prompt_boxes.items())
        self.clipboard_clear()
        self.clipboard_append(text)
        self.set_status("All prompts copied.")

    def clear_prompts(self) -> None:
        for box in self.prompt_boxes.values():
            self.replace_text(box, "")
        self.prompts = {}
        self.set_status("Prompt outputs cleared.")

    def clean_content(self) -> None:
        formatted, slides, warnings = ContentParser.clean_format(self.carousel_input.get("1.0", "end"))
        self.parsed_slides = slides
        self.replace_text(self.carousel_input, formatted)
        self.set_status("Content cleaned. " + " ".join(warnings) if warnings else "Content cleaned into 10 slides.")

    def validate_content(self) -> bool:
        slides, warnings = ContentParser.parse(self.carousel_input.get("1.0", "end"))
        self.parsed_slides = slides
        if warnings:
            self.error(" ".join(warnings))
            return False
        if len(slides) != 10:
            self.error(f"Expected exactly 10 slides/scenes, found {len(slides)}.")
            return False
        self.set_status("Content is valid: 10 slides detected.")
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
            title=self.title_entry.get().strip(),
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
        base = Path(self.output_dir_var.get()).expanduser() / slugify(self.title_entry.get().strip() or "news_project")
        self.last_output_dir = base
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
        self.set_status("Carousel generated.")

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
        self.set_status("Reel generated.")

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
        self.set_status("Carousel and reel generated.")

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
        self.set_status("Caption exported.")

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
        self.set_status("Platform metadata exported.")

    def save_project(self) -> None:
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON Project", "*.json")])
        if path:
            ProjectManager.save(self.project(), path)
            self.set_status("Project saved.")

    def load_project(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("JSON Project", "*.json")])
        if not path:
            return
        try:
            project = ProjectManager.load(path)
        except Exception as exc:
            self.error(f"Could not load project: {exc}")
            return
        self.title_entry.delete(0, "end")
        self.title_entry.insert(0, project.title)
        self.replace_text(self.description_box, project.description)
        self.category_var.set(project.category)
        self.tone_var.set(project.tone)
        self.date_mode_var.set("Custom Date" if project.post_date else "Current Date")
        self.post_date_var.set(project.post_date or today_display())
        for name, box in self.prompt_boxes.items():
            self.replace_text(box, project.prompts.get(name, ""))
        self.replace_text(self.carousel_input, project.carousel_content)
        self.replace_text(self.reel_input, project.reel_script)
        self.replace_text(self.caption_input, project.caption)
        self.replace_text(self.cover_input, project.cover_text)
        self.replace_text(self.instagram_tags_input, project.instagram_tags)
        self.replace_text(self.youtube_title_input, project.youtube_title)
        self.replace_text(self.youtube_description_input, project.youtube_description)
        self.replace_text(self.youtube_tags_input, project.youtube_tags)
        self.replace_text(self.caption_input, compose_caption_text(project.caption, project.instagram_tags, project.youtube_tags))
        self.parsed_slides = project.slides
        self.theme_var.set(project.design.theme)
        self.font_size_var.set(str(project.design.font_size))
        self.font_family_var.set(project.design.font_family)
        self.footer_var.set(project.design.footer_text)
        self.logo_var.set(project.design.logo_text)
        self.align_var.set(project.design.alignment)
        self.speed_var.set(str(project.design.reel_animation_speed))
        self.duration_var.set(project.design.duration_mode)
        self.manual_duration_var.set(str(project.design.manual_scene_duration))
        self.highlight_var.set(project.design.highlight_keywords)
        self.number_var.set(project.design.show_slide_numbers)
        self.bg_var.set(project.design.reel_background_type)
        self.bg_image_var.set(project.design.reel_background_image)
        self.cta_var.set(project.design.cta_override)
        if project.export_paths.get("output_dir"):
            self.output_dir_var.set(project.export_paths["output_dir"])
        self.update_preview()
        self.set_status("Project loaded.")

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
            self.error(f"Could not open folder: {exc}")

    def update_preview(self) -> None:
        if not hasattr(self, "preview_label"):
            return
        sample = self.parsed_slides[0] if self.parsed_slides else "Major update reshapes the story and what comes next"
        try:
            image = self.carousel_renderer._render_slide(1, sample, self.settings())
            image.thumbnail((360, 450), Image.Resampling.LANCZOS)
            self.preview_ref = ImageTk.PhotoImage(image)
            self.preview_label.configure(image=self.preview_ref)
        except Exception as exc:
            self.preview_label.configure(text=f"Preview unavailable: {exc}", fg=self.colors["danger"])

    def replace_text(self, box: tk.Text, value: str) -> None:
        box.delete("1.0", "end")
        if value:
            box.insert("1.0", value)

    def post_date(self) -> str:
        if self.date_mode_var.get() == "Current Date":
            today = today_display()
            self.post_date_var.set(today)
            return today
        return self.post_date_var.get().strip()

    def set_status(self, message: str) -> None:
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
