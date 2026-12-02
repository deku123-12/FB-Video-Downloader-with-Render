const API_BASE = "https://fb-video-downloader-with-render.onrender.com";

const serverTelemetry = document.getElementById("serverTelemetry");
const telemetryText = document.getElementById("telemetryText");
const fbUrlInput = document.getElementById("fbUrlInput");
const pasteBtn = document.getElementById("pasteBtn");
const fetchBtn = document.getElementById("fetchBtn");
const statusBox = document.getElementById("statusBox");

const resultCard = document.getElementById("resultCard");
const thumbImg = document.getElementById("thumbImg");
const videoTitle = document.getElementById("videoTitle");
const uploaderText = document.getElementById("uploaderText");
const downloadList = document.getElementById("downloadList");

function showStatus(msg) {
  statusBox.textContent = msg;
  statusBox.classList.remove("hidden");
}

function cleanFilePart(text, fallback, maxLen = 60) {
  const cleaned = (text || "")
    .replace(/[\\/:*?"<>|]+/g, "")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, maxLen);
  return cleaned || fallback;
}

async function pingServer() {
  try {
    const res = await fetch(`${API_BASE}/`);
    if (res.ok) {
      serverTelemetry.className = "telemetry online";
      telemetryText.textContent = "API Online";
    } else {
      throw new Error();
    }
  } catch {
    serverTelemetry.className = "telemetry offline";
    telemetryText.textContent = "API Waking / Offline";
  }
}

pasteBtn.addEventListener("click", async () => {
  try {
    const text = await navigator.clipboard.readText();
    if (text) fbUrlInput.value = text.trim();
  } catch {
    showStatus("Clipboard blocked—long press and paste the link manually.");
  }
});

fetchBtn.addEventListener("click", async () => {
  const url = fbUrlInput.value.trim();
  if (!url) {
    showStatus("Please paste a Facebook video or Reels link first.");
    return;
  }

  fetchBtn.disabled = true;
  resultCard.classList.add("hidden");
  showStatus("Extracting video and audio streams from Render server...");

  try {
    const res = await fetch(`${API_BASE}/api/info`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "Failed to extract video.");
    }

    thumbImg.src = data.thumbnail || "";
    videoTitle.textContent = data.title || "Facebook Video";
    uploaderText.textContent = data.uploader || "Facebook";
    downloadList.innerHTML = "";

    const cleanUploader = cleanFilePart(data.uploader, "Facebook Creator", 60);

    (data.formats || []).forEach((fmt) => {
      const cleanLabel = cleanFilePart(fmt.label, "Media", 60);
      const ext = (fmt.ext || "mp4").toLowerCase();
      const fullName = `${cleanUploader} - ${cleanLabel}.${ext}`;

      const a = document.createElement("a");
      a.className = "dl-item";

      const dlUrl =
        fmt.merge && fmt.audio_url
          ? `${API_BASE}/api/merge-download?video_url=${encodeURIComponent(
              fmt.url
            )}&audio_url=${encodeURIComponent(
              fmt.audio_url
            )}&filename=${encodeURIComponent(fullName)}`
          : `${API_BASE}/api/proxy-download?media_url=${encodeURIComponent(
              fmt.url
            )}&filename=${encodeURIComponent(fullName)}`;

      const displayLabel = fmt.label.toLowerCase().endsWith(`(${ext})`)
        ? fmt.label
        : `${fmt.label} (.${ext.toUpperCase()})`;

      a.href = dlUrl;
      a.innerHTML = `
        <span>${displayLabel}</span>
        <span class="dl-badge">⬇ Download</span>
      `;
      downloadList.appendChild(a);
    });

    statusBox.classList.add("hidden");
    resultCard.classList.remove("hidden");
  } catch (err) {
    showStatus(`Error: ${err.message}`);
  } finally {
    fetchBtn.disabled = false;
  }
});

pingServer();
