from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .models import DesignSettings
from .theme_manager import ThemeManager
from .utils import estimate_scene_duration, highlight_terms


CAROUSEL_SIZE = (1080, 1350)
REEL_SIZE = (1080, 1920)


def get_font(family: str, size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        f"/System/Library/Fonts/Supplemental/{family}.ttf",
        f"/Library/Fonts/{family}.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Helvetica Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Helvetica.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        test = f"{current} {word}".strip()
        width = draw.textbbox((0, 0), test, font=font)[2]
        if width <= max_width or not current:
            current = test
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def fit_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    family: str,
    max_width: int,
    max_height: int,
    start_size: int,
    min_size: int,
    bold: bool = False,
) -> tuple[ImageFont.ImageFont, list[str], int]:
    for size in range(start_size, min_size - 1, -2):
        font = get_font(family, size, bold=bold)
        lines = wrap_text(draw, text, font, max_width)
        line_height = int(size * 1.22)
        if len(lines) * line_height <= max_height:
            return font, lines, line_height
    font = get_font(family, min_size, bold=bold)
    return font, wrap_text(draw, text, font, max_width), int(min_size * 1.22)


def draw_gradient(size: tuple[int, int], top: str, bottom: str) -> Image.Image:
    width, height = size
    image = Image.new("RGB", size, top)
    top_rgb = Image.new("RGB", (1, 1), top).getpixel((0, 0))
    bottom_rgb = Image.new("RGB", (1, 1), bottom).getpixel((0, 0))
    draw = ImageDraw.Draw(image)
    for y in range(height):
        ratio = y / max(1, height - 1)
        color = tuple(int(top_rgb[i] * (1 - ratio) + bottom_rgb[i] * ratio) for i in range(3))
        draw.line([(0, y), (width, y)], fill=color)
    return image


