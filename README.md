# Lim3rd FB Downloader

A lightweight, mobile-friendly **Facebook Video & Reels Downloader** powered by a **FastAPI + `yt-dlp` + `ffmpeg`** backend hosted on **Render** and a clean glassmorphism frontend hosted on **GitHub Pages**.

## Features

- **Public Video & Reels Extraction:** Fetches available video and audio streams from public Facebook video, Watch, and Reels links.
- **Built-in Video + Audio Merging:** Automatically pairs separate video and audio streams on the server using a static `ffmpeg` binary (`/tmp/bin/ffmpeg`) via `/api/merge-download`.
- **Download Progress Size Indicators:** Passes `Content-Length` headers on stream and merged responses so browsers and download managers can display total file size when available.
- **Metadata & Quality Details:** Displays video title, uploader, duration (`MM:SS`), and estimated file sizes (`MB` / `KB`).
- **Mobile-First UX:** Includes `Paste`, `Clear`, and `Copy` input controls, live API status telemetry with keep-alive pings, merging progress feedback, and a `localStorage`-backed **Recent Fetches** list.

## Project Structure

```text
.
├── index.html            # Frontend UI layout
├── style.css             # Glassmorphism dark theme and responsive styles
├── app.js                # Frontend logic, history, telemetry, and download triggers
├── README.md             # Project documentation
└── lim3rd/
    ├── main.py           # FastAPI endpoints (/, /api/info, /api/proxy-download, /api/merge-download)
    └── requirements.txt  # Python dependencies (fastapi, uvicorn, yt-dlp)
```

## Render Deployment (`lim3rd` Backend)

1. Push the repository to GitHub with `lim3rd/main.py` and `lim3rd/requirements.txt` in place.
2. Create a **Web Service** on Render connected to your repository.
3. Configure the following commands:

   - **Build Command:**
     ```bash
     mkdir -p /tmp/bin && curl -L [https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz](https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz) | tar -xJ -C /tmp/bin --strip-components=1 --wildcards '*/ffmpeg' && chmod +x /tmp/bin/ffmpeg && pip install -r lim3rd/requirements.txt
     ```

   - **Start Command:**
     ```bash
     uvicorn lim3rd.main:app --host 0.0.0.0 --port $PORT
     ```

4. Wait for the build to finish and confirm the root endpoint (`GET /`) returns `"status": "online"` and `"ffmpeg": true`.

## GitHub Pages Setup (Frontend)

1. Set `API_BASE` at the top of `app.js` to your Render service URL.
2. Enable **GitHub Pages** in your repository settings (serving from the root branch/folder).
3. Open your GitHub Pages site, paste a public Facebook video or Reels URL, and test fetching and downloading.

## Notes

- Only public Facebook videos, Watch links, and Reels are supported; private or restricted posts may fail to extract.
- On Render's free tier, cold starts can take around 50 seconds after inactivity, and merging very large or long HD files may be slower due to free-tier memory/CPU limits.
