from __future__ import annotations


class ThemeManager:
    THEMES = {
        "Premium Dark": {
            "bg": "#0f1117",
            "panel": "#171a23",
            "text": "#f3f0e8",
            "muted": "#a9adba",
            "accent": "#d6b46d",
            "accent2": "#476a8f",
            "danger": "#e25454",
        },
        "Breaking News": {
            "bg": "#170d10",
            "panel": "#251115",
            "text": "#fff7ef",
            "muted": "#f0c8c8",
            "accent": "#e11d2e",
            "accent2": "#f7b538",
            "danger": "#ff4242",
        },
        "Minimal Clean": {
            "bg": "#f7f5f0",
            "panel": "#ffffff",
            "text": "#151515",
            "muted": "#555a64",
            "accent": "#1f6f78",
            "accent2": "#c58b3b",
            "danger": "#c62828",
        },
    }

    @classmethod
    def get(cls, name: str) -> dict[str, str]:
        return cls.THEMES.get(name, cls.THEMES["Premium Dark"])
