# final_downloader.py
# Video downloader (clean, final) - Dev: AbdelRahman Adel Basiouny
# Requires: python, yt-dlp, ffmpeg (for merging / mp3 conversion)
import os
import json
import threading
import math
import shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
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

def save_settings(s):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(s, f, indent=2)
    except Exception:
        pass

def human_size(bytes_val):
    try:
        b = int(bytes_val)
    except Exception:
        return "Unknown"
    for unit in ["B","KB","MB","GB","TB"]:
        if b < 1024:
            return f"{b:.1f}{unit}"
        b /= 1024
    return f"{b:.1f}PB"

class FinalDownloader(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Video Downloader — Dev: AbdelRahman Adel Basiouny")
        self.geometry("820x620")
        self.minsize(720,520)

        self.settings = load_settings()
        # default save path -> Downloads
        default = self.settings.get("outdir") or os.path.join(os.path.expanduser("~"), "Downloads")
        self.outdir = tk.StringVar(value=default)
        self.url_var = tk.StringVar()
        self.format_map = {}   # label -> format dict
        self.formats_order = []  # labels order for listbox

        self._build_ui()

    def _build_ui(self):
        # Top: title & dev
        top = ttk.Frame(self, padding=(10,8))
        top.pack(fill="x")
        ttk.Label(top, text="Video Downloader", font=("Segoe UI", 18, "bold")).pack(side="left")
        ttk.Label(top, text="Dev: AbdelRahman Adel Basiouny", foreground="#555").pack(side="right")

        # URL row
        row = ttk.Frame(self, padding=(10,6))
        row.pack(fill="x")
        ttk.Label(row, text="Video / Playlist URL:").pack(anchor="w")
        entry_row = ttk.Frame(row)
        entry_row.pack(fill="x", pady=4)
        url_entry = ttk.Entry(entry_row, textvariable=self.url_var, width=80)
        url_entry.pack(side="left", fill="x", expand=True)
        ttk.Button(entry_row, text="Fetch formats", command=self.on_fetch).pack(side="left", padx=6)

        # Middle: formats list + controls
        mid = ttk.Frame(self, padding=(10,6))
        mid.pack(fill="both", expand=True)

        left_box = ttk.Frame(mid)
        left_box.pack(side="left", fill="both", expand=True)

        ttk.Label(left_box, text="Available formats (best one per resolution):").pack(anchor="w")
        self.listbox = tk.Listbox(left_box, height=20, selectmode="single", activestyle="dotbox")
        self.listbox.pack(fill="both", expand=True, pady=6)
        scrollbar = ttk.Scrollbar(left_box, orient="vertical", command=self.listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.listbox.config(yscrollcommand=scrollbar.set)

        right_box = ttk.Frame(mid, width=260)
        right_box.pack(side="right", fill="y", padx=(8,0))

        # Outdir chooser
        ttk.Label(right_box, text="Save to:").pack(anchor="w")
        path_frame = ttk.Frame(right_box)
        path_frame.pack(fill="x", pady=4)
        self.path_label = ttk.Entry(path_frame, textvariable=self.outdir, width=36)
        self.path_label.pack(side="left", fill="x", expand=True)
        ttk.Button(path_frame, text="Browse", command=self.browse_outdir).pack(side="left", padx=6)

        # Buttons
        ttk.Button(right_box, text="Open folder", command=self.open_outdir).pack(fill="x", pady=(6,2))
        ttk.Button(right_box, text="Download selected", command=self.on_download).pack(fill="x", pady=4)
        ttk.Button(right_box, text="Download playlist selection (if any)", command=self.on_download_playlist).pack(fill="x", pady=4)

        # Progress & status
        bottom = ttk.Frame(self, padding=(10,8))
        bottom.pack(fill="x")
        self.progress = ttk.Progressbar(bottom, orient="horizontal", length=700, mode="determinate")
        self.progress.pack(pady=(4,6))
        self.status_var = tk.StringVar(value="Ready")
        status_row = ttk.Frame(bottom)
        status_row.pack(fill="x")
        ttk.Label(status_row, textvariable=self.status_var).pack(side="left", anchor="w")
        # speed & eta
        self.detail_var = tk.StringVar(value="")
        ttk.Label(status_row, textvariable=self.detail_var, foreground="#333").pack(side="right", anchor="e")

        # Footer: tips
        foot = ttk.Frame(self, padding=(10,6))
        foot.pack(fill="x")
        ttk.Label(foot, text="Note: ffmpeg must be installed and in PATH (or put ffmpeg.exe in this program folder) for merging and MP3 conversion.").pack(anchor="w")

        # Internal state
        self.video_info = None
        self.playlist_entries = []  # if playlist
        self.selected_playlist_indices = []

    # -------------- UI actions --------------
    def browse_outdir(self):
        folder = filedialog.askdirectory(initialdir=self.outdir.get() or os.path.expanduser("~"))
        if folder:
            self.outdir.set(folder)
            self.settings["outdir"] = folder
            save_settings(self.settings)

    def open_outdir(self):
        path = self.outdir.get() or os.path.expanduser("~")
        if os.path.isdir(path):
            if os.name == "nt":
                os.startfile(path)
            else:
                import subprocess
                subprocess.Popen(["xdg-open", path])
        else:
            messagebox.showerror("Error", "Output folder does not exist.")

    def on_fetch(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showerror("Input required", "Please enter a video or playlist URL.")
            return
        # clear
        self.listbox.delete(0, "end")
        self.format_map_clear()
        self.progress['value'] = 0
        self.status_var.set("Fetching info...")
        self.detail_var.set("")
        threading.Thread(target=self.fetch_thread, args=(url,), daemon=True).start()

    def format_map_clear(self):
        self.format_map = {}
        self.formats_order = []
        self.playlist_entries = []

    def fetch_thread(self, url):
        # Use headers & safe options to increase success
        ydl_opts = {
            "quiet": True,
            "ignoreerrors": True,
            "extract_flat": False,
            "noplaylist": False,  # we will detect playlist
            "http_headers": {"User-Agent": "Mozilla/5.0"},
        }
        try:
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Fetch error", f"Failed to fetch info:\n{e}"))
            self.after(0, lambda: self.status_var.set("Error fetching info"))
            return

        if not info:
            self.after(0, lambda: messagebox.showerror("Fetch error", "No info returned for this URL"))
            self.after(0, lambda: self.status_var.set("No info"))
            return

        # Handle playlist vs single
        entries = info.get("entries")
        if entries:
            # playlist: build list of entries (title + url)
            self.playlist_entries = []
            for e in entries:
                if e:
                    title = e.get("title") or e.get("id")
                    video_url = e.get("webpage_url") or e.get("url") or e.get("id")
                    self.playlist_entries.append({"title": title, "url": video_url})
            # show playlist count and prompt to pick one or use playlist downloader button
            self.after(0, lambda: self.status_var.set(f"Playlist detected: {len(self.playlist_entries)} items"))
            # For playlist, show top-level formats from the playlist meta if available (not always reliable)
            # We'll fetch formats from the first entry to present options
            if self.playlist_entries:
                first_url = self.playlist_entries[0].get("url")
                try:
                    with YoutubeDL({"quiet": True, "http_headers": {"User-Agent": "Mozilla/5.0"}}) as y:
                        first_info = y.extract_info(first_url, download=False)
                        formats = first_info.get("formats", [])
                except Exception:
                    formats = info.get("formats", []) or []
            else:
                formats = info.get("formats", []) or []
        else:
            formats = info.get("formats", []) or []

        # Build unique-quality map: key = height (int), prefer mp4 and larger tbr/filesize
        video_formats = [f for f in formats if f.get("vcodec") != "none"]
        audio_formats = [f for f in formats if f.get("vcodec") == "none" and f.get("acodec") != "none"]

        best_by_height = {}
        for f in video_formats:
            h = f.get("height") or 0
            # use ext priority: mp4 > m4a > webm > mkv > others
            pref = {"mp4":5, "m4a":4, "webm":3, "mkv":2}.get(f.get("ext"),1)
            current = best_by_height.get(h)
            if not current:
                best_by_height[h] = f
            else:
                # choose by pref first, then tbr, then filesize
                cur_pref = {"mp4":5, "m4a":4, "webm":3, "mkv":2}.get(current.get("ext"),1)
                if pref > cur_pref:
                    best_by_height[h] = f
                else:
                    # compare tbr or filesize
                    if (f.get("tbr") or 0) > (current.get("tbr") or 0):
                        best_by_height[h] = f
                    elif (f.get("filesize") or 0) > (current.get("filesize") or 0):
                        best_by_height[h] = f

        # Sort heights descending (highest first)
        heights_sorted = sorted(best_by_height.keys(), reverse=True)

        # Prepare list entries
        entries_to_show = []
        for h in heights_sorted:
            f = best_by_height[h]
            # label
            ext = f.get("ext") or ""
            id_ = f.get("format_id") or ""
            size = f.get("filesize") or f.get("filesize_approx") or 0
            size_h = human_size(size)
            # detect whether this format already contains audio
            has_audio = (f.get("acodec") and f.get("acodec") != "none")
            note = "(video+audio)" if has_audio else "(video only)"
            label = f"{h}p — {ext} — {size_h} {note}  [id:{id_}]"
            entries_to_show.append((label, f))

        # Add audio-only option (MP3)
        # pick best audio by bitrate
        best_audio = None
        for a in audio_formats:
            if not best_audio or (a.get("abr") or 0) > (best_audio.get("abr") or 0):
                best_audio = a
        # also consider audio streams that are paired with video (formats that include audio)
        # we will allow MP3 option either way
        entries_to_show.append(("Audio Only — MP3 (bestaudio)", {"format_id":"bestaudio", "is_audio_only":True}))

        # update UI from main thread
        def ui_update():
            self.format_map_clear()
            for label, f in entries_to_show:
                self.listbox.insert("end", label)
                # store full format dict or minimal info
                self.format_map[label] = f
                self.formats_order.append(label)
            self.status_var.set("Info fetched. Select a format and press Download.")
            # save last outdir
            self.settings["outdir"] = self.outdir.get()
            save_settings(self.settings)

        self.after(0, ui_update)

    # -------------- Download flows --------------
    def on_download(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showwarning("Select", "Please select a format first.")
            return
        label = self.listbox.get(sel[0])
        fmt = self.format_map.get(label)
        if not fmt:
            messagebox.showerror("Error", "Selected format not found.")
            return
        url = self.url_var.get().strip()
        if not url:
            messagebox.showerror("Error", "URL missing.")
            return

        outdir = self.outdir.get() or os.path.expanduser("~")
        if not os.path.isdir(outdir):
            try:
                os.makedirs(outdir, exist_ok=True)
            except Exception as e:
                messagebox.showerror("Error", f"Cannot create output folder:\n{e}")
                return

        # check ffmpeg availability if needed
        need_merge_or_convert = False
        is_audio_mp3 = False
        if isinstance(fmt, dict) and fmt.get("format_id") == "bestaudio":
            is_audio_mp3 = True
            need_merge_or_convert = True
        else:
            # if format is video dict and video-only (no acodec) -> require merging
            if isinstance(fmt, dict):
                has_audio = (fmt.get("acodec") and fmt.get("acodec") != "none")
                if not has_audio:
                    need_merge_or_convert = True

        ffmpeg_path = shutil.which("ffmpeg")
        if need_merge_or_convert and not ffmpeg_path:
            # also allow ffmpeg present in program folder
            local_ffmpeg = os.path.join(os.path.dirname(__file__), "ffmpeg.exe")
            if not os.path.exists(local_ffmpeg):
                if not messagebox.askyesno("ffmpeg required", "ffmpeg is required to merge audio/video or convert to MP3.\n\nDo you want to continue without ffmpeg? (This will likely produce video without audio or fail)"):
                    return
            else:
                ffmpeg_path = local_ffmpeg

        # prepare ydl_opts
        progress_lock = threading.Lock()
        def progress_hook(d):
            status = d.get("status")
            if status == "downloading":
                # percent available in _percent_str or compute
                percent_str = d.get("_percent_str")
                speed_str = d.get("_speed_str") or d.get("speed") or ""
                eta = d.get("eta")
                total = d.get("total_bytes") or d.get("total_bytes_estimate")
                downloaded = d.get("downloaded_bytes") or d.get("downloaded_bytes")
                percent_val = 0.0
                if percent_str:
                    try:
                        percent_val = float(percent_str.replace("%",""))
                    except Exception:
                        if total and downloaded:
                            percent_val = downloaded/total*100
                else:
                    if total and downloaded:
                        percent_val = downloaded/total*100
                with progress_lock:
                    self.progress['value'] = percent_val
                    self.status_var.set(f"Downloading... {percent_val:.1f}%")
                    detail = ""
                    if speed_str:
                        detail += f"{speed_str}"
                    if eta:
                        detail += f" | ETA {eta}s"
                    self.detail_var.set(detail)
            elif status == "finished":
                with progress_lock:
                    self.progress['value'] = 100
                    self.status_var.set("Finalizing (merging/converting)...")
                    self.detail_var.set("")

        # decide format spec
        if is_audio_mp3:
            ydl_opts = {
                "format": "bestaudio/best",
                "outtmpl": os.path.join(outdir, "%(title)s.%(ext)s"),
                "progress_hooks": [progress_hook],
                "postprocessors": [
                    {"key":"FFmpegExtractAudio", "preferredcodec":"mp3", "preferredquality":"192"}
                ]
            }
        else:
            # video selection: fmt might be dict or format_id string
            if isinstance(fmt, dict):
                format_id = fmt.get("format_id")
                has_audio = (fmt.get("acodec") and fmt.get("acodec") != "none")
                if has_audio:
                    format_spec = format_id
                else:
                    format_spec = f"{format_id}+bestaudio/best"
            else:
                format_spec = fmt  # fallback
            ydl_opts = {
                "format": format_spec,
                "merge_output_format": "mp4",
                "outtmpl": os.path.join(outdir, "%(title)s.%(ext)s"),
                "progress_hooks": [progress_hook],
            }

        # perform download in thread
        def dl_thread():
            try:
                self.progress['value'] = 0
                self.detail_var.set("")
                with YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                self.after(0, lambda: self.status_var.set("Download finished ✅"))
                self.after(0, lambda: self.progress.configure(value=100))
                messagebox.showinfo("Done", f"Saved to: {outdir}")
            except Exception as e:
                self.after(0, lambda: self.status_var.set("Error ❌"))
                messagebox.showerror("Download error", f"{e}")
        threading.Thread(target=dl_thread, daemon=True).start()

    def on_download_playlist(self):
        # show simple selection dialog for playlist entries if available, else message
        if not self.playlist_entries:
            messagebox.showinfo("No playlist", "No playlist detected for this URL.")
            return
        # Build a simple selection window
        win = tk.Toplevel(self)
        win.title("Select playlist items to download")
        win.geometry("600x400")
        lb = tk.Listbox(win, selectmode="extended")
        lb.pack(fill="both", expand=True)
        for i, e in enumerate(self.playlist_entries):
            lb.insert("end", f"{i+1}. {e.get('title')}")
        def ok():
            sel = lb.curselection()
            if not sel:
                messagebox.showwarning("Select", "Please select one or more items.")
                return
            urls = [self.playlist_entries[i]["url"] for i in sel]
            win.destroy()
            # ask user to choose format from current listbox (or default best)
            sel_main = self.listbox.curselection()
            if not sel_main:
                messagebox.showwarning("Select format", "Please select a format (from main list) to apply to playlist items.")
                return
            label = self.listbox.get(sel_main[0])
            fmt = self.format_map.get(label)
            # start playlist downloads sequentially (could be parallel, but sequential keeps simple)
            threading.Thread(target=self._download_urls_list, args=(urls, fmt), daemon=True).start()
        ttk.Button(win, text="Download selected", command=ok).pack(pady=6)
        ttk.Button(win, text="Cancel", command=win.destroy).pack()

    def _download_urls_list(self, urls, fmt):
        # downloads multiple urls one by one using same format spec logic as on_download
        for u in urls:
            # set url text so hooks show correctly
            self.url_var.set(u)
            # reuse on_download logic but adapted
            label = None
            # find label for fmt in format_map if fmt is dict
            if isinstance(fmt, dict):
                # find label by id
                found_label = None
                for k,v in self.format_map.items():
                    if isinstance(v, dict) and v.get("format_id") == fmt.get("format_id"):
                        found_label = k
                        break
                if not found_label:
                    # fallback to choosing first entry
                    found_label = self.listbox.get(0)
                label = found_label
            else:
                # fmt might be 'bestaudio' string
                for k,v in self.format_map.items():
                    if v == fmt:
                        label = k
                        break
            # select label in listbox for UI
            if label:
                try:
                    idx = self.formats_order.index(label)
                    self.listbox.selection_clear(0, "end")
                    self.listbox.select_set(idx)
                except Exception:
                    pass
            self.on_download()
            # wait a bit before next (downloads run in background threads)
            import time
            time.sleep(1)

if __name__ == "__main__":
    app = FinalDownloader()
    app.mainloop()
