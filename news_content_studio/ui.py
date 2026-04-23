from __future__ import annotations

from datetime import date
from pathlib import Path
import random
from tkinter import filedialog, messagebox, scrolledtext

import customtkinter as ctk
from PIL import Image

from .content_parser import ContentParser
from .models import DesignSettings, ProjectData
from .project_manager import ProjectManager
from .prompt_generator import PromptGenerator
from .rendering import CarouselRenderer, ReelRenderer
from .theme_manager import ThemeManager
from .utils import compose_caption_text, ensure_output_dirs, latest_document_images, open_folder, slugify


def today_display() -> str:
    return date.today().strftime("%d-%m-%Y")


class AppUI(ctk.CTk):
    CATEGORIES = ["World", "Tech", "Business", "Politics", "Sports", "Local", "General"]
    TONES = ["Premium Editorial", "Serious", "Viral", "Breaking News", "Minimal Professional"]

    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("News Content Studio")
        self.configure(fg_color="#0b0d12")
        self.geometry("1320x860")
        self.minsize(1100, 720)

        self.prompts: dict[str, str] = {}
        self.parsed_slides: list[str] = []
        self.last_output_dir = Path.cwd() / "exports"

        self.carousel_renderer = CarouselRenderer()
        self.reel_renderer = ReelRenderer()

        self._build_layout()
        self._show_section("Prompt Generator")
        self.after(150, self.update_preview)
        self._set_status("Ready.")

    def _build_layout(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        sidebar = ctk.CTkFrame(self, width=245, corner_radius=0, fg_color="#10131a")
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        ctk.CTkLabel(sidebar, text="News Content\nStudio", font=ctk.CTkFont(size=28, weight="bold"), justify="left").pack(
            padx=24, pady=(28, 20), anchor="w"
        )
        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        for name in ["Prompt Generator", "AI Content Input", "Design Settings", "Export / Output"]:
            button = ctk.CTkButton(sidebar, text=name, anchor="w", height=44, command=lambda n=name: self._show_section(n))
            button.pack(fill="x", padx=18, pady=6)
            self.nav_buttons[name] = button

        self.status_label = ctk.CTkLabel(sidebar, text="", wraplength=198, justify="left", text_color="#aeb4c2")
        self.status_label.pack(side="bottom", fill="x", padx=22, pady=24)

        self.content = ctk.CTkFrame(self, fg_color="#0b0d12", corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self.sections: dict[str, ctk.CTkFrame] = {}
        self.sections["Prompt Generator"] = self._build_prompt_section()
        self.sections["AI Content Input"] = self._build_content_section()
        self.sections["Design Settings"] = self._build_design_section()
        self.sections["Export / Output"] = self._build_export_section()

    def _show_section(self, name: str) -> None:
        for section in self.sections.values():
            section.grid_forget()
        self.sections[name].grid(row=0, column=0, sticky="nsew", padx=24, pady=24)
        for label, button in self.nav_buttons.items():
            button.configure(fg_color="#2d5d8a" if label == name else "#1b2230")

    def _section_frame(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self.content, fg_color="#121620", corner_radius=12)
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(1, weight=1)
        return frame

    def _title(self, parent: ctk.CTkFrame, text: str) -> None:
        ctk.CTkLabel(parent, text=text, font=ctk.CTkFont(size=26, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=22, pady=(18, 8)
        )

    def _build_prompt_section(self) -> ctk.CTkFrame:
        frame = self._section_frame()
        self._title(frame, "Prompt Generator")

        body = ctk.CTkFrame(frame, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=18, pady=12)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(1, weight=1)

        left = ctk.CTkFrame(body, width=360)
        left.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0, 14))
        left.grid_propagate(False)
        left.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(left, text="News Title", anchor="w").grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 4))
        self.title_entry = ctk.CTkEntry(left, height=38)
        self.title_entry.grid(row=1, column=0, sticky="ew", padx=16)

        ctk.CTkLabel(left, text="News Description", anchor="w").grid(row=2, column=0, sticky="ew", padx=16, pady=(14, 4))
        self.description_box = self._native_textbox(left, height=9)
        self.description_box.grid(row=3, column=0, sticky="ew", padx=16)

        ctk.CTkLabel(left, text="Category", anchor="w").grid(row=4, column=0, sticky="ew", padx=16, pady=(14, 4))
        self.category_menu = ctk.CTkOptionMenu(left, values=self.CATEGORIES)
        self.category_menu.set("General")
        self.category_menu.grid(row=5, column=0, sticky="ew", padx=16)

        ctk.CTkLabel(left, text="Tone", anchor="w").grid(row=6, column=0, sticky="ew", padx=16, pady=(14, 4))
        self.tone_menu = ctk.CTkOptionMenu(left, values=self.TONES)
        self.tone_menu.set("Premium Editorial")
        self.tone_menu.grid(row=7, column=0, sticky="ew", padx=16)

        ctk.CTkLabel(left, text="Post Date", anchor="w").grid(row=8, column=0, sticky="ew", padx=16, pady=(14, 4))
        self.date_mode_menu = ctk.CTkOptionMenu(left, values=["Current Date", "Custom Date"])
        self.date_mode_menu.set("Current Date")
        self.date_mode_menu.grid(row=9, column=0, sticky="ew", padx=16)
        self.post_date_entry = ctk.CTkEntry(left, height=38)
        self.post_date_entry.insert(0, today_display())
        self.post_date_entry.grid(row=10, column=0, sticky="ew", padx=16, pady=(8, 0))

        ctk.CTkButton(left, text="Generate Prompts", height=42, command=self.generate_prompts).grid(
            row=11, column=0, sticky="ew", padx=16, pady=(20, 8)
        )
        ctk.CTkButton(left, text="Copy All Prompts", command=self.copy_all_prompts).grid(row=12, column=0, sticky="ew", padx=16, pady=6)
        ctk.CTkButton(left, text="Clear", fg_color="#59313a", command=self.clear_prompts).grid(row=13, column=0, sticky="ew", padx=16, pady=6)

        self.prompt_tabview = ctk.CTkTabview(body)
        self.prompt_tabview.grid(row=0, column=1, rowspan=2, sticky="nsew")
        self.prompt_boxes: dict[str, scrolledtext.ScrolledText] = {}
        for name in ["Content Package"]:
            tab = self.prompt_tabview.add(name)
            tab.grid_columnconfigure(0, weight=1)
            tab.grid_rowconfigure(0, weight=1)
            box = self._native_textbox(tab, height=14)
            box.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
            ctk.CTkButton(tab, text=f"Copy {name} Prompt", command=lambda n=name: self.copy_prompt(n)).grid(
                row=1, column=0, sticky="e", padx=8, pady=(0, 8)
            )
            self.prompt_boxes[name] = box
        return frame

    def _build_content_section(self) -> ctk.CTkFrame:
        frame = self._section_frame()
        self._title(frame, "AI Content Input")

        body = ctk.CTkFrame(frame, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=18, pady=12)
        body.grid_columnconfigure((0, 1), weight=1)
        body.grid_rowconfigure((1, 2, 3, 4), weight=1)

        self.ai_bundle_input = self._labeled_textbox(body, "All AI Content", 0, 0)
        self.ai_bundle_input.master.grid(columnspan=2, sticky="nsew", padx=8, pady=8)
        self.carousel_input = self._labeled_textbox(body, "Carousel Content", 1, 0)
        self.reel_input = self._labeled_textbox(body, "Reel Script / Voiceover", 1, 1)
        self.caption_input = self._labeled_textbox(body, "Caption", 2, 0)
        self.cover_input = self._labeled_textbox(body, "Cover Text", 2, 1)
        self.instagram_tags_input = self._labeled_textbox(body, "Instagram Tags", 3, 0)
        self.youtube_title_input = self._labeled_textbox(body, "YouTube Title", 3, 1)
        self.youtube_description_input = self._labeled_textbox(body, "YouTube Description", 4, 0)
        self.youtube_tags_input = self._labeled_textbox(body, "YouTube Tags", 4, 1)

        buttons = ctk.CTkFrame(frame, fg_color="transparent")
        buttons.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 18))
        ctk.CTkButton(buttons, text="Insert AI Content At Once", command=self.insert_ai_bundle).pack(side="left", padx=(0, 10))
        ctk.CTkButton(buttons, text="Clean and Format Content", command=self.clean_content).pack(side="left", padx=(0, 10))
        ctk.CTkButton(buttons, text="Validate Content", command=self.validate_content).pack(side="left")
        return frame

    def _labeled_textbox(self, parent: ctk.CTkFrame, label: str, row: int, column: int) -> scrolledtext.ScrolledText:
        holder = ctk.CTkFrame(parent)
        holder.grid(row=row, column=column, sticky="nsew", padx=8, pady=8)
        holder.grid_columnconfigure(0, weight=1)
        holder.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(holder, text=label, font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 4))
        box = self._native_textbox(holder, height=8)
        box.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        return box

    def _native_textbox(self, parent, height: int = 8) -> scrolledtext.ScrolledText:
        return scrolledtext.ScrolledText(
            parent,
            height=height,
            wrap="word",
            bg="#0f131c",
            fg="#f3f0e8",
            insertbackground="#f3f0e8",
            selectbackground="#2d5d8a",
            relief="flat",
            borderwidth=0,
            padx=10,
            pady=10,
            font=("Arial", 13),
        )

    def _build_design_section(self) -> ctk.CTkFrame:
        frame = self._section_frame()
        self._title(frame, "Design Settings")
        body = ctk.CTkFrame(frame, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=18, pady=12)
        body.grid_columnconfigure(0, weight=0)
        body.grid_columnconfigure(1, weight=1)

        controls = ctk.CTkScrollableFrame(body, width=430)
        controls.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        controls.grid_columnconfigure(1, weight=1)

        self.theme_menu = self._option_row(controls, "Theme", list(ThemeManager.THEMES), "Premium Dark", 0, self.update_preview)
        self.font_size_slider = self._slider_row(controls, "Font Size", 34, 82, 58, 1)
        self.font_family_entry = self._entry_row(controls, "Font Family", "Arial", 2)
        self.footer_entry = self._entry_row(controls, "Footer / Handle", "@yourhandle", 3)
        self.logo_entry = self._entry_row(controls, "Logo Text", "NEWS STUDIO", 4)
        self.align_menu = self._option_row(controls, "Text Alignment", ["Left", "Center", "Right"], "Left", 5, self.update_preview)
        self.speed_slider = self._slider_row(controls, "Reel Animation Speed", 0.5, 2.0, 1.0, 6)
        self.duration_menu = self._option_row(controls, "Scene Duration", ["Auto", "Manual"], "Auto", 7)
        self.manual_duration_slider = self._slider_row(controls, "Manual Duration", 2.5, 8.0, 4.0, 8)
        self.highlight_var = ctk.BooleanVar(value=True)
        self.number_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(controls, text="Highlight keywords", variable=self.highlight_var, command=self.update_preview).grid(
            row=9, column=0, columnspan=2, sticky="w", padx=12, pady=10
        )
        ctk.CTkCheckBox(controls, text="Show slide numbers", variable=self.number_var, command=self.update_preview).grid(
            row=10, column=0, columnspan=2, sticky="w", padx=12, pady=10
        )
        self.bg_menu = self._option_row(
            controls, "Reel Background", ["Solid color", "Gradient", "Optional uploaded image"], "Gradient", 11
        )
        ctk.CTkButton(controls, text="Choose Background Image", command=self.choose_background_image).grid(
            row=12, column=0, columnspan=2, sticky="ew", padx=12, pady=8
        )
        self.bg_image_path = ctk.StringVar(value="")
        ctk.CTkLabel(controls, textvariable=self.bg_image_path, wraplength=360, text_color="#aeb4c2").grid(
            row=13, column=0, columnspan=2, sticky="w", padx=12, pady=(0, 8)
        )
        self.cta_entry = self._entry_row(controls, "Final Slide Override", "", 14)
        self.music_path = ctk.StringVar(value="")
        ctk.CTkButton(controls, text="Choose Music File", command=self.choose_music_file).grid(
            row=15, column=0, columnspan=2, sticky="ew", padx=12, pady=8
        )
        ctk.CTkLabel(controls, textvariable=self.music_path, wraplength=360, text_color="#aeb4c2").grid(
            row=16, column=0, columnspan=2, sticky="w", padx=12, pady=(0, 8)
        )
        self.cover_image_path = ctk.StringVar(value="")
        ctk.CTkButton(controls, text="Choose First Slide AI Image", command=self.choose_cover_image).grid(
            row=17, column=0, columnspan=2, sticky="ew", padx=12, pady=8
        )
        ctk.CTkLabel(controls, textvariable=self.cover_image_path, wraplength=360, text_color="#aeb4c2").grid(
            row=18, column=0, columnspan=2, sticky="w", padx=12, pady=(0, 8)
        )
        self.image_source_dir = ctk.StringVar(value=str(Path.home() / "Documents"))
        ctk.CTkButton(controls, text="Choose Image Source Folder", command=self.choose_image_source_folder).grid(
            row=19, column=0, columnspan=2, sticky="ew", padx=12, pady=8
        )
        ctk.CTkLabel(controls, textvariable=self.image_source_dir, wraplength=360, text_color="#aeb4c2").grid(
            row=20, column=0, columnspan=2, sticky="w", padx=12, pady=(0, 8)
        )
        self.slide_images_box = self._native_textbox(controls, height=5)
        self.slide_images_box.grid(row=21, column=0, columnspan=2, sticky="ew", padx=12, pady=(8, 4))
        ctk.CTkButton(controls, text="Auto Capture Latest 10 Images", command=self.capture_latest_images).grid(
            row=22, column=0, columnspan=2, sticky="ew", padx=12, pady=8
        )
        ctk.CTkButton(controls, text="Refresh Preview", command=self.update_preview).grid(
            row=23, column=0, columnspan=2, sticky="ew", padx=12, pady=16
        )

        preview = ctk.CTkFrame(body)
        preview.grid(row=0, column=1, sticky="nsew")
        preview.grid_columnconfigure(0, weight=1)
        preview.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(preview, text="Live Theme Preview", font=ctk.CTkFont(size=18, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=18, pady=(16, 8)
        )
        self.preview_label = ctk.CTkLabel(preview, text="")
        self.preview_label.grid(row=1, column=0, pady=18)
        self.preview_image_ref = None
        return frame

    def _entry_row(self, parent: ctk.CTkFrame, label: str, value: str, row: int) -> ctk.CTkEntry:
        ctk.CTkLabel(parent, text=label).grid(row=row, column=0, sticky="w", padx=12, pady=8)
        entry = ctk.CTkEntry(parent)
        entry.insert(0, value)
        entry.grid(row=row, column=1, sticky="ew", padx=12, pady=8)
        entry.bind("<KeyRelease>", lambda _event: self.update_preview())
        return entry

    def _option_row(
        self,
        parent: ctk.CTkFrame,
        label: str,
        values: list[str],
        value: str,
        row: int,
        command=None,
    ) -> ctk.CTkOptionMenu:
        ctk.CTkLabel(parent, text=label).grid(row=row, column=0, sticky="w", padx=12, pady=8)
        menu = ctk.CTkOptionMenu(parent, values=values, command=lambda _v: command() if command else None)
        menu.set(value)
        menu.grid(row=row, column=1, sticky="ew", padx=12, pady=8)
        return menu

    def _slider_row(self, parent: ctk.CTkFrame, label: str, start: float, end: float, value: float, row: int) -> ctk.CTkSlider:
        ctk.CTkLabel(parent, text=label).grid(row=row, column=0, sticky="w", padx=12, pady=8)
        slider = ctk.CTkSlider(parent, from_=start, to=end, command=lambda _v: self.update_preview())
        slider.set(value)
        slider.grid(row=row, column=1, sticky="ew", padx=12, pady=8)
        return slider

    def _build_export_section(self) -> ctk.CTkFrame:
        frame = self._section_frame()
        self._title(frame, "Export / Output")
        body = ctk.CTkFrame(frame)
        body.grid(row=1, column=0, sticky="nsew", padx=18, pady=12)
        body.grid_columnconfigure(0, weight=1)

        self.output_dir_var = ctk.StringVar(value=str(self.last_output_dir))
        ctk.CTkLabel(body, text="Output Folder", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="w", padx=18, pady=(18, 6))
        ctk.CTkEntry(body, textvariable=self.output_dir_var).grid(row=1, column=0, sticky="ew", padx=18)
        ctk.CTkButton(body, text="Choose Folder", command=self.choose_output_folder).grid(row=1, column=1, padx=18)

        button_grid = ctk.CTkFrame(body, fg_color="transparent")
        button_grid.grid(row=2, column=0, columnspan=2, sticky="ew", padx=18, pady=24)
        for i in range(3):
            button_grid.grid_columnconfigure(i, weight=1)
        actions = [
            ("Generate Carousel", self.generate_carousel),
            ("Generate Reel", self.generate_reel),
            ("Generate Both", self.generate_both),
            ("Export Caption TXT", self.export_caption),
            ("Export Platform Metadata", self.export_metadata),
            ("Save Project", self.save_project),
            ("Load Project", self.load_project),
            ("Open Output Folder", self.open_output),
        ]
        for index, (label, command) in enumerate(actions):
            ctk.CTkButton(button_grid, text=label, height=44, command=command).grid(
                row=index // 3, column=index % 3, sticky="ew", padx=8, pady=8
            )

        self.export_log = self._native_textbox(body, height=12)
        self.export_log.grid(row=3, column=0, columnspan=2, sticky="nsew", padx=18, pady=(0, 18))
        body.grid_rowconfigure(3, weight=1)
        return frame

    def generate_prompts(self) -> None:
        title = self.title_entry.get().strip()
        description = self.description_box.get("1.0", "end").strip()
        if not title:
            self._error("News title cannot be empty.")
            return
        if not description:
            self._error("News description cannot be empty for prompt generation.")
            return
        self.prompts = PromptGenerator.generate(title, description, self.category_menu.get(), self.tone_menu.get(), self.get_post_date())
        for name, prompt in self.prompts.items():
            self._replace_text(self.prompt_boxes[name], prompt)
        self._set_status("Prompts generated.")

    def copy_prompt(self, name: str) -> None:
        text = self.prompt_boxes[name].get("1.0", "end").strip()
        self.clipboard_clear()
        self.clipboard_append(text)
        self._set_status(f"{name} prompt copied.")

    def copy_all_prompts(self) -> None:
        combined = "\n\n".join(f"## {name} Prompt\n{box.get('1.0', 'end').strip()}" for name, box in self.prompt_boxes.items())
        self.clipboard_clear()
        self.clipboard_append(combined)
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
            theme=self.theme_menu.get(),
            font_size=int(self.font_size_slider.get()),
            font_family=self.font_family_entry.get().strip() or "Arial",
            footer_text=self.footer_entry.get().strip(),
            logo_text=self.logo_entry.get().strip(),
            alignment=self.align_menu.get(),
            reel_animation_speed=float(self.speed_slider.get()),
            duration_mode=self.duration_menu.get(),
            manual_scene_duration=float(self.manual_duration_slider.get()),
            highlight_keywords=bool(self.highlight_var.get()),
            show_slide_numbers=bool(self.number_var.get()),
            reel_background_type=self.bg_menu.get(),
            reel_background_image=self.bg_image_path.get(),
            background_music_path=self.music_path.get(),
            cta_override=self.cta_entry.get().strip(),
            post_date=self.get_post_date(),
            cover_image_path=self.cover_image_path.get(),
            slide_image_paths=self.get_slide_image_paths(),
            image_source_dir=self.image_source_dir.get(),
        )

    def get_project(self) -> ProjectData:
        return ProjectData(
            title=self.title_entry.get().strip(),
            description=self.description_box.get("1.0", "end").strip(),
            category=self.category_menu.get(),
            tone=self.tone_menu.get(),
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
        title = self.title_entry.get().strip() or "news_project"
        base = Path(self.output_dir_var.get()).expanduser() / slugify(title)
        self.last_output_dir = base
        return ensure_output_dirs(base)

    def _validated_slides(self) -> list[str] | None:
        if not self.validate_content():
            return None
        if len(self.parsed_slides) != 10:
            return None
        return self.parsed_slides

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
        caption = compose_caption_text(
            self.caption_input.get("1.0", "end").strip(),
            self.instagram_tags_input.get("1.0", "end").strip(),
            self.youtube_tags_input.get("1.0", "end").strip(),
        )
        path = dirs["base"] / "caption.txt"
        path.write_text(caption, encoding="utf-8")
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
        path = filedialog.asksaveasfilename(
            title="Save Project",
            initialdir=str(dirs["base"]),
            initialfile="project.json",
            defaultextension=".json",
            filetypes=[("JSON Project", "*.json")],
        )
        if not path:
            return
        ProjectManager.save(self.get_project(), path)
        self._log(f"Saved project: {path}")
        self._set_status("Project saved.")

    def load_project(self) -> None:
        path = filedialog.askopenfilename(title="Load Project", filetypes=[("JSON Project", "*.json")])
        if not path:
            return
        try:
            project = ProjectManager.load(path)
        except Exception as exc:
            self._error(f"Could not load project: {exc}")
            return
        self.apply_project(project)
        self._set_status("Project loaded.")

    def apply_project(self, project: ProjectData) -> None:
        self.title_entry.delete(0, "end")
        self.title_entry.insert(0, project.title)
        self._replace_text(self.description_box, project.description)
        self.category_menu.set(project.category)
        self.tone_menu.set(project.tone)
        self.date_mode_menu.set("Custom Date" if project.post_date else "Current Date")
        self._set_entry(self.post_date_entry, project.post_date or today_display())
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
        self.apply_settings(project.design)
        if project.export_paths.get("output_dir"):
            self.output_dir_var.set(project.export_paths["output_dir"])

    def apply_settings(self, settings: DesignSettings) -> None:
        self.theme_menu.set(settings.theme)
        self.font_size_slider.set(settings.font_size)
        self._set_entry(self.font_family_entry, settings.font_family)
        self._set_entry(self.footer_entry, settings.footer_text)
        self._set_entry(self.logo_entry, settings.logo_text)
        self.align_menu.set(settings.alignment)
        self.speed_slider.set(settings.reel_animation_speed)
        self.duration_menu.set(settings.duration_mode)
        self.manual_duration_slider.set(settings.manual_scene_duration)
        self.highlight_var.set(settings.highlight_keywords)
        self.number_var.set(settings.show_slide_numbers)
        self.bg_menu.set(settings.reel_background_type)
        self.bg_image_path.set(settings.reel_background_image)
        self.music_path.set(settings.background_music_path)
        self._set_entry(self.cta_entry, settings.cta_override)
        self.cover_image_path.set(settings.cover_image_path)
        self.image_source_dir.set(settings.image_source_dir or str(Path.home() / "Documents"))
        self._replace_text(self.slide_images_box, "\n".join(settings.slide_image_paths))
        self.update_preview()

    def choose_output_folder(self) -> None:
        path = filedialog.askdirectory(title="Choose Output Folder")
        if path:
            self.output_dir_var.set(path)
            self._set_status("Output folder selected.")

    def choose_background_image(self) -> None:
        path = filedialog.askopenfilename(
            title="Choose Reel Background Image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp"), ("All files", "*.*")],
        )
        if path:
            self.bg_image_path.set(path)
            self.bg_menu.set("Optional uploaded image")
            self._set_status("Background image selected.")

    def choose_cover_image(self) -> None:
        path = filedialog.askopenfilename(
            title="Choose First Slide AI Image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp"), ("All files", "*.*")],
        )
        if path:
            self.cover_image_path.set(path)
            self.update_preview()
            self._set_status("First slide image selected.")

    def choose_image_source_folder(self) -> None:
        path = filedialog.askdirectory(title="Choose Image Source Folder")
        if path:
            self.image_source_dir.set(path)
            self.capture_latest_images()

    def choose_music_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Choose Music File",
            filetypes=[("Audio", "*.mp3 *.wav *.m4a *.aac *.ogg"), ("All files", "*.*")],
        )
        if path:
            self.music_path.set(path)
            self._set_status("Music file selected.")

    def capture_latest_images(self) -> None:
        paths = latest_document_images(10, self.image_source_dir.get(), fill=True)
        self._replace_text(self.slide_images_box, "\n".join(paths))
        if paths:
            self.cover_image_path.set(paths[0])
            self.update_preview()
            self._set_status(f"Captured {len(paths)} latest image(s) from Documents.")
        else:
            self._set_status("No images found in Documents.")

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
        settings = self.get_settings()
        sample = self.parsed_slides[0] if self.parsed_slides else "Major update reshapes the story and what comes next"
        image = self.carousel_renderer._render_slide(1, sample, settings)
        image.thumbnail((360, 450), Image.Resampling.LANCZOS)
        self.preview_image_ref = ctk.CTkImage(light_image=image, dark_image=image, size=image.size)
        self.preview_label.configure(image=self.preview_image_ref)

    def insert_ai_bundle(self) -> None:
        text = self.ai_bundle_input.get("1.0", "end").strip()
        if not text:
            try:
                text = self.clipboard_get().strip()
            except Exception:
                text = ""
            if not text:
                self._error("Paste the full AI response into All AI Content first.")
                return
        parts = ContentParser.parse_bundle(text)
        if parts["carousel"]:
            self._replace_text(self.carousel_input, parts["carousel"])
        if parts["reel"]:
            self._replace_text(self.reel_input, parts["reel"])
        if parts["caption"]:
            self._replace_text(self.caption_input, parts["caption"])
        if parts["cover"]:
            self._replace_text(self.cover_input, parts["cover"])
        if parts["instagram_tags"]:
            self._replace_text(self.instagram_tags_input, parts["instagram_tags"])
        if parts["youtube_title"]:
            self._replace_text(self.youtube_title_input, parts["youtube_title"])
        if parts["youtube_description"]:
            self._replace_text(self.youtube_description_input, parts["youtube_description"])
        if parts["youtube_tags"]:
            self._replace_text(self.youtube_tags_input, parts["youtube_tags"])
        self._replace_text(
            self.caption_input,
            compose_caption_text(
                self.caption_input.get("1.0", "end").strip(),
                self.instagram_tags_input.get("1.0", "end").strip(),
                self.youtube_tags_input.get("1.0", "end").strip(),
            ),
        )
        if parts["date"]:
            self.date_mode_menu.set("Custom Date")
            self._set_entry(self.post_date_entry, parts["date"].splitlines()[0].strip())
        if parts["carousel"]:
            self.clean_content()
        self._set_status("AI content inserted.")

    def _replace_text(self, box, value: str) -> None:
        box.delete("1.0", "end")
        if value:
            box.insert("1.0", value)

    def _set_entry(self, entry: ctk.CTkEntry, value: str) -> None:
        entry.delete(0, "end")
        entry.insert(0, value)

    def get_post_date(self) -> str:
        if self.date_mode_menu.get() == "Current Date":
            today = today_display()
            self._set_entry(self.post_date_entry, today)
            return today
        return self.post_date_entry.get().strip()

    def get_slide_image_paths(self) -> list[str]:
        paths = [line.strip() for line in self.slide_images_box.get("1.0", "end").splitlines() if line.strip()]
        if paths:
            if len(paths) < 10:
                paths.extend(random.choice(paths) for _ in range(10 - len(paths)))
            return paths[:10]
        captured = latest_document_images(10, self.image_source_dir.get(), fill=True)
        if captured:
            self._replace_text(self.slide_images_box, "\n".join(captured))
            if not self.cover_image_path.get().strip():
                self.cover_image_path.set(captured[0])
        return captured

    def _set_status(self, message: str) -> None:
        self.status_label.configure(text=message)
        self._log(message)

    def _error(self, message: str) -> None:
        self.status_label.configure(text=message)
        self._log("ERROR: " + message)
        messagebox.showerror("News Content Studio", message)

    def _log(self, message: str) -> None:
        if hasattr(self, "export_log"):
            self.export_log.insert("end", message + "\n")
            self.export_log.see("end")
