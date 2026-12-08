"""Xuat ket qua ra MapInfo TAB va MicroStation DGN V7.

Ban Python cua GDAL chi nhan chuoi UTF-8, nen chu tieng Viet duoc ma hoa lai
sau khi ghi: TAB di qua MIF/MID (van ban) roi chuyen sang TAB; DGN ghi chu tam
cung do dai roi va byte vao cac phan tu text (type 17).
"""
import glob
import os
import re
import shutil
import tempfile

from osgeo import gdal, ogr

from . import textenc

gdal.UseExceptions()

# (ten, kieu, do rong)
COMMON = [("Lop", ogr.OFTString, 64), ("Handle", ogr.OFTString, 16)]
FIELDS = {
    "point": [("CaoDo", ogr.OFTReal, 0), ("NguonCao", ogr.OFTString, 10),
              ("Ten", ogr.OFTString, 64), ("Ma", ogr.OFTString, 32),
              ("Block", ogr.OFTString, 64)],
    "line": [("CaoDo", ogr.OFTReal, 0), ("NguonCao", ogr.OFTString, 10),
             ("Loai", ogr.OFTString, 10), ("KiemTra", ogr.OFTString, 80),
             ("ChieuDai", ogr.OFTReal, 0)],
    "polygon": [("CaoDo", ogr.OFTReal, 0), ("DienTich", ogr.OFTReal, 0),
                ("ChuVi", ogr.OFTReal, 0)],
    "text": [("NoiDung", ogr.OFTString, 254), ("CaoChu", ogr.OFTReal, 0),
             ("Goc", ogr.OFTReal, 0)],
}
OGR_GEOM = {"point": ogr.wkbPoint, "line": ogr.wkbLineString,
            "polygon": ogr.wkbPolygon, "text": ogr.wkbPoint}


_RE_PEN = re.compile(r"PEN\(([^)]*)\)")
_RE_W = re.compile(r"w:([\d.]+)(g|px|pt|mm|cm|in)?")
_PT = {"pt": 1.0, "px": 0.75, "mm": 72 / 25.4, "cm": 72 / 2.54, "in": 72.0}
MAX_PEN_PT = 3.0


def sanitize_style(style):
    """Gioi han be rong net: polyline co do rong (width) trong CAD sang MapInfo thanh net
    day hang tram pt (dai mau to, dau net tron) -> chan toi da 3 pt."""
    if not style:
        return style

    def fix_w(m):
        v, unit = float(m.group(1)), m.group(2) or "px"
        if unit == "g":  # do rong theo don vi ban do -> net mong mac dinh
            return "w:1px"
        pt = v * _PT[unit]
        return f"w:{MAX_PEN_PT:g}pt" if pt > MAX_PEN_PT else m.group(0)

    return _RE_PEN.sub(lambda m: "PEN(" + _RE_W.sub(fix_w, m.group(1)) + ")", style)


def _esc(s):
    return (s or "").replace("\\", "\\\\").replace('"', '\\"')


def _clean_text(s):
    s = " ".join((s or "").replace("\\P", " ").split())
    # Dau " lam hong dong Text trong MIF -> doi sang ngoac kep cong (co trong CP1258)
    s = re.sub(r'"([^"]*)"', "“\\1”", s)
    return s.replace('"', "”")


def label_style(text, e, color="#000000"):
    h = e.text_height or 2.0
    return f'LABEL(t:"{_esc(text)}",s:{h:.3f}g,a:{e.text_angle or 0:.2f},c:{color},p:7)'


def _values(e, kind):
    v = {"Lop": e.layer, "Handle": e.handle}
    v.update(e.attrs)
    g = e.geom
    if kind == "line":
        v["ChieuDai"] = round(g.Length(), 3)
    elif kind == "polygon":
        v["DienTich"] = round(g.GetArea(), 3)
        v["ChuVi"] = round(g.Boundary().Length(), 3)
    elif kind == "text":
        v.update({"NoiDung": _clean_text(e.text), "CaoChu": e.text_height, "Goc": e.text_angle})
    return v


