import os
import sys
import threading
import winreg

import core
import settings
import updater
import webview
import window_state
from version import VERSION

WIDTH = 440
HEIGHT = 620
LIGHT_BACKGROUND = "#ffffff"
DARK_BACKGROUND = "#111418"
THEME_KEY = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"


def resource_path(relative_path):
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base_path, relative_path)


def background_color():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, THEME_KEY) as key:
            uses_light_theme = winreg.QueryValueEx(key, "AppsUseLightTheme")[0]
    except OSError:
        return LIGHT_BACKGROUND
    return LIGHT_BACKGROUND if uses_light_theme else DARK_BACKGROUND


def preload_downloader():
    import yt_dlp


class Api:
    def __init__(self):
        self._lock = threading.Lock()
        self._tasks = []
        self._available_update = None
        self._update_progress = 0
        self.restart_requested = False

    def get_state(self):
        with self._lock:
            return {"output_path": settings.load_output_path(), "tasks": [dict(task) for task in self._tasks]}

    def start_download(self, url, format):
        task = {"title": url, "format": format, "status": "downloading", "percent": None, "error": None}
        with self._lock:
            self._tasks.insert(0, task)
        threading.Thread(target=self._run, args=(task, url, format, settings.load_output_path())).start()

    def clear_finished(self):
        with self._lock:
            self._tasks = [task for task in self._tasks if task["status"] in ("downloading", "processing")]

    def choose_folder(self):
        selected = webview.windows[0].create_file_dialog(webview.FileDialog.FOLDER, directory=settings.load_output_path())
        if selected:
            settings.save(output_path=selected[0])

    def open_folder(self):
        os.startfile(settings.load_output_path())

    def check_update(self):
        self._available_update = updater.find_update()
        if not self._available_update:
            return None
        return {"current": VERSION, "latest": self._available_update["version"]}

    def get_update_progress(self):
        return self._update_progress

    def install_update(self):
        self._update_progress = 0
        try:
            updater.install(self._available_update, self._set_update_progress)
        except Exception as exception:
            return str(exception)
        self.restart_requested = True
        webview.windows[0].destroy()
        return None

    def _set_update_progress(self, percent):
        self._update_progress = percent

    def _update(self, task, **changes):
        with self._lock:
            task.update(changes)

    def _run(self, task, url, format, output_path):
        try:
            core.download(
                url,
                format,
                output_path,
                lambda percent: self._update(task, status="downloading", percent=percent),
                lambda: self._update(task, status="processing"),
                lambda title: self._update(task, title=title),
            )
            self._update(task, status="done")
        except Exception as exception:
            self._update(task, status="error", error=str(exception))


def main():
    threading.Thread(target=updater.finish_update, daemon=True).start()
    api = Api()
    window = webview.create_window(
        "Downloader",
        resource_path("src/ui/index.html"),
        js_api=api,
        width=WIDTH,
        height=HEIGHT,
        min_size=(380, 480),
        background_color=background_color(),
    )
    window.events.before_show += lambda: window_state.restore(window)
    window.events.closing += lambda: window_state.save(window)
    window.events.loaded += lambda: threading.Thread(target=preload_downloader, daemon=True).start()
    webview.start(icon=resource_path("assets/icon.ico"))
    if api.restart_requested:
        updater.restart()


if __name__ == "__main__":
    main()
