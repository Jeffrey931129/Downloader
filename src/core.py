import os
import shutil
import sys
import tempfile
import time

MAX_ATTEMPTS = 4
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"


def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_ydl_opts(dir_name, format, on_progress, on_processing, on_title):
    def postprocessor_hook(d):
        if d["status"] == "started":
            on_processing()

    def progress_hook(d):
        if d["status"] != "downloading":
            return
        title = d["info_dict"].get("title")
        if on_title and title:
            on_title(title)
        total_bytes = d.get("total_bytes")
        total_fragment = d.get("fragment_count")
        if total_bytes:
            on_progress(d["downloaded_bytes"] / total_bytes * 100)
        elif total_fragment:
            on_progress(d["fragment_index"] / total_fragment * 100)

    opts = {
        "outtmpl": "%(title)s.%(ext)s",
        "paths": {"home": dir_name},
        "noplaylist": True,
        "http_headers": {"User-Agent": USER_AGENT},
        "progress_hooks": [progress_hook],
        "postprocessor_hooks": [postprocessor_hook],
        "color": {"stdout": "never", "stderr": "never"},
    }
    bundled_ffmpeg = os.path.join(app_dir(), "ffmpeg", "bin")
    if os.path.isdir(bundled_ffmpeg):
        opts["ffmpeg_location"] = bundled_ffmpeg
    if format == "mp3":
        opts["format"] = "ba[protocol^=m3u8]/ba/b"
        opts["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}]
    else:
        opts["format"] = "bv*[protocol^=m3u8]+ba[protocol^=m3u8]/bv*+ba/b"
        opts["writethumbnail"] = True
        opts["merge_output_format"] = "mp4"
        opts["postprocessors"] = [{"key": "FFmpegVideoConvertor", "preferedformat": "mp4"}, {"key": "EmbedThumbnail"}]
    return opts


def fetch(url, opts):
    import yt_dlp

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            return
        except yt_dlp.utils.DownloadError as error:
            if attempt == MAX_ATTEMPTS or "HTTP Error 403" not in str(error):
                raise


def download(url, format, output_path, on_progress, on_processing, on_title=None):
    dir_name = tempfile.mkdtemp(prefix="downloader_")
    try:
        fetch(url, get_ydl_opts(dir_name, format, on_progress, on_processing, on_title))
        on_processing()
        for filename in os.listdir(dir_name):
            source = os.path.join(dir_name, filename)
            os.utime(source, (time.time(), time.time()))
            shutil.move(source, os.path.join(output_path, filename))
    finally:
        shutil.rmtree(dir_name, ignore_errors=True)