def _extent(groups, pad=1000.0):
    minx = miny = float("inf"); maxx = maxy = float("-inf")
    for ents in groups.values():
        for e in ents:
            x0, x1, y0, y1 = e.geom.GetEnvelope()
            minx, maxx = min(minx, x0), max(maxx, x1)
            miny, maxy = min(miny, y0), max(maxy, y1)
    if minx == float("inf"):
        return 0, 0, 1, 1
    return minx - pad, miny - pad, maxx + pad, maxy + pad


def _remove_tab(path):
    base = os.path.splitext(path)[0]
    for ext in (".tab", ".dat", ".map", ".id", ".ind", ".mif", ".mid"):
        found = {os.path.normcase(p): p for p in glob.glob(base + ext) + glob.glob(base + ext.upper())}
        for p in found.values():
            if os.path.exists(p):
                os.remove(p)


def _transcode_file(path, mode):
    with open(path, "rb") as f:
        raw = f.read()
    with open(path, "wb") as f:
        f.write(textenc.encode(raw.decode("utf-8", "replace"), mode))


_RE_BOX = re.compile(r"^\s*-?[\d.eE+-]+\s+-?[\d.eE+-]+\s+-?[\d.eE+-]+\s+-?[\d.eE+-]+\s*$")


def _fix_mif_text_boxes(mif_path, ents):
    """GDAL ghi khung bao da xoay cho Text nhung doc lai nhu khung chua xoay -> sai co chu.
    Ghi lai khung chua xoay: goc duoi trai = diem chen, cao = co chu."""
    with open(mif_path, "r", encoding="utf-8", errors="surrogateescape") as f:
        lines = f.read().split("\n")
    k, i = 0, 0
    while i < len(lines) and k < len(ents):
        if lines[i].strip().startswith("Text"):
            j = i + 1
            while j < len(lines) and not _RE_BOX.match(lines[j]):
                j += 1
            if j < len(lines):
                e = ents[k]
                h = (e.text_height or 2.0) / 0.69  # MITAB: co chu = 0.69 x chieu cao khung
                w = h * 0.6 * max(len(_clean_text(e.text)), 1)
                x, y = e.geom.GetX(), e.geom.GetY()
                lines[j] = f"    {x:.3f} {y:.3f} {x + w:.3f} {y + h:.3f}"
            k += 1
            i = j
        i += 1
    with open(mif_path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
        f.write("\n".join(lines))


def _set_tab_charset(tab_path, cs):
    with open(tab_path, "rb") as f:
        hdr = f.read()
    hdr = hdr.replace(b"!charset Neutral", b"!charset " + cs.encode())
    hdr = hdr.replace(b'Charset "Neutral"', b'Charset "' + cs.encode() + b'"')
    with open(tab_path, "wb") as f:
        f.write(hdr)


def _write_mif(path, name, kind, ents, srs, bounds):
    ds = ogr.GetDriverByName("MapInfo File").CreateDataSource(path, options=["FORMAT=MIF"])
    lyr = ds.CreateLayer(name, srs=srs, geom_type=OGR_GEOM[kind], options=[bounds])
    for fn, ft, w in COMMON + FIELDS[kind]:
        fd = ogr.FieldDefn(fn, ft)
        if ft == ogr.OFTReal:
            fd.SetWidth(14); fd.SetPrecision(3)
        elif w:
            fd.SetWidth(w)
        lyr.CreateField(fd)
    defn = lyr.GetLayerDefn()
    for e in ents:
        f = ogr.Feature(defn)
        for k, v in _values(e, kind).items():
            if v is not None and defn.GetFieldIndex(k) >= 0:
                f.SetField(k, v if not isinstance(v, str) else v[:120])
        g = e.geom.Clone()
        g.FlattenTo2D()
        f.SetGeometry(g)
        if kind == "text":
            f.SetStyleString(label_style(_clean_text(e.text)[:120], e))
        elif e.style and not e.style.startswith("LABEL"):
            f.SetStyleString(sanitize_style(e.style))
        lyr.CreateFeature(f)
    ds = None


def write_tab(groups, out_dir, srs, text_mode="cp1258", log=print):
    """groups: {(ten_lop, kind): [Entity]} -> moi nhom mot file .tab"""
    os.makedirs(out_dir, exist_ok=True)
    bx0, by0, bx1, by1 = _extent(groups)
    bounds = f"BOUNDS={bx0:.0f},{by0:.0f},{bx1:.0f},{by1:.0f}"
    cs = textenc.charset(text_mode)
    tmp = tempfile.mkdtemp(prefix="cad2gis_mif_")
    written = []
    try:
        for (name, kind), ents in sorted(groups.items()):
            ents = [e for e in ents if kind != "text" or _clean_text(e.text)]
            if not ents:
                continue
            mif = os.path.join(tmp, name + ".mif")
            _write_mif(mif, name, kind, ents, srs, bounds)
            if kind == "text":
                _fix_mif_text_boxes(mif, ents)
            _transcode_file(mif, text_mode)
            _transcode_file(os.path.join(tmp, name + ".mid"), text_mode)
            tab = os.path.join(out_dir, name + ".tab")
            _remove_tab(tab)
            # Charset MIF la "Neutral" -> GDAL chep nguyen byte sang TAB.
            # skipFailures: doi tuong loi bi bo qua thay vi lam hong ca lop.
            try:
                out = gdal.VectorTranslate(tab, mif, format="MapInfo File", skipFailures=True,
                                           layerCreationOptions=[bounds])
                if out is None:
                    raise RuntimeError("GDAL khong tao duoc file")
                n_out = out.GetLayer(0).GetFeatureCount()
                out = None  # dong file truoc khi sua header
            except Exception as ex:
                log(f"    ! Lop {name}: LOI khi ghi TAB ({ex}) -> bo qua lop nay")
                continue
            if n_out < len(ents):
                log(f"    ! Lop {name}: {len(ents) - n_out}/{len(ents)} doi tuong loi, da bo qua")
            _set_tab_charset(tab, cs)
            written.append((name, n_out, kind))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    log(f"    MapInfo TAB ({cs}): {len(written)} lop -> {out_dir}")
    return written


# --- Workspace MapInfo ---------------------------------------------------------
_KIND_ORDER = {"text": 0, "point": 1, "line": 2, "polygon": 3}


def _alias(prefix, name):
    """Ten bang trong MapInfo: ASCII, <= 31 ky tu, rieng cho tung ban ve
    (de mo nhieu ban ve cung luc khong bi trung ten bang)."""
    import unicodedata
    p = unicodedata.normalize("NFKD", prefix.replace("đ", "d").replace("Đ", "D"))
    p = re.sub(r"[^A-Za-z0-9]+", "_", p.encode("ascii", "ignore").decode()).strip("_")
    if not p or p[0].isdigit():
        p = "BV_" + p
    p = p[:max(1, 30 - len(name))]
    return (p + "_" + name)[:31]


def write_wor(written, tab_dir, wor_path, charset="WindowsVietnamese", log=print):
    """Tao workspace .WOR mo tat ca lop trong mot cua so ban do (chu tren cung, vung duoi cung)."""
    if not written:
        return None
    rel = os.path.relpath(tab_dir, os.path.dirname(wor_path))
    prefix = os.path.splitext(os.path.basename(wor_path))[0]
    items = sorted(written, key=lambda w: (_KIND_ORDER.get(w[2], 9), w[0]))
    lines = ["!Workspace", "!Version  700", f"!Charset {charset}"]
    names = []
    for name, _n, _k in items:
        a = _alias(prefix, name)
        while a in names:  # hiem: hai ten bi cat trung nhau
            a = a[:-2] + f"_{len(names) % 10}"
        names.append(a)
        lines.append(f'Open Table "{os.path.join(rel, name)}" As {a} Interactive')
    chunks = [",".join(names[i:i + 6]) for i in range(0, len(names), 6)]
    lines.append("Map From " + ",\n  ".join(chunks))
    lines += ['  Position (0.1,0.1) Units "in"',
              '  Width 11 Units "in" Height 7 Units "in"',
              "Set Window FrontWindow() ScrollBars On Autoscroll On Max", ""]
    with open(wor_path, "w", encoding="ascii", errors="replace", newline="\r\n") as f:
        f.write("\n".join(lines))
    log(f"    Workspace MapInfo: {wor_path}")
    return wor_path


# --- DGN V7 -------------------------------------------------------------------
def _patch_dgn_texts(path, encoded):
    """Thay chu tam 'XXX' trong cac phan tu text (type 17) bang byte that, theo thu tu ghi."""
    with open(path, "rb") as f:
        data = bytearray(f.read())
    off, k = 0, 0
    while off + 4 <= len(data) and k < len(encoded):
        if data[off] == 0xFF and data[off + 1] == 0xFF:
            break
        etype = data[off + 1] & 0x7F
        size = 4 + 2 * (data[off + 2] | (data[off + 3] << 8))
        if etype == 17:
            enc = encoded[k]
            n = len(enc)
            ph = b"X" * n
            elem = data[off:off + size]
            pos = elem.find(ph)
            while pos >= 2 and elem[pos - 2] != n:
                pos = elem.find(ph, pos + 1)
            if pos >= 2:
                data[off + pos:off + pos + n] = enc
            k += 1
        off += size
    with open(path, "wb") as f:
        f.write(data)
    return k


def write_dgn(groups, path, rules, is_3d=True, text_mode="cp1258", log=print, level_map=None):
    """Ghi tat ca vao mot file DGN V7, moi nhom mot level
    (level_map {layer CAD: level}: moi layer CAD mot level, mau/net van theo nhom)."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    if os.path.exists(path):
        os.remove(path)
    x0, y0, x1, y1 = _extent(groups, pad=0)
    # Goc toa do o giua vung ve de UOR (so nguyen 32 bit) khong bi tran.
    ox, oy = round((x0 + x1) / 2), round((y0 + y1) / 2)
    opts = ["3D=YES" if is_3d else "3D=NO", "MASTER_UNIT_NAME=m", "SUB_UNIT_NAME=mm",
            "SUB_UNITS_PER_MASTER_UNIT=1000", "UOR_PER_SUB_UNIT=1",
            f"ORIGIN={-ox},{-oy},0"]  # toa do = UOR/scale - origin
    ds = ogr.GetDriverByName("DGN").CreateDataSource(path, options=opts)
    lyr = ds.CreateLayer("elements")
    defn = lyr.GetLayerDefn()
    n = 0
    encoded = []
    for (name, kind), ents in sorted(groups.items()):
        for e in ents:
            c = rules.by_name.get(e.cls, {})
            sym = c.get("dgn", {})
            if c.get("role") == "contour" and e.attrs.get("Loai") == "Cai" and c.get("dgn_major"):
                sym = c["dgn_major"]
            if level_map:
                sym = dict(sym, level=level_map.get(e.layer, 63))
            if kind == "text":
                b = textenc.encode(_clean_text(e.text), text_mode)[:255]
                if not b:
                    continue
            f = ogr.Feature(defn)
            f.SetField("Level", int(sym.get("level", 0)))
            f.SetField("ColorIndex", int(sym.get("color", 0)))
            f.SetField("Weight", int(sym.get("weight", 0)))
            f.SetField("Style", int(sym.get("style", 0)))
            g = e.geom.Clone()
            if not is_3d:
                g.FlattenTo2D()
            f.SetGeometry(g)
            if kind == "text":
                f.SetStyleString(label_style("X" * len(b), e))
                encoded.append(b)
            lyr.CreateFeature(f)
            n += 1
    ds = None
    patched = _patch_dgn_texts(path, encoded)
    if patched != len(encoded):
        log(f"    ! Chi ma hoa duoc {patched}/{len(encoded)} chu trong DGN")
    log(f"    DGN V7: {n} doi tuong -> {path}")
    return n
