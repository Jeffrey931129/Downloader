import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
import winreg

from version import APP_ID, VERSION

RELEASES_URL = "https://api.github.com/repos/Jeffrey931129/Downloader/releases?per_page=100"
UNINSTALL_KEY = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{{{APP_ID}}}_is1"
TIMEOUT = 10
CHUNK_SIZE = 256 * 1024
CLEAN_UP_ATTEMPTS = 30


def sibling_path(label):
    root, extension = os.path.splitext(sys.executable)
    return f"{root}.{label}{extension}"


def parse_version(text):
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", text)
    return tuple(int(part) for part in match.groups()) if match else None


def open_url(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Downloader"})
    return urllib.request.urlopen(request, timeout=TIMEOUT)


def find_asset(release):
    version = parse_version(release["tag_name"])
    if not version or release["draft"] or release["prerelease"]:
        return None
    version_text = ".".join(str(part) for part in version)
    for asset in release["assets"]:
        digest = asset.get("digest") or ""
        if asset["name"] == f"downloader-v{version_text}.exe" and digest.startswith("sha256:"):
            return {
                "version": version_text,
                "url": asset["browser_download_url"],
                "size": asset["size"],
                "sha256": digest.removeprefix("sha256:"),
            }
    return None


def find_update():
    if not getattr(sys, "frozen", False):
        return None
    try:
        with open_url(RELEASES_URL) as response:
            updates = [update for release in json.load(response) if (update := find_asset(release))]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    latest = max(updates, key=lambda update: parse_version(update["version"]), default=None)
    if latest and parse_version(latest["version"]) > parse_version(VERSION):
        return latest
    return None


def download(update, path, on_progress):
    checksum = hashlib.sha256()
    received = 0
    with open_url(update["url"]) as response, open(path, "wb") as file:
        while chunk := response.read(CHUNK_SIZE):
            file.write(chunk)
            checksum.update(chunk)
            received += len(chunk)
            on_progress(min(received / update["size"] * 100, 100))
    if checksum.hexdigest() != update["sha256"]:
        raise ValueError("The downloaded file is incomplete or damaged")


def install(update, on_progress):
    new_path = sibling_path("new")
    old_path = sibling_path("old")
    try:
        download(update, new_path, on_progress)
        os.replace(sys.executable, old_path)
        try:
            os.replace(new_path, sys.executable)
        except OSError:
            os.replace(old_path, sys.executable)
            raise
    except Exception:
        if os.path.exists(new_path):
            os.remove(new_path)
        raise


def restart():
    environment = {**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}
    subprocess.Popen([sys.executable], env=environment, cwd=os.path.dirname(sys.executable))


def remove_old_version():
    path = sibling_path("old")
    for _ in range(CLEAN_UP_ATTEMPTS):
        try:
            os.remove(path)
            return
        except FileNotFoundError:
            return
        except OSError:
            time.sleep(1)


def sync_installed_version():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY, 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
            location = winreg.QueryValueEx(key, "InstallLocation")[0]
            if os.path.samefile(location, os.path.dirname(sys.executable)):
                winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, VERSION)
    except OSError:
        pass


def finish_update():
    if getattr(sys, "frozen", False):
        sync_installed_version()
        remove_old_version()
