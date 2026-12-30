"""Descargador de YouTube: aplicación web para descargar vídeos en MP4
y audio en MP3 directamente en el dispositivo.

Uso personal: descarga solo contenido propio o con permiso del titular.
Requiere yt-dlp y ffmpeg instalados en el servidor.
"""
import os
import re
import uuid

import yt_dlp
from flask import Flask, jsonify, render_template, request, send_file

app = Flask(__name__)

DOWNLOAD_DIR = os.path.join(os.path.dirname(__file__), "downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

MAX_MB = 200
YOUTUBE_RE = re.compile(
    r"^(https?://)?(www\.|m\.)?(youtube\.com/(watch\?.*v=|shorts/|live/)|youtu\.be/)[\w\-]{11}"
)

jobs = {}


def clean_url(url: str) -> str:
    return (url or "").strip()


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/analyze")
def analyze():
    data = request.get_json(force=True)
    url = clean_url(data.get("url", ""))
    if not YOUTUBE_RE.match(url):
        return jsonify(error="Pega un enlace válido de YouTube."), 400
    try:
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True}) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:  # yt-dlp detalla el motivo (bloqueo, privado, etc.)
        return jsonify(error=f"YouTube no devolvió la información: {exc}"), 422

    formats = []
    for f in info.get("formats", []):
        if f.get("vcodec") not in (None, "none") and f.get("height"):
            formats.append(
                {
                    "format_id": f["format_id"],
                    "label": f"{f['height']}p",
                    "ext": f.get("ext"),
                    "filesize": f.get("filesize") or f.get("filesize_approx"),
                }
            )
    formats.sort(key=lambda x: int(x["label"][:-1]), reverse=True)
    return jsonify(
        title=info.get("title"),
        channel=info.get("uploader"),
        duration=info.get("duration"),
        thumbnail=info.get("thumbnail"),
        formats=formats,
    )


@app.post("/api/download")
def download():
    data = request.get_json(force=True)
    url = clean_url(data.get("url", ""))
    kind = data.get("kind", "mp4")  # "mp4" | "mp3"
    quality = str(data.get("quality", "720"))
    if not YOUTUBE_RE.match(url):
        return jsonify(error="Enlace no válido."), 400

    job_id = uuid.uuid4().hex
    outtmpl = os.path.join(DOWNLOAD_DIR, f"{job_id}.%(ext)s")

    if kind == "mp3":
        bitrate = quality if quality in ("320", "192", "128") else "192"
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": outtmpl,
            "quiet": True,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": bitrate,
                }
            ],
        }
    else:
        height = quality if quality.isdigit() else "720"
        ydl_opts = {
            "format": (
                f"bestvideo[height<={height}]+bestaudio/"
                f"best[height<={height}]/best"
            ),
            "merge_output_format": "mp4",
            "outtmpl": outtmpl,
            "quiet": True,
        }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            if kind == "mp3":
                filename = os.path.splitext(filename)[0] + ".mp3"
            else:
                filename = os.path.splitext(filename)[0] + ".mp4"
    except Exception as exc:
        return jsonify(error=f"La descarga falló: {exc}"), 422

    size_mb = os.path.getsize(filename) / (1024 * 1024)
    if size_mb > MAX_MB:
        os.remove(filename)
        return jsonify(error=f"El archivo supera el límite de {MAX_MB} MB."), 422

    jobs[job_id] = {"path": filename, "title": info.get("title", "video")}
    return jsonify(job_id=job_id, title=info.get("title"), size_mb=round(size_mb, 2))


@app.get("/api/file/<job_id>")
def file(job_id):
    job = jobs.get(job_id)
    if not job or not os.path.exists(job["path"]):
        return jsonify(error="Archivo no encontrado o ya eliminado."), 404
    ext = os.path.splitext(job["path"])[1]
    safe_title = re.sub(r"[^\w\- ]", "", job["title"]).strip() or "video"
    return send_file(job["path"], as_attachment=True, download_name=f"{safe_title}{ext}")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
