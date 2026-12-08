"""Doc ban ve DWG/DXF thanh danh sach doi tuong (Entity).

DWG: uu tien dung ODA File Converter (mien phi) de chuyen sang DXF;
neu khong co, thu driver CAD cua GDAL (chi doc duoc DWG R2000).
"""
import glob
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field

from osgeo import gdal, ogr

gdal.UseExceptions()


@dataclass
class Entity:
    layer: str
    kind: str                     # point | line | polygon | text
    geom: ogr.Geometry
    text: str = None
    style: str = None
    block: str = None
    handle: str = None
    text_height: float = None
    text_angle: float = 0.0
    block_attrs: list = field(default_factory=list)
    cls: str = None               # nhom sau khi phan loai
    attrs: dict = field(default_factory=dict)


# --- ODA File Converter ------------------------------------------------------
def find_oda(user_path=None):
    cands = []
    if user_path:
        cands.append(user_path)
    for base in (r"C:\Program Files\ODA", r"C:\Program Files (x86)\ODA"):
        cands += sorted(glob.glob(os.path.join(base, "*", "ODAFileConverter.exe")), reverse=True)
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return None


def dwg_to_dxf(dwg_path, oda_exe, work_dir):
    in_dir = os.path.join(work_dir, "in")
    out_dir = os.path.join(work_dir, "out")
    os.makedirs(in_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    name = os.path.basename(dwg_path)
    shutil.copy2(dwg_path, os.path.join(in_dir, name))
    # ODAFileConverter <in> <out> <version> <type> <recurse> <audit> [filter]
    cmd = [oda_exe, in_dir, out_dir, "ACAD2018", "DXF", "0", "1", name]
    si = subprocess.STARTUPINFO() if os.name == "nt" else None
    if si:
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    # ODA la chuong trinh Qt rieng: khong cho no nhan bien moi truong Qt/Python cua QGIS
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("QT_", "QML", "PYTHON", "GDAL", "PROJ", "O4W", "OSGEO4W"))}
    subprocess.run(cmd, check=False, timeout=600, startupinfo=si, env=env)
    dxf = os.path.join(out_dir, os.path.splitext(name)[0] + ".dxf")
    if not os.path.isfile(dxf):
        raise RuntimeError("ODA File Converter khong tao duoc DXF tu " + name)
    return dxf


CACHE_DIR = os.path.join(os.environ.get("LOCALAPPDATA", tempfile.gettempdir()), "CAD2GIS", "cache")


def _cache_path(dwg):
    """DXF da chuyen tu DWG duoc giu lai: quet layer roi chuyen doi khong phai chay ODA 2 lan.
    Khoa = duong dan + kich thuoc + thoi gian sua -> DWG doi thi chuyen lai."""
    import hashlib
    st = os.stat(dwg)
    key = f"{os.path.abspath(dwg).lower()}|{st.st_size}|{int(st.st_mtime)}"
    os.makedirs(CACHE_DIR, exist_ok=True)
    return os.path.join(CACHE_DIR, hashlib.sha1(key.encode("utf-8")).hexdigest()[:20] + ".dxf")


def _cache_cleanup(max_days=7, max_bytes=3 * 1024 ** 3):
    import time
    try:
        files = sorted((os.path.join(CACHE_DIR, f) for f in os.listdir(CACHE_DIR) if f.endswith(".dxf")),
                       key=os.path.getmtime, reverse=True)
        total, now = 0, time.time()
        for f in files:
            total += os.path.getsize(f)
            if total > max_bytes or now - os.path.getmtime(f) > max_days * 86400:
                os.remove(f)
    except OSError:
        pass


def _dxf_version(path):
    with open(path, "rb") as f:
        head = f.read(8000).decode("ascii", "replace")
    m = re.search(r"\$ACADVER\s+1\s+AC(\d{4})", head)
    return int(m.group(1)) if m else 0


def open_cad(path, oda_exe=None, explode_blocks=False, dxf_encoding=None, log=print):
    """Mo file, tra ve (datasource, thu_muc_tam_hoac_None)."""
    gdal.SetConfigOption("DXF_INLINE_BLOCKS", "TRUE" if explode_blocks else "FALSE")
    gdal.SetConfigOption("DXF_MERGE_BLOCK_GEOMETRIES", "FALSE")
    gdal.SetConfigOption("DXF_FEATURE_LIMIT_PER_BLOCK", "-1")
    ext = os.path.splitext(path)[1].lower()
    tmp = None
    if ext == ".dwg":
        oda = find_oda(oda_exe)
        if oda:
            cached = _cache_path(path)
            if os.path.isfile(cached):
                log("  Dung lai ban DXF da chuyen truoc do (DWG khong thay doi)")
            else:
                tmp = tempfile.mkdtemp(prefix="cad2gis_")
                log(f"  Chuyen DWG -> DXF bang ODA File Converter ...")
                dxf = dwg_to_dxf(path, oda, tmp)
                os.replace(dxf, cached)
                _cache_cleanup()
            path = cached
        else:
            log("  Khong thay ODA File Converter, thu doc DWG truc tiep (chi ho tro DWG R2000).")
            try:
                ds = gdal.OpenEx(path, gdal.OF_VECTOR, allowed_drivers=["CAD"])
            except RuntimeError as e:
                raise RuntimeError(
                    "Khong doc duoc DWG. Hay cai ODA File Converter (mien phi) "
                    "hoac luu ban ve sang DXF. Chi tiet: " + str(e))
            return ds, None
    # DXF tu AutoCAD 2007 (AC1021) tro len luon la UTF-8, du $DWGCODEPAGE ghi gi.
    if not dxf_encoding and _dxf_version(path) >= 1021:
        dxf_encoding = "UTF-8"
    gdal.SetConfigOption("DXF_ENCODING", dxf_encoding or None)
    ds = gdal.OpenEx(path, gdal.OF_VECTOR, allowed_drivers=["DXF"])
    return ds, tmp


