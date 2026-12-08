"""Ma hoa chu tieng Viet cho MapInfo 32-bit va DGN V7 (khong ho tro Unicode).

cp1258 : Unicode -> Windows-1258 (MapInfo charset "WindowsVietnamese")
legacy : giu nguyen byte cua font TCVN3 (.VnTime) / VNI tu ban ve CAD
         (charset "WindowsLatin1"; dung font TCVN3/VNI de hien thi)
"""
import unicodedata

MODES = {
    "cp1258": ("Unicode -> WindowsVietnamese (CP1258)", "WindowsVietnamese"),
    "legacy": ("Giu nguyen byte TCVN3 / VNI", "WindowsLatin1"),
}
_TONES = {"̀", "́", "̃", "̉", "̣"}


def _cp1258(s):
    out = bytearray()
    for ch in s:
        try:
            out += ch.encode("cp1258")
            continue
        except UnicodeEncodeError:
            pass
        d = unicodedata.normalize("NFD", ch)
        base = unicodedata.normalize("NFC", d[0] + "".join(m for m in d[1:] if m not in _TONES))
        try:
            b = base.encode("cp1258") + b"".join(m.encode("cp1258") for m in d[1:] if m in _TONES)
        except UnicodeEncodeError:
            b = b"?"
        out += b
    return bytes(out)


def _legacy(s):
    out = bytearray()
    for ch in s:
        try:
            out += ch.encode("cp1252")
        except UnicodeEncodeError:
            out += bytes([ord(ch)]) if ord(ch) < 256 else b"?"
    return bytes(out)


# --- Chu nguon TCVN3 (ABC, font .VnTime) -> Unicode ---------------------------
_TCVN3 = {
    0xA1: "Ă", 0xA2: "Â", 0xA3: "Ê", 0xA4: "Ô", 0xA5: "Ơ", 0xA6: "Ư", 0xA7: "Đ",
    0xA8: "ă", 0xA9: "â", 0xAA: "ê", 0xAB: "ô", 0xAC: "ơ", 0xAD: "ư", 0xAE: "đ",
    0xB5: "à", 0xB6: "ả", 0xB7: "ã", 0xB8: "á", 0xB9: "ạ",
    0xBB: "ằ", 0xBC: "ẳ", 0xBD: "ẵ", 0xBE: "ắ", 0xC6: "ặ",
    0xC7: "ầ", 0xC8: "ẩ", 0xC9: "ẫ", 0xCA: "ấ", 0xCB: "ậ",
    0xCC: "è", 0xCE: "ẻ", 0xCF: "ẽ", 0xD0: "é", 0xD1: "ẹ",
    0xD2: "ề", 0xD3: "ể", 0xD4: "ễ", 0xD5: "ế", 0xD6: "ệ",
    0xD7: "ì", 0xD8: "ỉ", 0xDC: "ĩ", 0xDD: "í", 0xDE: "ị",
    0xDF: "ò", 0xE1: "ỏ", 0xE2: "õ", 0xE3: "ó", 0xE4: "ọ",
    0xE5: "ồ", 0xE6: "ổ", 0xE7: "ỗ", 0xE8: "ố", 0xE9: "ộ",
    0xEA: "ờ", 0xEB: "ở", 0xEC: "ỡ", 0xED: "ớ", 0xEE: "ợ",
    0xEF: "ù", 0xF1: "ủ", 0xF2: "ũ", 0xF3: "ú", 0xF4: "ụ",
    0xF5: "ừ", 0xF6: "ử", 0xF7: "ữ", 0xF8: "ứ", 0xF9: "ự",
    0xFA: "ỳ", 0xFB: "ỷ", 0xFC: "ỹ", 0xFD: "ý", 0xFE: "ỵ",
}

def _bytes_of(s):
    """Chu doc tu DXF co the da bi giai ma theo CP1252: lay lai byte goc."""
    out = bytearray()
    for ch in s:
        o = ord(ch)
        if o < 256:
            out.append(o)
        else:
            try:
                out += ch.encode("cp1252")
            except UnicodeEncodeError:
                return None
    return bytes(out)


def is_tcvn3(s):
    """Chuoi chi gom ky tu 8-bit va co ma tieng Viet TCVN3."""
    if not s:
        return False
    b = _bytes_of(s)
    return b is not None and any(c in _TCVN3 for c in b)


def tcvn3_to_unicode(s):
    b = _bytes_of(s)
    if b is None:
        return s
    return "".join(_TCVN3.get(c, chr(c)) for c in b)


def detect_source(texts):
    """'tcvn3' neu da so chuoi co dau mang dang TCVN3, nguoc lai 'unicode'."""
    tc = uni = 0
    for s in texts:
        if not s:
            continue
        if any(ord(c) > 0x24F for c in s) or any(0x100 <= ord(c) <= 0x1FF for c in s):
            uni += 1
        elif is_tcvn3(s):
            tc += 1
    return "tcvn3" if tc > uni else "unicode"


def encode(s, mode):
    if s is None:
        return b""
    return _legacy(s) if mode == "legacy" else _cp1258(s)


def charset(mode):
    return MODES.get(mode, MODES["cp1258"])[1]
