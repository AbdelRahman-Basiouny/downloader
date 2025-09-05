# 🎬 Final Downloader  
**Developer: AbdelRahman Adel Basiouny**

---

## 📖 Overview
**Final Downloader** is a lightweight and user-friendly tool to download videos and audio from the internet (e.g., YouTube).  
It was designed to be simple, efficient, and provide a clean interface similar to popular download managers.

---

## 🚀 Features
- ✅ Displays only **one best stream per resolution** (no duplicates).  
- ✅ Download videos with **audio included** at the selected quality.  
- ✅ Option to download **audio-only in MP3 format**.  
- ✅ Choose download location before starting.  
- ✅ Progress bar + percentage + download speed indicator.  
- ✅ Works on Windows (via Python script or EXE build).  

---

## 🛠️ Requirements
- Python 3.8+  
- [yt-dlp](https://github.com/yt-dlp/yt-dlp)  
- [ffmpeg](https://ffmpeg.org/) (for merging video/audio and MP3 conversion)  
- (Optional) [ttkbootstrap](https://github.com/israel-dryer/ttkbootstrap) for enhanced GUI styling  

Install dependencies:
```bash
pip install yt-dlp ttkbootstrap
