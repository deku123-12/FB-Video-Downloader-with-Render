const API_BASE = "https://fb-video-downloader-with-render.onrender.com";
const HISTORY_KEY = "lim3rd_fb_history_v1";

const serverTelemetry = document.getElementById("serverTelemetry");
const telemetryText = document.getElementById("telemetryText");
const fbUrlInput = document.getElementById("fbUrlInput");
const clearBtn = document.getElementById("clearBtn");
const copyBtn = document.getElementById("copyBtn");
const pasteBtn = document.getElementById("pasteBtn");
const fetchBtn = document.getElementById("fetchBtn");
const statusBox = document.getElementById("statusBox");

const resultCard = document.getElementById("resultCard");
const thumbImg = document.getElementById("thumbImg");
const videoTitle = document.getElementById("videoTitle");
const uploaderText = document.getElementById("uploaderText");
const durationBadge = document.getElementById("durationBadge");
const downloadList = document.getElementById("downloadList");

const historyCard = document.getElementById("historyCard");
const historyList = document.getElementById("historyList");
const clearHistoryBtn = document.getElementById("clearHistoryBtn");

function syncInputActions() {
  const hasText = Boolean(fbUrlInput && fbUrlInput.value.trim());
  if (clearBtn) clearBtn.classList.toggle("hidden", !hasText);
  if (copyBtn) copyBtn.classList.toggle("hidden", !hasText);
}

function showStatus(msg, isError = false) {
  if (!statusBox) return;
  statusBox.textContent = msg;
  statusBox.classList.toggle("error", isError);
  statusBox.classList.remove("hidden");
}

function hideStatus() {
  if (!statusBox) return;
  statusBox.classList.remove("error");
  statusBox.classList.add("hidden");
}

