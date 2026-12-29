import json, re, secrets, socket, threading, urllib.request, webbrowser, tkinter as tk
from pathlib import Path
from tkinter import filedialog
import server

VERSION = "dev"  # the release build writes the tag here
LATEST = "https://api.github.com/repos/Jimothytibbles/dotreel-server/releases/latest"
newest = []
CFG = Path.home() / ".dotreel.json"
FONT = ("Consolas", 11)
GLYPHS = {"D": "1E 11 11 11 11 11 1E", "O": "0E 11 11 11 11 11 0E", "T": "1F 04 04 04 04 04 04",
          "R": "1E 11 11 1E 14 12 11", "E": "1F 10 10 1E 10 10 1F", "L": "10 10 10 10 10 10 1F"}

try:
    cfg = json.loads(CFG.read_text())
except (OSError, ValueError):
    cfg = {}
cfg.setdefault("folder", "")
cfg.setdefault("key", secrets.token_hex(4))
httpd = None

def check_update():
    num = lambda v: [int(n) for n in re.findall(r"\d+", v)]
    try:
        with urllib.request.urlopen(LATEST, timeout=8) as r:
            d = json.load(r)
        # wait until the exe is attached, so the link is never empty
        if num(d["tag_name"]) > num(VERSION) and any(a["name"] == "DotReel.exe" for a in d["assets"]):
            newest.append(d)
    except (OSError, ValueError, KeyError):
        pass  # offline: check again next launch

def show_update():
    if checker.is_alive():
        return root.after(500, show_update)
    if newest:
        d = newest[0]
        b = button(f'Update {d["tag_name"]} available: download', lambda: webbrowser.open(d["html_url"]))
        b.pack_configure(after=title)

def save():
    CFG.write_text(json.dumps(cfg))

def lan_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"

def refresh():
    files.delete(0, "end")
    found = server.scan(cfg["folder"]) if Path(cfg["folder"]).is_dir() and cfg["folder"] else []
    for v in found:
        files.insert("end", f'{v["path"]}  ({v["size"] / 1e6:.0f} MB)')
    count.set(f"{len(found)} videos")
    folder.set(cfg["folder"] or "No folder chosen")

def choose():
    d = filedialog.askdirectory()
    if d:
        cfg["folder"] = d
        save()
        if httpd:
            httpd.root = Path(d).resolve()
        refresh()

def toggle():
    global httpd
    if httpd:
        server.stop(httpd)
        httpd = None
        toggle_btn.config(text="Start server")
        status.set("○ Stopped")
        address.set("")
        return
    if not cfg["folder"] or not Path(cfg["folder"]).is_dir():
        return status.set("Choose a video folder first")
    try:
        httpd = server.start(cfg["folder"], cfg["key"])
    except OSError as e:
        return status.set(f"Could not start: {e}")
    toggle_btn.config(text="Stop server")
    status.set("● Running")
    address.set(f'http://{lan_ip()}:8420/api/videos?key={cfg["key"]}')

def copy():
    root.clipboard_clear()
    root.clipboard_append(address.get())

root = tk.Tk()
root.title(f"DotReel Server {VERSION}")
root.configure(bg="black", padx=20, pady=16)
root.minsize(560, 480)
save()

title = tk.Canvas(root, width=7 * 6 * 8, height=7 * 8, bg="black", highlightthickness=0)
for i, ch in enumerate("DOTREEL"):
    for y, row in enumerate(GLYPHS[ch].split()):
        for x in range(5):
            if int(row, 16) >> (4 - x) & 1:
                px, py = i * 48 + x * 8, y * 8
                title.create_oval(px + 1, py + 1, px + 7, py + 7, fill="white", outline="")
title.pack(anchor="w", pady=(0, 12))

def label(var):
    tk.Label(root, textvariable=var, bg="black", fg="white", font=FONT, anchor="w",
             wraplength=520, justify="left").pack(fill="x", pady=3)

def button(text, cmd):
    b = tk.Button(root, text=text, command=cmd, bg="black", fg="white", activebackground="white",
                  activeforeground="black", font=FONT, relief="solid", bd=1, pady=4)
    b.pack(fill="x", pady=3)
    return b

folder, status, address, count = (tk.StringVar() for _ in range(4))
status.set("○ Stopped")
label(folder)
button("Choose video folder", choose)
toggle_btn = button("Start server", toggle)
label(status)
label(address)
button("Copy address", copy)
label(count)
files = tk.Listbox(root, bg="black", fg="white", font=FONT, highlightbackground="#3a3a3a", bd=0)
files.pack(fill="both", expand=True, pady=3)
button("Refresh list", refresh)
refresh()
if VERSION != "dev":
    checker = threading.Thread(target=check_update, daemon=True)
    checker.start()
    show_update()
root.mainloop()
