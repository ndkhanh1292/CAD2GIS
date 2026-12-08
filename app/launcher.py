"""Diem khoi dong giao dien: bat moi loi (ke ca loi import) va bao bang hop thoai,
vi ung dung chay bang pythonw nen khong co cua so dong lenh de xem loi."""
import os
import sys
import traceback


def _report(msg):
    d = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "CAD2GIS")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, "loi_khoi_dong.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(msg)
    text = ("CAD2GIS không khởi động được.\n\n" + msg.strip().splitlines()[-1]
            + f"\n\nChi tiết lỗi đã lưu tại:\n{path}")
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, "CAD2GIS", 0x10)
    except Exception:
        print(text, file=sys.stderr)


def main():
    try:
        from app.gui import main as gui_main
        gui_main()
    except SystemExit:
        raise
    except Exception:
        _report(traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()
