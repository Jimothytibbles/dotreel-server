"""At launch: replace this exe with the newest GitHub release and restart."""
import hashlib, json, os, re, subprocess, sys, urllib.request
from pathlib import Path

def num(v):
    return [int(n) for n in re.findall(r"\d+", v)]

def update(repo, asset, version):
    if not getattr(sys, "frozen", False) or version == "dev":
        return
    exe = Path(sys.executable)
    old, new = exe.with_suffix(".old"), exe.with_suffix(".new")
    try:
        old.unlink(missing_ok=True)
    except OSError:
        pass  # still closing; removed next launch
    try:
        url = f"https://api.github.com/repos/{repo}/releases/latest"
        with urllib.request.urlopen(url, timeout=5) as r:
            d = json.load(r)
        if num(d["tag_name"]) <= num(version):
            return
        a = next(a for a in d["assets"] if a["name"] == asset)
        with urllib.request.urlopen(a["browser_download_url"], timeout=30) as r:
            data = r.read()
        digest = "sha256:" + hashlib.sha256(data).hexdigest()
        if len(data) != a["size"] or a.get("digest") not in (None, digest):
            return
        new.write_bytes(data)
        exe.rename(old)  # Windows allows renaming a running exe, not overwriting it
        try:
            new.rename(exe)
        except OSError:
            old.rename(exe)
            return
        subprocess.Popen([str(exe)], env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"))
    except Exception:
        return  # offline or blocked: keep running this version
    os._exit(0)