def cover_crop(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    image = image.convert("RGB")
    target_w, target_h = size
    source_w, source_h = image.size
    scale = max(target_w / source_w, target_h / source_h)
    resized = image.resize((int(source_w * scale), int(source_h * scale)), Image.Resampling.LANCZOS)
    left = (resized.width - target_w) // 2
    top = (resized.height - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def load_cover_image(path: str, size: tuple[int, int]) -> Image.Image | None:
    if not path:
        return None
    try:
        source = Image.open(Path(path).expanduser())
    except OSError:
        return None
    return cover_crop(source, size)


def slide_image_path(settings: DesignSettings, index: int) -> str:
    if 0 <= index - 1 < len(settings.slide_image_paths):
        path = settings.slide_image_paths[index - 1].strip()
        if path:
            return path
    if index == 1:
        return settings.cover_image_path.strip()
    return ""


class CarouselRenderer:
    def render(self, slides: list[str], settings: DesignSettings, output_dir: str | Path) -> list[Path]:
        if len(slides) != 10:
            raise ValueError("Carousel rendering requires exactly 10 slides.")

        target = Path(output_dir)
        target.mkdir(parents=True, exist_ok=True)
        paths: list[Path] = []
        for index, text in enumerate(slides, 1):
            image = self._render_slide(index, text, settings)
            path = target / f"slide_{index:02d}.png"
            image.save(path)
            paths.append(path)
        return paths

    def _render_slide(self, index: int, text: str, settings: DesignSettings) -> Image.Image:
        theme = ThemeManager.get(settings.theme)
        image = draw_gradient(CAROUSEL_SIZE, theme["bg"], theme["panel"])
        draw = ImageDraw.Draw(image)
        width, height = CAROUSEL_SIZE
        margin = 88

        accent = theme["accent"]
        text_color = theme["text"]
        muted = theme["muted"]

        selected_image = slide_image_path(settings, index)
        if selected_image:
            image_height = 760 if index == 1 else 620
            panel_top = image_height - 40
            text_height = 390 if index == 1 else 510
            cover = load_cover_image(selected_image, (width, image_height))
            if cover:
                image.paste(cover, (0, 0))
                shade = Image.new("RGBA", (width, image_height), (0, 0, 0, 52))
                fade = Image.new("RGBA", (width, 260), (0, 0, 0, 165))
                image = image.convert("RGBA")
                image.alpha_composite(shade, (0, 0))
                image.alpha_composite(fade, (0, max(0, image_height - 260)))
                image = image.convert("RGB")
                draw = ImageDraw.Draw(image)
                draw.rectangle((0, panel_top, width, height), fill=theme["bg"])
                draw.line((margin, panel_top, width - margin, panel_top), fill=accent, width=4)
                self._draw_carousel_header(draw, index, settings, theme, y=84)
                self._draw_carousel_date(draw, settings, theme, width - margin, 154)
                body = settings.cta_override if index == 10 and settings.cta_override else text
                font, lines, line_height = fit_font(
                    draw,
                    body,
                    settings.font_family,
                    width - margin * 2,
                    text_height,
                    settings.font_size + (12 if index in (1, 10) else 0),
                    38,
                    bold=index in (1, 10),
                )
                y = panel_top + 76
                for line in lines:
                    draw.text((margin, y), line, font=font, fill=text_color)
                    y += line_height
                self._draw_carousel_footer(draw, settings, theme, margin, width, height)
                return image

        self._draw_carousel_header(draw, index, settings, theme)
        self._draw_carousel_date(draw, settings, theme, width - margin, 154)
        label_font = get_font(settings.font_family, 34, bold=True)
        draw.text((margin, 248), "NEWS UPDATE", font=label_font, fill=accent)

        start_size = settings.font_size + (18 if index in (1, 10) else 0)
        max_text_height = 680 if index in (1, 10) else 760
        font, lines, line_height = fit_font(
            draw,
            settings.cta_override if index == 10 and settings.cta_override else text,
            settings.font_family,
            width - margin * 2,
            max_text_height,
            start_size,
            34,
            bold=index in (1, 10),
        )

        block_height = len(lines) * line_height
        y = 378 if index != 10 else 430
        if settings.alignment == "Center":
            y = max(340, (height - block_height) // 2)
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font)
            line_width = bbox[2] - bbox[0]
            if settings.alignment == "Center":
                x = (width - line_width) // 2
            elif settings.alignment == "Right":
                x = width - margin - line_width
            else:
                x = margin
            draw.text((x, y), line, font=font, fill=text_color)
            y += line_height

        self._draw_carousel_footer(draw, settings, theme, margin, width, height)
        return image

    def _draw_carousel_header(self, draw: ImageDraw.ImageDraw, index: int, settings: DesignSettings, theme: dict[str, str], y: int = 72) -> None:
        width, _height = CAROUSEL_SIZE
        margin = 88
        accent = theme["accent"]
        muted = theme["muted"]
        draw.rounded_rectangle((margin, y, margin + 168, y + 14), radius=7, fill=accent)
        logo_font = get_font(settings.font_family, 30, bold=True)
        if settings.logo_text:
            draw.text((margin, y + 34), settings.logo_text.upper(), font=logo_font, fill=accent)

        if settings.show_slide_numbers:
            num_font = get_font(settings.font_family, 30, bold=True)
            draw.text((width - margin - 82, y + 34), f"{index:02d}/10", font=num_font, fill=muted)

    def _draw_carousel_date(self, draw: ImageDraw.ImageDraw, settings: DesignSettings, theme: dict[str, str], right: int, y: int) -> None:
        if not settings.post_date:
            return
        date_font = get_font(settings.font_family, 26, bold=True)
        text = settings.post_date
        bbox = draw.textbbox((0, 0), text, font=date_font)
        draw.text((right - (bbox[2] - bbox[0]), y), text, font=date_font, fill=theme["muted"])

    def _draw_carousel_footer(self, draw: ImageDraw.ImageDraw, settings: DesignSettings, theme: dict[str, str], margin: int, width: int, height: int) -> None:
        accent = theme["accent"]
        muted = theme["muted"]
        draw.line((margin, height - 165, width - margin, height - 165), fill=accent, width=3)
        footer_font = get_font(settings.font_family, 30)
        footer = settings.footer_text.strip()
        if footer:
            draw.text((margin, height - 116), footer, font=footer_font, fill=muted)


class ReelRenderer:
    def render(self, slides: list[str], settings: DesignSettings, output_path: str | Path) -> Path:
        if len(slides) != 10:
            raise ValueError("Reel rendering requires exactly 10 scenes.")

        try:
            from moviepy.editor import ImageClip, concatenate_videoclips, vfx
            moviepy_v2 = False
        except ImportError as exc:
            try:
                from moviepy import ImageClip, concatenate_videoclips, vfx
                moviepy_v2 = True
            except ImportError:
                raise RuntimeError("MoviePy is not installed. Run: pip install -r requirements.txt") from exc

        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        temp_output = output.with_name(output.stem + "_tmp.mp4")
        temp_output.unlink(missing_ok=True)

        if moviepy_v2:
            return self._render_with_imageio(slides, settings, output, temp_output)

        clips = []
        with tempfile.TemporaryDirectory(prefix="news_studio_frames_") as temp_root:
            temp_dir = Path(temp_root)
            for index, text in enumerate(slides, 1):
                scene_image = self._render_scene(index, text, settings)
                image_path = temp_dir / f"scene_{index:02d}.png"
                scene_image.save(image_path)
                duration = settings.manual_scene_duration if settings.duration_mode == "Manual" else estimate_scene_duration(text)
                duration = max(2.5, float(duration))
                motion = max(24, int(62 * settings.reel_animation_speed))
                clip = ImageClip(str(image_path))
                clip = clip.set_duration(duration)
                clip = clip.crop(
                    x1=0,
                    y1=lambda t, m=motion, d=duration: int((t / max(d, 0.1)) * m),
                    width=REEL_SIZE[0],
                    height=REEL_SIZE[1],
                )
                clip = clip.fx(vfx.fadein, 0.28).fx(vfx.fadeout, 0.28)
                clips.append(clip)

            final = concatenate_videoclips(clips, method="compose")
            final.write_videofile(str(temp_output), fps=24, codec="libx264", audio=False, logger=None)
            final.close()
            for clip in clips:
                clip.close()
        self._promote_video(temp_output, output)
        self._add_background_music(output, settings)
        return output

    def _render_with_imageio(
        self,
        slides: list[str],
        settings: DesignSettings,
        output: Path,
        temp_output: Path,
    ) -> Path:
        try:
            import imageio.v2 as imageio
        except ImportError as exc:
            raise RuntimeError("ImageIO is not installed. Run: pip install -r requirements.txt") from exc

        fps = 24
        fade_frames = max(1, int(0.28 * fps))
        motion = max(24, int(62 * settings.reel_animation_speed))
        black = np.zeros((REEL_SIZE[1], REEL_SIZE[0], 3), dtype=np.uint8)
        writer = imageio.get_writer(
            str(temp_output),
            fps=fps,
            codec="libx264",
            quality=8,
            macro_block_size=None,
            ffmpeg_params=["-pix_fmt", "yuv420p"],
        )
        try:
            for index, text in enumerate(slides, 1):
                duration = settings.manual_scene_duration if settings.duration_mode == "Manual" else estimate_scene_duration(text)
                duration = max(2.5, float(duration))
                frame_count = max(1, int(duration * fps))
                scene = np.asarray(self._render_scene(index, text, settings).convert("RGB"))
                for frame_index in range(frame_count):
                    progress = frame_index / max(1, frame_count - 1)
                    y_offset = int(progress * motion)
                    frame = scene[y_offset:y_offset + REEL_SIZE[1], 0:REEL_SIZE[0], :]
                    if frame_index < fade_frames:
                        alpha = frame_index / fade_frames
                        frame = (black * (1 - alpha) + frame * alpha).astype(np.uint8)
                    elif frame_count - frame_index <= fade_frames:
                        alpha = max(0.0, (frame_count - frame_index) / fade_frames)
                        frame = (black * (1 - alpha) + frame * alpha).astype(np.uint8)
                    writer.append_data(frame)
        finally:
            writer.close()

        self._promote_video(temp_output, output)
        self._add_background_music(output, settings)
        return output

    def _add_background_music(self, output: Path, settings: DesignSettings) -> None:
        music_path = Path(settings.background_music_path).expanduser() if settings.background_music_path else None
        if not music_path:
            return
        if not music_path.exists():
            raise RuntimeError(f"Background music file not found: {music_path}")

        mixed_output = output.with_name(output.stem + "_music_tmp.mp4")
        mixed_output.unlink(missing_ok=True)
        try:
            try:
                from moviepy.editor import AudioFileClip, VideoFileClip, afx
                moviepy_v2 = False
            except ImportError:
                from moviepy import AudioFileClip, VideoFileClip, afx
                moviepy_v2 = True

            video = VideoFileClip(str(output))
            audio = AudioFileClip(str(music_path))
            volume = max(0.0, min(float(settings.background_music_volume), 1.0))
            if moviepy_v2:
                audio = audio.with_effects([afx.AudioLoop(duration=video.duration)]).with_duration(video.duration)
                audio = audio.with_volume_scaled(volume)
                final = video.with_audio(audio)
            else:
                audio = audio.fx(afx.audio_loop, duration=video.duration).set_duration(video.duration)
                audio = audio.volumex(volume)
                final = video.set_audio(audio)
            final.write_videofile(
                str(mixed_output),
                fps=24,
                codec="libx264",
                audio_codec="aac",
                logger=None,
            )
            final.close()
            audio.close()
            video.close()
        except Exception:
            mixed_output.unlink(missing_ok=True)
            raise

        self._promote_video(mixed_output, output)

    @staticmethod
    def _promote_video(temp_output: Path, output: Path) -> None:
        if not temp_output.exists() or temp_output.stat().st_size < 50_000:
            size = temp_output.stat().st_size if temp_output.exists() else 0
            temp_output.unlink(missing_ok=True)
            raise RuntimeError(f"Video export failed; encoder produced an invalid MP4 ({size} bytes).")
        output.unlink(missing_ok=True)
        shutil.move(str(temp_output), str(output))

    def _render_scene(self, index: int, text: str, settings: DesignSettings) -> Image.Image:
        theme = ThemeManager.get(settings.theme)
        canvas_size = (1080, 2020)
        selected_image = slide_image_path(settings, index)
        if selected_image:
            cover = load_cover_image(selected_image, canvas_size)
            if cover:
                image = cover
                overlay = Image.new("RGBA", canvas_size, (*Image.new("RGB", (1, 1), theme["bg"]).getpixel((0, 0)), 122))
                image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
            else:
                image = draw_gradient(canvas_size, theme["bg"], theme["panel"])
        elif settings.reel_background_type == "Optional uploaded image" and settings.reel_background_image:
            try:
                image = Image.open(settings.reel_background_image).convert("RGB").resize(canvas_size)
                overlay = Image.new("RGBA", canvas_size, (*Image.new("RGB", (1, 1), theme["bg"]).getpixel((0, 0)), 178))
                image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
            except OSError:
                image = draw_gradient(canvas_size, theme["bg"], theme["panel"])
        elif settings.reel_background_type == "Solid color":
            image = Image.new("RGB", canvas_size, theme["bg"])
        else:
            image = draw_gradient(canvas_size, theme["bg"], theme["panel"])

        draw = ImageDraw.Draw(image)
        margin = 86
        accent = theme["accent"]
        muted = theme["muted"]
        text_color = theme["text"]

        draw.rounded_rectangle((margin, 100, margin + 184, 116), radius=8, fill=accent)
        logo_font = get_font(settings.font_family, 32, bold=True)
        if settings.logo_text:
            draw.text((margin, 142), settings.logo_text.upper(), font=logo_font, fill=accent)
        if settings.show_slide_numbers:
            draw.text((830, 142), f"{index:02d}/10", font=logo_font, fill=muted)
        if settings.post_date:
            date_font = get_font(settings.font_family, 30, bold=True)
            draw.text((margin, 210), settings.post_date, font=date_font, fill=muted)

        body = settings.cta_override if index == 10 and settings.cta_override else text
        font, lines, line_height = fit_font(
            draw,
            body,
            settings.font_family,
            1080 - margin * 2,
            1040,
            settings.font_size + 10,
            38,
            bold=index in (1, 10),
        )

        y = 380
        for line in lines:
            draw.text((margin, y), line, font=font, fill=text_color)
            y += line_height

        if settings.highlight_keywords:
            keywords = [item for item in highlight_terms(body) if len(item) > 2]
            if keywords:
                chip_font = get_font(settings.font_family, 30, bold=True)
                x, y_chip = margin, min(y + 86, 1505)
                for keyword in keywords:
                    bbox = draw.textbbox((0, 0), keyword, font=chip_font)
                    chip_w = bbox[2] - bbox[0] + 32
                    if x + chip_w > 1080 - margin:
                        x = margin
                        y_chip += 58
                    draw.rounded_rectangle((x, y_chip, x + chip_w, y_chip + 44), radius=20, outline=accent, width=2)
                    draw.text((x + 16, y_chip + 6), keyword, font=chip_font, fill=accent)
                    x += chip_w + 14

        if settings.footer_text:
            footer_font = get_font(settings.font_family, 30)
            draw.line((margin, 1760, 1080 - margin, 1760), fill=accent, width=3)
            draw.text((margin, 1800), settings.footer_text, font=footer_font, fill=muted)

        return image