# --- Doc doi tuong ----------------------------------------------------------
_RE_TEXT = re.compile(r't:"(?:[^"\\]|\\.)*"')
_RE_SIZE = re.compile(r'[,(]s:(-?[\d.]+)(g|pt|px|mm|cm|in)?')
_RE_ANGLE = re.compile(r'[,(]a:(-?[\d.]+)')

_MULTI = {ogr.wkbMultiPoint, ogr.wkbMultiLineString, ogr.wkbMultiPolygon,
          ogr.wkbGeometryCollection}


def _explode(g):
    if g is None:
        return
    if g.HasCurveGeometry():
        g = g.GetLinearGeometry()
    t = ogr.GT_Flatten(g.GetGeometryType())
    if t in _MULTI:
        for i in range(g.GetGeometryCount()):
            yield from _explode(g.GetGeometryRef(i).Clone())
    else:
        yield g


def _clean_geom(g):
    """Loai/sua hinh hong tu CAD (hatch thieu diem, vong chua khep). Tra ve None neu bo."""
    t = ogr.GT_Flatten(g.GetGeometryType())
    if t == ogr.wkbLineString:
        return g if g.GetPointCount() >= 2 else None
    if t == ogr.wkbPolygon:
        poly = ogr.Geometry(ogr.wkbPolygon)
        for i in range(g.GetGeometryCount()):
            ring = g.GetGeometryRef(i).Clone()
            ring.CloseRings()
            if ring.GetPointCount() >= 4:
                poly.AddGeometry(ring)
            elif i == 0:
                return None  # vong ngoai hong -> bo ca vung
        if g.Is3D():
            poly.Set3D(True)
        return poly if poly.GetGeometryCount() else None
    return g


def _kind(g, is_text):
    t = ogr.GT_Flatten(g.GetGeometryType())
    if t == ogr.wkbPoint:
        return "text" if is_text else "point"
    if t == ogr.wkbLineString:
        return "line"
    if t == ogr.wkbPolygon:
        return "polygon"
    return None


def _field(f, idx):
    if idx < 0 or not f.IsFieldSet(idx):
        return None
    return f.GetField(idx)


def read_entities(ds):
    ents = []
    for li in range(ds.GetLayerCount()):
        lyr = ds.GetLayer(li)
        if lyr.GetName().lower() == "blocks":
            continue
        d = lyr.GetLayerDefn()
        names = {d.GetFieldDefn(i).GetName().lower(): i for i in range(d.GetFieldCount())}
        i_layer = names.get("layer", -1)
        i_text = names.get("text", -1)
        i_block = names.get("blockname", -1)
        i_handle = names.get("entityhandle", -1)
        i_attrs = names.get("blockattributes", -1)
        lyr.ResetReading()
        for f in lyr:
            layer = _field(f, i_layer) or lyr.GetName()
            text = _field(f, i_text)
            style = f.GetStyleString() or ""
            is_text = bool(text) or style.startswith("LABEL")
            h = a = None
            if is_text:
                rest = _RE_TEXT.sub("", style)
                m = _RE_SIZE.search(rest)
                if m:
                    h = float(m.group(1))
                m = _RE_ANGLE.search(rest)
                a = float(m.group(1)) if m else 0.0
            battrs = _field(f, i_attrs) or []
            if isinstance(battrs, str):
                battrs = [battrs]
            for g in _explode(f.GetGeometryRef()):
                k = _kind(g, is_text)
                if not k or g.IsEmpty():
                    continue
                g = _clean_geom(g)
                if g is None:
                    continue
                ents.append(Entity(
                    layer=str(layer), kind=k, geom=g.Clone(), text=text, style=style,
                    block=_field(f, i_block), handle=_field(f, i_handle),
                    text_height=h, text_angle=a or 0.0, block_attrs=list(battrs)))
    return ents


def read_drawing(path, oda_exe=None, explode_blocks=False, dxf_encoding=None, log=print):
    """Doc ca ban ve: tra ve danh sach Entity (dung cho xem truoc va chon layer)."""
    ds, tmp = open_cad(path, oda_exe, explode_blocks, dxf_encoding, log)
    try:
        return read_entities(ds)
    finally:
        ds = None
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def layer_stats(ents):
    stats = {}
    for e in ents:
        s = stats.setdefault(e.layer, {"point": 0, "line": 0, "polygon": 0, "text": 0})
        s[e.kind] += 1
    return stats


def scan_layers(path, oda_exe=None, explode_blocks=False, dxf_encoding=None, log=print):
    """Thong ke so doi tuong theo layer: {layer: {kind: count}}."""
    ds, tmp = open_cad(path, oda_exe, explode_blocks, dxf_encoding, log)
    try:
        stats = {}
        for e in read_entities(ds):
            s = stats.setdefault(e.layer, {"point": 0, "line": 0, "polygon": 0, "text": 0})
            s[e.kind] += 1
        return stats
    finally:
        ds = None
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