function cleanFilePart(text, fallback, maxLen = 60) {
  const cleaned = (text || "")
    .replace(/[\\/:*?"<>|]+/g, "")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, maxLen);
  return cleaned || fallback;
}

function formatBytes(bytes) {
  if (!bytes || bytes <= 0) return "";
  const mb = bytes / (1024 * 1024);
  if (mb >= 1) return `~${mb.toFixed(1)} MB`;
  const kb = bytes / 1024;
  return `~${Math.round(kb)} KB`;
}

function formatDuration(sec) {
  const total = Number(sec) || 0;
  if (total <= 0) return "";
  const mins = Math.floor(total / 60);
  const rem = Math.floor(total % 60);
  return `${String(mins).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
}

function loadHistory() {
  try {
    const raw = localStorage.getItem(HISTORY_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function saveHistory(item) {
  try {
    const current = loadHistory().filter((x) => x.url !== item.url);
    current.unshift(item);
    localStorage.setItem(HISTORY_KEY, JSON.stringify(current.slice(0, 5)));
    renderHistory();
  } catch {}
}

function renderHistory() {
  if (!historyCard || !historyList) return;
  const items = loadHistory();
  historyList.innerHTML = "";

  if (!items.length) {
    historyCard.classList.add("hidden");
    return;
  }

  historyCard.classList.remove("hidden");

  items.forEach((item) => {
    const row = document.createElement("div");
    row.className = "history-item";

    const labelSpan = document.createElement("span");
    labelSpan.className = "history-text";
    labelSpan.textContent = `${item.uploader} — ${item.title}`;

    const useBtn = document.createElement("button");
    useBtn.type = "button";
    useBtn.className = "history-load-btn";
    useBtn.textContent = "Load";
    useBtn.addEventListener("click", () => {
      fbUrlInput.value = item.url;
      syncInputActions();
      fetchBtn.click();
    });

    row.appendChild(labelSpan);
    row.appendChild(useBtn);
    historyList.appendChild(row);
  });
}

async function pingServer() {
  try {
    const res = await fetch(`${API_BASE}/`);
    if (res.ok) {
      if (serverTelemetry) serverTelemetry.className = "telemetry online";
      if (telemetryText) telemetryText.textContent = "API Online";
    } else {
      throw new Error();
    }
  } catch {
    if (serverTelemetry) serverTelemetry.className = "telemetry offline";
    if (telemetryText) telemetryText.textContent = "API Waking / Offline";
  }
}

if (fbUrlInput) {
  fbUrlInput.addEventListener("input", syncInputActions);
  fbUrlInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      fetchBtn.click();
    }
  });
}

if (clearBtn) {
  clearBtn.addEventListener("click", () => {
    fbUrlInput.value = "";
    syncInputActions();
    fbUrlInput.focus();
    hideStatus();
  });
}

if (copyBtn) {
  copyBtn.addEventListener("click", async () => {
    const val = fbUrlInput.value.trim();
    if (!val) return;
    try {
      await navigator.clipboard.writeText(val);
      const prev = copyBtn.textContent;
      copyBtn.textContent = "Copied";
      setTimeout(() => {
        copyBtn.textContent = prev;
      }, 1400);
    } catch {
      showStatus("Unable to copy automatically.", true);
    }
  });
}

if (pasteBtn) {
  pasteBtn.addEventListener("click", async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text) {
        fbUrlInput.value = text.trim();
        syncInputActions();
      }
    } catch {
      showStatus("Clipboard blocked—long press and paste the link manually.", true);
    }
  });
}

if (clearHistoryBtn) {
  clearHistoryBtn.addEventListener("click", () => {
    localStorage.removeItem(HISTORY_KEY);
    renderHistory();
  });
}

fetchBtn.addEventListener("click", async () => {
  const url = fbUrlInput.value.trim();
  if (!url) {
    showStatus("Please paste a Facebook video or Reels link first.", true);
    return;
  }

  fetchBtn.disabled = true;
  if (resultCard) resultCard.classList.add("hidden");
  showStatus("Extracting video and audio streams from server...");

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

    const durText = formatDuration(data.duration);
    const uploaderLabel = data.uploader || "Facebook Creator";

    if (thumbImg) {
      thumbImg.src = data.thumbnail || "";
      thumbImg.alt = data.title || "Video thumbnail";
    }
    if (videoTitle) videoTitle.textContent = data.title || "Facebook Video";
    if (uploaderText) uploaderText.textContent = uploaderLabel;

    if (durationBadge) {
      if (durText) {
        durationBadge.textContent = durText;
        durationBadge.classList.remove("hidden");
      } else {
        durationBadge.classList.add("hidden");
      }
    }

    if (downloadList) downloadList.innerHTML = "";

    const cleanUploader = cleanFilePart(data.uploader, "Facebook Creator", 60);

    (data.formats || []).forEach((fmt) => {
      const cleanLabel = cleanFilePart(fmt.label, "Media", 60);
      const ext = (fmt.ext || "mp4").toLowerCase();
      const fullName = `${cleanUploader} - ${cleanLabel}.${ext}`;

      const a = document.createElement("a");
      a.className = "dl-item";

      const isMerge = Boolean(fmt.merge && fmt.audio_url);
      const dlUrl = isMerge
        ? `${API_BASE}/api/merge-download?video_url=${encodeURIComponent(
            fmt.url
          )}&audio_url=${encodeURIComponent(
            fmt.audio_url
          )}&filename=${encodeURIComponent(fullName)}`
        : `${API_BASE}/api/proxy-download?media_url=${encodeURIComponent(
            fmt.url
          )}&filename=${encodeURIComponent(fullName)}`;

      const baseLabel = fmt.label.toLowerCase().endsWith(`(${ext})`)
        ? fmt.label
        : `${fmt.label} (.${ext.toUpperCase()})`;

      const sizeText = formatBytes(fmt.filesize);
      const modeText = isMerge ? "Auto-merged stream" : "Direct stream";
      const metaParts = [sizeText, modeText].filter(Boolean).join(" • ");

      a.href = dlUrl;
      a.innerHTML = `
        <div class="dl-info">
          <span class="dl-title">${baseLabel}</span>
          <span class="dl-meta">${metaParts}</span>
        </div>
        <span class="dl-badge">⬇ Download</span>
      `;

      a.addEventListener("click", () => {
        const badge = a.querySelector(".dl-badge");
        if (isMerge) {
          if (badge) {
            badge.textContent = "⚙ Merging...";
            badge.classList.add("merging");
          }
          showStatus(
            `Merging ${fmt.label} on server—please wait a few seconds...`
          );
          setTimeout(() => {
            if (badge) {
              badge.textContent = "⬇ Download";
              badge.classList.remove("merging");
            }
            hideStatus();
          }, 12000);
        } else {
          if (badge) badge.textContent = "⬇ Starting...";
          setTimeout(() => {
            if (badge) badge.textContent = "⬇ Download";
          }, 4000);
        }
      });

      if (downloadList) downloadList.appendChild(a);
    });

    saveHistory({
      url,
      title: data.title || "Facebook Video",
      uploader: uploaderLabel,
    });

    hideStatus();
    if (resultCard) resultCard.classList.remove("hidden");
  } catch (err) {
    showStatus(`Error: ${err.message}`, true);
  } finally {
    fetchBtn.disabled = false;
  }
});

syncInputActions();
pingServer();
renderHistory();
setInterval(pingServer, 10 * 60 * 1000);
