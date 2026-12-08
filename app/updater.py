"""Kiem tra va cai ban moi tu GitHub Releases (repo cong khai, khong can dang nhap)."""
import hashlib
import json
import os
import re
import subprocess
import tempfile
import urllib.request

from . import __version__
from .config import APP_DIR

REPO = "ndkhanh1292/CAD2GIS"
API_LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{REPO}/releases"
UA = {"User-Agent": "CAD2GIS-updater", "Accept": "application/vnd.github+json"}


def parse_version(s):
    nums = re.findall(r"\d+", s or "")
    return tuple(int(n) for n in nums[:3]) + (0,) * (3 - len(nums[:3]))


def is_installed():
    """True neu app duoc cai bang bo cai (co trinh go cai dat Inno Setup)."""
    return os.path.isfile(os.path.join(APP_DIR, "unins000.exe"))


def check_latest(timeout=15):
    """Tra ve dict: version, tag, notes, url, published, asset {name, url, size, sha256}, newer."""
    import urllib.error
    req = urllib.request.Request(API_LATEST, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as ex:
        if ex.code == 404:
            raise RuntimeError("Chưa có bản phát hành nào trên GitHub.")
        if ex.code == 403:
            raise RuntimeError("GitHub tạm giới hạn số lần kiểm tra, hãy thử lại sau ít phút.")
        raise RuntimeError(f"GitHub trả lỗi {ex.code}.")
    except urllib.error.URLError as ex:
        raise RuntimeError(f"Không kết nối được GitHub ({ex.reason}).")
    asset = None
    for a in data.get("assets", []):
        if re.match(r"CAD2GIS_Setup_.*\.exe$", a.get("name", ""), re.I):
            digest = a.get("digest") or ""
            asset = {"name": a["name"], "url": a["browser_download_url"], "size": a.get("size", 0),
                     "sha256": digest.split(":", 1)[1].lower() if digest.startswith("sha256:") else None}
            break
    tag = data.get("tag_name", "")
    return {"version": tag.lstrip("vV"), "tag": tag, "notes": data.get("body") or "",
            "url": data.get("html_url") or RELEASES_PAGE, "published": data.get("published_at", "")[:10],
            "asset": asset, "newer": parse_version(tag) > parse_version(__version__)}


def download(asset, progress=None, should_stop=None):
    """Tai bo cai ve thu muc tam, kiem tra SHA-256 neu GitHub cung cap. Tra ve duong dan file."""
    d = os.path.join(tempfile.gettempdir(), "CAD2GIS_update")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, asset["name"])
    h = hashlib.sha256()
    req = urllib.request.Request(asset["url"], headers={"User-Agent": UA["User-Agent"]})
    with urllib.request.urlopen(req, timeout=60) as r, open(path + ".part", "wb") as f:
        total = int(r.headers.get("Content-Length") or asset.get("size") or 0)
        done = 0
        while True:
            if should_stop and should_stop():
                raise RuntimeError("Đã hủy tải.")
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            h.update(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)
    if asset.get("sha256") and h.hexdigest() != asset["sha256"]:
        os.remove(path + ".part")
        raise RuntimeError("File tải về không khớp mã SHA-256 của GitHub, đã xóa. Hãy thử lại.")
    if os.path.exists(path):
        os.remove(path)
    os.replace(path + ".part", path)
    return path


def run_installer(setup_path):
    """Chay bo cai: ban da cai -> cai de im lang vao dung thu muc roi mo lai app;
    ban portable/thu muc khac -> mo bo cai binh thuong de nguoi dung chon."""
    if is_installed():
        # Ghi file .bat roi chay (tranh loi dau ngoac kep khi truyen lenh qua cmd /c)
        bat = os.path.join(os.path.dirname(setup_path), "cai_ban_moi.bat")
        relaunch = os.path.join(APP_DIR, "CAD2GIS.vbs")
        with open(bat, "w", encoding="utf-8") as f:
            f.write("@echo off\r\nchcp 65001 >nul\r\n"
                    "rem Cho CAD2GIS dong han roi cai ban moi va mo lai\r\n"
                    "timeout /t 2 /nobreak >nul\r\n"
                    f'"{setup_path}" /SILENT /SUPPRESSMSGBOXES /NORESTART /DIR="{APP_DIR}"\r\n'
                    f'start "" wscript.exe "{relaunch}"\r\n')
        flags = 0x08000000 | 0x00000200  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
        try:  # tach khoi job object cua tien trinh cha (neu duoc phep) de khong bi tat theo
            subprocess.Popen(["cmd", "/c", bat], creationflags=flags | 0x01000000, close_fds=True)
        except OSError:
            subprocess.Popen(["cmd", "/c", bat], creationflags=flags, close_fds=True)
    else:
        os.startfile(setup_path)
