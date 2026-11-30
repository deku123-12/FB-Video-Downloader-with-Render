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

        formats = []
        seen_heights = set()

        for f in info.get("formats", []):
            vcodec = f.get("vcodec", "none")
            acodec = f.get("acodec", "none")
            height = f.get("height")
            ext = f.get("ext")
            f_url = f.get("url")

            # Kunin lang yung formats na may video at audio na (para direct MP4 download)
            if vcodec != "none" and acodec != "none" and ext == "mp4" and f_url:
                label = f"{height}p HD" if height and height >= 720 else (f"{height}p SD" if height else "Standard MP4")
                if label not in seen_heights:
                    seen_heights.add(label)
                    formats.append({
                        "format_id": f.get("format_id"),
                        "label": label,
                        "url": f_url,
                        "ext": "mp4"
                    })

        # Fallback kung hiwalay ang best video+audio stream
        if not formats and info.get("url"):
            formats.append({
                "format_id": "best",
                "label": "Best MP4",
                "url": info.get("url"),
                "ext": "mp4"
            })

        return {
            "title": info.get("title") or "Facebook Video",
            "thumbnail": info.get("thumbnail") or "",
            "duration": info.get("duration") or 0,
            "uploader": info.get("uploader") or "Facebook Creator",
            "formats": formats
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")

@app.get("/api/proxy-download")
def proxy_download(media_url: str, filename: str = "Lim3rd_FB_Video.mp4"):
    try:
        req = urllib.request.Request(
            media_url,
            headers={"User-Agent": "Mozilla/5.0"}
        )
        remote = urllib.request.urlopen(req)
        return StreamingResponse(
            remote,
            media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Download stream error: {str(e)}")
