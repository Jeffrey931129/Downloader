import ctypes
import json
import os
import threading
import uuid

SETTINGS_FILE = os.path.join(os.environ["APPDATA"], "Downloader", "settings.json")
DOWNLOADS_FOLDER_ID = uuid.UUID("374DE290-123F-4565-9164-39C4925E467B").bytes_le
KF_FLAG_CREATE = 0x8000

save_lock = threading.Lock()


def load():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save(**changes):
    with save_lock:
        data = {**load(), **changes}
        os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
        temporary_file = f"{SETTINGS_FILE}.tmp"
        with open(temporary_file, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
        os.replace(temporary_file, SETTINGS_FILE)


def downloads_path():
    pointer = ctypes.c_wchar_p()
    result = ctypes.windll.shell32.SHGetKnownFolderPath(DOWNLOADS_FOLDER_ID, KF_FLAG_CREATE, None, ctypes.byref(pointer))
    path = pointer.value
    ctypes.windll.ole32.CoTaskMemFree(pointer)
    return path if result == 0 else os.path.join(os.path.expanduser("~"), "Downloads")


def load_output_path():
    return load().get("output_path") or downloads_path()
