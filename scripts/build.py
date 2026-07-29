import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "src")

from version import APP_ID, VERSION

UNUSED_MODULES = [
    "PIL",
    "jinja2",
    "mako",
    "numpy",
    "psutil",
    "pygments",
    "setuptools",
    "tornado",
    "werkzeug",
    "yaml",
]
COMMON_ARGS = [
    "pyinstaller",
    "--onefile",
    "--paths=src",
    "--icon=assets/icon.ico",
    *[f"--exclude-module={module}" for module in UNUSED_MODULES],
]


def build(file_name, script, *extra_args):
    subprocess.run([*COMMON_ARGS, *extra_args, f"--name={file_name}", script], check=True)
    os.replace(f"dist/{file_name}.exe", f"{file_name}.exe")
    shutil.rmtree("build")
    shutil.rmtree("dist")
    os.remove(f"{file_name}.spec")


def find_ffmpeg_bin():
    local_bin = Path("ffmpeg", "bin").resolve()
    ffmpeg = shutil.which("ffmpeg", path=local_bin) or shutil.which("ffmpeg")
    if not ffmpeg:
        raise SystemExit("FFmpeg not found, installer not built")
    return Path(ffmpeg).parent


def find_compiler():
    candidates = [
        shutil.which("iscc"),
        Path(os.environ["LOCALAPPDATA"], "Programs", "Inno Setup 6", "ISCC.exe"),
        Path(os.environ["ProgramFiles(x86)"], "Inno Setup 6", "ISCC.exe"),
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    raise SystemExit("Inno Setup not found, installer not built")


def build_installer():
    subprocess.run(
        [
            find_compiler(),
            "/Qp",
            f"/DAppId={APP_ID}",
            f"/DAppVersion={VERSION}",
            f"/DFfmpegBin={find_ffmpeg_bin()}",
            "scripts/installer.iss",
        ],
        check=True,
    )


build(
    "downloader",
    "src/main.py",
    "--windowed",
    f"--add-data=assets/icon.ico{os.pathsep}assets",
    f"--add-data=src/ui{os.pathsep}src/ui",
)
os.makedirs("release", exist_ok=True)
shutil.copy("downloader.exe", f"release/downloader-v{VERSION}.exe")
if "--setup" in sys.argv:
    build_installer()
