import tkinter as tk


def _use_native_fallback() -> bool:
    probe = tk.Tk()
    probe.withdraw()
    patch = probe.tk.call("info", "patchlevel")
    probe.destroy()
    parts = tuple(int(part) for part in patch.split(".")[:2])
    return parts < (8, 6)


def main() -> None:
    if _use_native_fallback():
        from news_content_studio.simple_ui import SimpleAppUI

        app = SimpleAppUI()
    else:
        from news_content_studio.ui import AppUI

        app = AppUI()
    app.mainloop()


if __name__ == "__main__":
    main()
