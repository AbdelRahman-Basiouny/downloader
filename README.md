# Final Downloader

Professional web-ready downloader for videos, audio, and playlists.

## Features

- Fetch available formats from a URL
- Show one best stream per resolution
- Download video with audio when available
- Download audio-only as MP3
- Choose a custom save location
- Playlist item selection
- Progress / status feedback

## Web deployment path

This project is being prepared for a Flask-based web deployment so it can be published online with a browser UI.

### GitHub hosting

- **GitHub Pages:** not suitable for the backend because Flask and yt-dlp need a server.
- **GitHub Actions:** useful for CI/CD, but not as the runtime host.
- **Best option:** push the repo to GitHub, then deploy the Flask app to Render / Railway / PythonAnywhere / Fly.io, with GitHub as the source repo.

### Deploy on Render

1. Push this repo to GitHub.
2. Create a new **Web Service** on Render from the repo.
3. Or let Render read `render.yaml` from the repo root.
4. Use Python 3.11.
5. Add `ffmpeg` on the host if the platform supports it, because video/audio merging and MP3 conversion depend on it.

### Quick publish flow

1. Create a GitHub repository and push this project.
2. Connect that repository to Render and select the web service.
3. Confirm Render uses `render.yaml` or `gunicorn app:app`.
4. Deploy and open the live URL.

## Desktop version

Run the desktop app:

```bash
python final_downloader.py
```

## Requirements

- Python 3.8+
- yt-dlp
- ffmpeg

Install dependencies:

```bash
pip install yt-dlp
```
