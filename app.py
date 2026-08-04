import os

from flask import Flask, render_template, request, jsonify, Response
from yt_dlp import YoutubeDL


app = Flask(__name__)


def human_size(value):
    try:
        size = float(value)
    except Exception:
        return "Unknown"
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size < 1024:
            return f"{size:.1f}{unit}"
        size /= 1024
    return f"{size:.1f}PB"


def extract_info(url: str):
    with YoutubeDL({"quiet": True, "ignoreerrors": True, "noplaylist": False}) as ydl:
        return ydl.extract_info(url, download=False)


def build_format_items(formats):
    best_by_height = {}
    audio_formats = []
    for fmt in formats or []:
        if fmt.get("vcodec") == "none" and fmt.get("acodec") != "none":
            audio_formats.append(fmt)
            continue
        if fmt.get("vcodec") == "none":
            continue
        height = fmt.get("height") or 0
        current = best_by_height.get(height)
        if not current:
            best_by_height[height] = fmt
            continue
        pref = {"mp4": 5, "m4a": 4, "webm": 3, "mkv": 2}.get(fmt.get("ext"), 1)
        cur_pref = {"mp4": 5, "m4a": 4, "webm": 3, "mkv": 2}.get(current.get("ext"), 1)
        if pref > cur_pref or ((fmt.get("tbr") or 0) > (current.get("tbr") or 0)):
            best_by_height[height] = fmt

    items = []
    for height in sorted(best_by_height.keys(), reverse=True):
        fmt = best_by_height[height]
        has_audio = fmt.get("acodec") and fmt.get("acodec") != "none"
        size = fmt.get("filesize") or fmt.get("filesize_approx") or 0
        label = f"{height}p — {fmt.get('ext') or ''} — {human_size(size)} {'(video+audio)' if has_audio else '(video only)'}"
        items.append(
            {
                "format_id": fmt.get("format_id"),
                "label": label,
                "height": height,
                "ext": fmt.get("ext") or "",
                "has_audio": bool(has_audio),
                "filesize": size,
            }
        )

    items.append(
        {
            "format_id": "bestaudio",
            "label": "Audio Only — MP3",
            "height": 0,
            "ext": "mp3",
            "has_audio": True,
            "filesize": 0,
        }
    )
    return items


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/fetch")
def api_fetch():
    payload = request.get_json(silent=True) or {}
    url = payload.get("url", "").strip()
    if not url:
        return jsonify({"error": "URL is required"}), 400

    info = extract_info(url)
    if not info:
        return jsonify({"error": "No info returned"}), 404

    entries = info.get("entries")
    if entries:
        playlist = []
        first_formats = []
        for entry in entries:
            if not entry:
                continue
            playlist.append(
                {
                    "title": entry.get("title") or entry.get("id"),
                    "url": entry.get("webpage_url") or entry.get("url") or entry.get("id"),
                }
            )
        if playlist:
            try:
                first_info = extract_info(playlist[0]["url"])
                first_formats = build_format_items(first_info.get("formats", []) if first_info else [])
            except Exception:
                first_formats = build_format_items(info.get("formats", []))
        return jsonify({"playlist": playlist, "formats": first_formats})

    return jsonify({"formats": build_format_items(info.get("formats", [])), "playlist": []})


@app.get("/download")
def download():
    url = request.args.get("url", "").strip()
    format_id = request.args.get("format_id", "").strip()
    if not url or not format_id:
        return jsonify({"error": "Missing url or format_id"}), 400

    save_dir = request.args.get("save_dir") or os.path.join(os.path.expanduser("~"), "Downloads")
    os.makedirs(save_dir, exist_ok=True)

    if "://" not in url:
        return jsonify({"error": "Invalid url"}), 400

    if format_id == "bestaudio":
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": os.path.join(save_dir, "%(title)s.%(ext)s"),
            "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}],
        }
    else:
        ydl_opts = {
            "format": f"{format_id}+bestaudio/best",
            "merge_output_format": "mp4",
            "outtmpl": os.path.join(save_dir, "%(title)s.%(ext)s"),
        }

    with YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    return Response("ok", mimetype="text/plain")


if __name__ == "__main__":
    app.run(debug=True)
