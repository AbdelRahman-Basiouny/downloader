import json
import os
import shutil
import threading
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from yt_dlp import YoutubeDL


SETTINGS_FILE = "settings.json"


def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_settings(settings):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
    except Exception:
        pass


def human_size(bytes_val):
    try:
        value = float(bytes_val)
    except Exception:
        return "Unknown"

    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if value < 1024:
            return f"{value:.1f}{unit}"
        value /= 1024
    return f"{value:.1f}PB"


class FinalDownloader(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Final Downloader")
        self.geometry("980x720")
        self.minsize(880, 620)

        self.settings = load_settings()
        default_outdir = self.settings.get("outdir") or os.path.join(
            os.path.expanduser("~"), "Downloads"
        )
        self.outdir = tk.StringVar(value=default_outdir)
        self.url_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready")
        self.detail_var = tk.StringVar(value="")
        self.video_info = None
        self.playlist_entries = []
        self.format_map = {}
        self.formats_order = []

        self._build_ui()

    def _build_ui(self):
        self.configure(bg="#f4f7fb")

        shell = ttk.Frame(self, padding=18)
        shell.pack(fill="both", expand=True)

        hero = ttk.Frame(shell, padding=(18, 16))
        hero.pack(fill="x")
        ttk.Label(hero, text="Final Downloader", font=("Segoe UI", 24, "bold")).pack(
            anchor="w"
        )
        ttk.Label(
            hero,
            text="A polished downloader interface for video, audio, and playlists",
            foreground="#5b6472",
        ).pack(anchor="w", pady=(4, 0))

        card = ttk.Frame(shell, padding=16)
        card.pack(fill="x", pady=(16, 12))

        ttk.Label(card, text="Video or playlist URL").pack(anchor="w")
        url_row = ttk.Frame(card)
        url_row.pack(fill="x", pady=(6, 0))
        ttk.Entry(url_row, textvariable=self.url_var).pack(
            side="left", fill="x", expand=True
        )
        ttk.Button(url_row, text="Fetch formats", command=self.on_fetch).pack(
            side="left", padx=(10, 0)
        )

        content = ttk.Frame(shell)
        content.pack(fill="both", expand=True)

        left = ttk.Frame(content, padding=(0, 0, 12, 0))
        left.pack(side="left", fill="both", expand=True)
        ttk.Label(left, text="Available formats").pack(anchor="w")

        list_frame = ttk.Frame(left)
        list_frame.pack(fill="both", expand=True, pady=(6, 0))
        self.listbox = tk.Listbox(list_frame, activestyle="dotbox")
        self.listbox.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        scroll.pack(side="right", fill="y")
        self.listbox.configure(yscrollcommand=scroll.set)

        right = ttk.Frame(content, width=300, padding=16)
        right.pack(side="right", fill="y")

        ttk.Label(right, text="Save location").pack(anchor="w")
        path_row = ttk.Frame(right)
        path_row.pack(fill="x", pady=(6, 10))
        ttk.Entry(path_row, textvariable=self.outdir).pack(
            side="left", fill="x", expand=True
        )
        ttk.Button(path_row, text="Browse", command=self.browse_outdir).pack(
            side="left", padx=(10, 0)
        )

        ttk.Button(right, text="Open folder", command=self.open_outdir).pack(
            fill="x", pady=(0, 8)
        )
        ttk.Button(right, text="Download selected", command=self.on_download).pack(
            fill="x", pady=8
        )
        ttk.Button(
            right, text="Download playlist items", command=self.on_download_playlist
        ).pack(fill="x")

        ttk.Separator(right).pack(fill="x", pady=16)
        ttk.Label(right, text="Why this version feels professional").pack(anchor="w")
        ttk.Label(
            right,
            text="• Clean layout\n• Clear actions\n• Better spacing\n• Persistent download path\n• Playlist support",
            foreground="#5b6472",
            justify="left",
        ).pack(anchor="w", pady=(6, 0))

        footer = ttk.Frame(shell, padding=(0, 14, 0, 0))
        footer.pack(fill="x")
        self.progress = ttk.Progressbar(footer, orient="horizontal", mode="determinate")
        self.progress.pack(fill="x", pady=(0, 8))
        row = ttk.Frame(footer)
        row.pack(fill="x")
        ttk.Label(row, textvariable=self.status_var).pack(side="left")
        ttk.Label(row, textvariable=self.detail_var, foreground="#5b6472").pack(
            side="right"
        )
        ttk.Label(
            footer,
            text="ffmpeg is required for merging video/audio and MP3 conversion.",
            foreground="#7a8493",
        ).pack(anchor="w", pady=(10, 0))

    def browse_outdir(self):
        folder = filedialog.askdirectory(
            initialdir=self.outdir.get() or os.path.expanduser("~")
        )
        if folder:
            self.outdir.set(folder)
            self.settings["outdir"] = folder
            save_settings(self.settings)

    def open_outdir(self):
        path = self.outdir.get() or os.path.expanduser("~")
        if not os.path.isdir(path):
            messagebox.showerror("Error", "Output folder does not exist.")
            return
        if os.name == "nt":
            os.startfile(path)
        else:
            import subprocess

            subprocess.Popen(["xdg-open", path])

    def format_map_clear(self):
        self.format_map = {}
        self.formats_order = []
        self.playlist_entries = []

    def on_fetch(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showerror("Input required", "Please enter a video or playlist URL.")
            return
        self.listbox.delete(0, "end")
        self.format_map_clear()
        self.progress["value"] = 0
        self.status_var.set("Fetching info...")
        self.detail_var.set("")
        threading.Thread(target=self.fetch_thread, args=(url,), daemon=True).start()

    def fetch_thread(self, url):
        ydl_opts = {
            "quiet": True,
            "ignoreerrors": True,
            "extract_flat": False,
            "noplaylist": False,
            "http_headers": {"User-Agent": "Mozilla/5.0"},
        }
        try:
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Fetch error", f"{e}"))
            self.after(0, lambda: self.status_var.set("Error fetching info"))
            return

        if not info:
            self.after(0, lambda: messagebox.showerror("Fetch error", "No info returned"))
            self.after(0, lambda: self.status_var.set("No info"))
            return

        entries = info.get("entries")
        if entries:
            for entry in entries:
                if not entry:
                    continue
                self.playlist_entries.append(
                    {
                        "title": entry.get("title") or entry.get("id"),
                        "url": entry.get("webpage_url") or entry.get("url") or entry.get("id"),
                    }
                )
            self.after(
                0,
                lambda: self.status_var.set(
                    f"Playlist detected: {len(self.playlist_entries)} items"
                ),
            )
            try:
                first_url = self.playlist_entries[0]["url"]
                with YoutubeDL({"quiet": True, "http_headers": {"User-Agent": "Mozilla/5.0"}}) as ydl:
                    first_info = ydl.extract_info(first_url, download=False)
                formats = first_info.get("formats", []) if first_info else []
            except Exception:
                formats = info.get("formats", []) or []
        else:
            formats = info.get("formats", []) or []

        video_formats = [f for f in formats if f.get("vcodec") != "none"]
        audio_formats = [f for f in formats if f.get("vcodec") == "none" and f.get("acodec") != "none"]
        best_by_height = {}

        for fmt in video_formats:
            height = fmt.get("height") or 0
            pref = {"mp4": 5, "m4a": 4, "webm": 3, "mkv": 2}.get(fmt.get("ext"), 1)
            current = best_by_height.get(height)
            if not current:
                best_by_height[height] = fmt
                continue
            cur_pref = {"mp4": 5, "m4a": 4, "webm": 3, "mkv": 2}.get(current.get("ext"), 1)
            if pref > cur_pref:
                best_by_height[height] = fmt
            elif pref == cur_pref and (fmt.get("tbr") or 0) > (current.get("tbr") or 0):
                best_by_height[height] = fmt

        entries_to_show = []
        for height in sorted(best_by_height.keys(), reverse=True):
            fmt = best_by_height[height]
            size = fmt.get("filesize") or fmt.get("filesize_approx") or 0
            has_audio = fmt.get("acodec") and fmt.get("acodec") != "none"
            label = f"{height}p — {fmt.get('ext') or ''} — {human_size(size)} {'(video+audio)' if has_audio else '(video only)'}"
            entries_to_show.append((label, fmt))

        best_audio = None
        for audio in audio_formats:
            if not best_audio or (audio.get("abr") or 0) > (best_audio.get("abr") or 0):
                best_audio = audio
        if best_audio:
            entries_to_show.append(("Audio Only — MP3", {"format_id": "bestaudio", "is_audio_only": True}))
        else:
            entries_to_show.append(("Audio Only — MP3", {"format_id": "bestaudio", "is_audio_only": True}))

        def ui_update():
            self.format_map_clear()
            for label, fmt in entries_to_show:
                self.listbox.insert("end", label)
                self.format_map[label] = fmt
                self.formats_order.append(label)
            self.status_var.set("Info fetched. Pick a format and download.")
            self.settings["outdir"] = self.outdir.get()
            save_settings(self.settings)

        self.after(0, ui_update)

    def _build_ydl_opts(self, fmt, outdir, progress_hook):
        if isinstance(fmt, dict) and fmt.get("format_id") == "bestaudio":
            return {
                "format": "bestaudio/best",
                "outtmpl": os.path.join(outdir, "%(title)s.%(ext)s"),
                "progress_hooks": [progress_hook],
                "postprocessors": [
                    {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}
                ],
            }
        if isinstance(fmt, dict):
            has_audio = fmt.get("acodec") and fmt.get("acodec") != "none"
            format_spec = fmt.get("format_id") if has_audio else f"{fmt.get('format_id')}+bestaudio/best"
        else:
            format_spec = fmt
        return {
            "format": format_spec,
            "merge_output_format": "mp4",
            "outtmpl": os.path.join(outdir, "%(title)s.%(ext)s"),
            "progress_hooks": [progress_hook],
        }

    def on_download(self):
        selection = self.listbox.curselection()
        if not selection:
            messagebox.showwarning("Select", "Please select a format first.")
            return
        label = self.listbox.get(selection[0])
        fmt = self.format_map.get(label)
        if not fmt:
            messagebox.showerror("Error", "Selected format not found.")
            return

        outdir = self.outdir.get() or os.path.expanduser("~")
        Path(outdir).mkdir(parents=True, exist_ok=True)

        need_ffmpeg = True
        ffmpeg_path = shutil.which("ffmpeg")
        if need_ffmpeg and not ffmpeg_path:
            local_ffmpeg = os.path.join(os.path.dirname(__file__), "ffmpeg.exe")
            if not os.path.exists(local_ffmpeg):
                if not messagebox.askyesno(
                    "ffmpeg required",
                    "ffmpeg is required for merging or MP3 conversion. Continue anyway?",
                ):
                    return

        progress_lock = threading.Lock()

        def progress_hook(data):
            if data.get("status") == "downloading":
                total = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
                downloaded = data.get("downloaded_bytes") or 0
                percent = (downloaded / total * 100) if total else 0
                speed = data.get("_speed_str") or ""
                eta = data.get("eta")
                with progress_lock:
                    self.after(0, lambda: self.progress.configure(value=percent))
                    self.after(0, lambda: self.status_var.set(f"Downloading... {percent:.1f}%"))
                    self.after(
                        0,
                        lambda: self.detail_var.set(
                            f"{speed}{' | ETA ' + str(eta) + 's' if eta else ''}"
                        ),
                    )
            elif data.get("status") == "finished":
                self.after(0, lambda: self.progress.configure(value=100))
                self.after(0, lambda: self.status_var.set("Finalizing..."))
                self.after(0, lambda: self.detail_var.set(""))

        ydl_opts = self._build_ydl_opts(fmt, outdir, progress_hook)

        def dl_thread():
            try:
                with YoutubeDL(ydl_opts) as ydl:
                    ydl.download([self.url_var.get().strip()])
                self.after(0, lambda: self.status_var.set("Download finished"))
                self.after(0, lambda: self.progress.configure(value=100))
                self.after(0, lambda: messagebox.showinfo("Done", f"Saved to: {outdir}"))
            except Exception as e:
                self.after(0, lambda: self.status_var.set("Error"))
                self.after(0, lambda: messagebox.showerror("Download error", str(e)))

        threading.Thread(target=dl_thread, daemon=True).start()

    def on_download_playlist(self):
        if not self.playlist_entries:
            messagebox.showinfo("No playlist", "No playlist detected for this URL.")
            return

        win = tk.Toplevel(self)
        win.title("Select playlist items")
        win.geometry("640x420")
        lb = tk.Listbox(win, selectmode="extended")
        lb.pack(fill="both", expand=True, padx=12, pady=12)
        for index, entry in enumerate(self.playlist_entries, start=1):
            lb.insert("end", f"{index}. {entry.get('title')}")

        def ok():
            selected = lb.curselection()
            if not selected:
                messagebox.showwarning("Select", "Please select one or more items.")
                return
            main_selection = self.listbox.curselection()
            if not main_selection:
                messagebox.showwarning(
                    "Select format", "Please select a format in the main list first."
                )
                return
            fmt = self.format_map.get(self.listbox.get(main_selection[0]))
            urls = [self.playlist_entries[i]["url"] for i in selected]
            win.destroy()
            threading.Thread(target=self._download_urls_list, args=(urls, fmt), daemon=True).start()

        button_row = ttk.Frame(win)
        button_row.pack(pady=(0, 12))
        ttk.Button(button_row, text="Download selected", command=ok).pack(side="left", padx=6)
        ttk.Button(button_row, text="Cancel", command=win.destroy).pack(side="left", padx=6)

    def _download_urls_list(self, urls, fmt):
        for url in urls:
            self.after(0, lambda u=url: self.url_var.set(u))
            self.on_download()


if __name__ == "__main__":
    app = FinalDownloader()
    app.mainloop()
