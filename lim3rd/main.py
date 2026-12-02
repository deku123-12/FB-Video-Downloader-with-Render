from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from pydantic import BaseModel
import yt_dlp
import urllib.request
import subprocess
import shutil
import tempfile
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class VideoRequest(BaseModel):
    url: str


def get_ffmpeg_path():
    if os.path.exists("/tmp/bin/ffmpeg") and os.access("/tmp/bin/ffmpeg", os.X_OK):
        return "/tmp/bin/ffmpeg"
    return shutil.which("ffmpeg")


def cleanup_temp(tmp_dir: str):
    shutil.rmtree(tmp_dir, ignore_errors=True)


def get_fmt_size(fmt: dict) -> int:
    val = fmt.get("filesize") or fmt.get("filesize_approx") or 0
    try:
        return int(val)
    except (TypeError, ValueError):
        return 0


@app.get("/")
def health_check():
    return {
        "status": "online",
        "service": "lim3rd FB Downloader API",
        "ffmpeg": bool(get_ffmpeg_path()),
    }


@app.post("/api/info")
def get_fb_info(req: VideoRequest):
    url = req.url.strip()
    if not url or ("facebook.com" not in url and "fb.watch" not in url):
        raise HTTPException(status_code=400, detail="Invalid Facebook URL.")

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": False,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

        raw_formats = info.get("formats", [])
        with_audio = []
        audio_only = []
        video_only = []
        seen_labels = set()

        best_audio_url = None
        best_audio_size = 0
        best_abr = -1
        for f in raw_formats:
            vcodec = f.get("vcodec", "none")
            acodec = f.get("acodec", "none")
            f_url = f.get("url")
            if f_url and vcodec == "none" and acodec != "none":
                abr = f.get("abr") or f.get("tbr") or 0
                if abr >= best_abr:
                    best_abr = abr
                    best_audio_url = f_url
                    best_audio_size = get_fmt_size(f)

        ffmpeg_bin = get_ffmpeg_path()

        for f in raw_formats:
            vcodec = f.get("vcodec", "none")
            acodec = f.get("acodec", "none")
            height = f.get("height")
            ext = (f.get("ext") or "").lower()
            f_url = f.get("url")
            f_size = get_fmt_size(f)

            if not f_url:
                continue

            if vcodec != "none" and ext in ("mp4", "m4v", "webm"):
                quality = f"{height}p" if height else "Video"
                if acodec != "none":
                    label = f"{quality} (With Sound)"
                    if label not in seen_labels:
                        seen_labels.add(label)
                        with_audio.append({
                            "format_id": f.get("format_id"),
                            "label": label,
                            "url": f_url,
                            "audio_url": "",
                            "ext": "mp4",
                            "merge": False,
                            "filesize": f_size,
                        })
                elif ffmpeg_bin and best_audio_url:
                    label = f"{quality} (With Sound)"
                    if label not in seen_labels:
                        seen_labels.add(label)
                        est_merged_size = (f_size + best_audio_size) if (f_size and best_audio_size) else f_size
                        with_audio.append({
                            "format_id": f.get("format_id"),
                            "label": label,
                            "url": f_url,
                            "audio_url": best_audio_url,
                            "ext": "mp4",
                            "merge": True,
                            "filesize": est_merged_size,
                        })
                else:
                    label = f"{quality} (Video Only)"
                    if label not in seen_labels:
                        seen_labels.add(label)
                        video_only.append({
                            "format_id": f.get("format_id"),
                            "label": label,
                            "url": f_url,
                            "audio_url": "",
                            "ext": "mp4",
                            "merge": False,
                            "filesize": f_size,
                        })

            elif vcodec == "none" and acodec != "none":
                abr = f.get("abr") or f.get("tbr")
                bitrate = f"{int(round(abr))}kbps" if abr else "Audio"
                audio_ext = "m4a" if ext in ("m4a", "mp4") else (ext or "m4a")
                label = f"Audio Only - {bitrate} ({audio_ext.upper()})"
                if label not in seen_labels:
                    seen_labels.add(label)
                    audio_only.append({
                        "format_id": f.get("format_id"),
                        "label": label,
                        "url": f_url,
                        "audio_url": "",
                        "ext": audio_ext,
                        "merge": False,
                        "filesize": f_size,
                    })

        formats = with_audio + audio_only + video_only

        if not formats and info.get("url"):
            formats.append({
                "format_id": "best",
                "label": "Best Available MP4",
                "url": info.get("url"),
                "audio_url": "",
                "ext": "mp4",
                "merge": False,
                "filesize": get_fmt_size(info),
            })

        return {
            "title": info.get("title") or "Facebook Video",
            "thumbnail": info.get("thumbnail") or "",
            "duration": info.get("duration") or 0,
            "uploader": info.get("uploader") or "Facebook Creator",
            "formats": formats,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")


@app.get("/api/proxy-download")
def proxy_download(media_url: str, filename: str = "Lim3rd_FB_Video.mp4"):
    try:
        req = urllib.request.Request(
            media_url,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        remote = urllib.request.urlopen(req)
        headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
        content_len = remote.headers.get("Content-Length")
        if content_len:
            headers["Content-Length"] = content_len

        return StreamingResponse(
            remote,
            media_type="application/octet-stream",
            headers=headers,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Download stream error: {str(e)}")


@app.get("/api/merge-download")
def merge_download(
    background_tasks: BackgroundTasks,
    video_url: str = Query(...),
    audio_url: str = Query(...),
    filename: str = Query("Lim3rd_FB_Merged.mp4"),
):
    ffmpeg_bin = get_ffmpeg_path()
    if not ffmpeg_bin:
        raise HTTPException(status_code=400, detail="ffmpeg binary not found on server.")

    tmp_dir = tempfile.mkdtemp(prefix="fb_merge_")
    video_in = os.path.join(tmp_dir, "video.mp4")
    audio_in = os.path.join(tmp_dir, "audio.m4a")
    merged_out = os.path.join(tmp_dir, "merged.mp4")

    try:
        req_headers = {"User-Agent": "Mozilla/5.0"}

        with urllib.request.urlopen(urllib.request.Request(video_url, headers=req_headers)) as resp, open(video_in, "wb") as out:
            shutil.copyfileobj(resp, out)

        with urllib.request.urlopen(urllib.request.Request(audio_url, headers=req_headers)) as resp, open(audio_in, "wb") as out:
            shutil.copyfileobj(resp, out)

        cmd = [
            ffmpeg_bin,
            "-y",
            "-i",
            video_in,
            "-i",
            audio_in,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            merged_out,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        file_size = os.path.getsize(merged_out)
        background_tasks.add_task(cleanup_temp, tmp_dir)

        return FileResponse(
            merged_out,
            media_type="video/mp4",
            filename=filename,
            headers={"Content-Length": str(file_size)},
        )
    except Exception as e:
        cleanup_temp(tmp_dir)
        raise HTTPException(status_code=500, detail=f"Merge failed: {str(e)}")
