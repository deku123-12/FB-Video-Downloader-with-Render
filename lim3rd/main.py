from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import yt_dlp
import urllib.request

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


@app.get("/")
def health_check():
    return {"status": "online", "service": "Lim3rd FB Downloader API"}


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

        with_audio = []
        video_only = []
        seen_labels = set()

        for f in info.get("formats", []):
            vcodec = f.get("vcodec", "none")
            acodec = f.get("acodec", "none")
            height = f.get("height")
            ext = (f.get("ext") or "").lower()
            f_url = f.get("url")

            if f_url and vcodec != "none" and ext in ("mp4", "m4v", "webm"):
                quality = f"{height}p" if height else "Video"
                has_sound = acodec != "none"
                status_tag = "With Sound" if has_sound else "Video Only"
                label = f"{quality} ({status_tag})"

                if label not in seen_labels:
                    seen_labels.add(label)
                    item = {
                        "format_id": f.get("format_id"),
                        "label": label,
                        "url": f_url,
                        "ext": ext if ext in ("mp4", "webm") else "mp4",
                    }
                    if has_sound:
                        with_audio.append(item)
                    else:
                        video_only.append(item)

        formats = with_audio + video_only

        if not formats and info.get("url"):
            formats.append({
                "format_id": "best",
                "label": "Best Available MP4",
                "url": info.get("url"),
                "ext": "mp4",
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
        return StreamingResponse(
            remote,
            media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Download stream error: {str(e)}")
