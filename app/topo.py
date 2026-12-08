"""Xu ly dia hinh: gan do cao cho duong binh do, diem do cao, diem khong che."""
import math
import re
from collections import Counter, defaultdict

from osgeo import ogr

# "25.6", "25,6m", "+25.6", "CĐ: 201.52", "H=12.3", "Cao độ 15"
_NUM = re.compile(r"^(?:(?:C[ĐD]|CAO\s*Đ[ỘO]|CAO\s*DO|H|Z)\s*[:=]?\s*)?[+]?(-?\d+(?:[.,]\d+)?)\s*(m)?$",
                  re.I)


def parse_number(s):
    if s is None:
        return None
    s = str(s).strip().replace("\\P", " ").strip()
    m = _NUM.match(s)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", "."))
    except ValueError:
        return None


def _const_z(g):
    """Do cao neu moi dinh cung mot Z khac 0, nguoc lai None."""
    if not g.Is3D():
        return None
    n = g.GetPointCount()
    if n == 0:
        if g.GetGeometryCount():
            return _const_z(g.GetGeometryRef(0))
        return None
    z0 = g.GetZ(0)
    if abs(z0) < 1e-9:
        return None
    for i in range(1, n):
        if abs(g.GetZ(i) - z0) > 1e-6:
            return None
    return z0


def set_z(g, z):
    g.Set3D(True)
    if g.GetPointCount():
        for i in range(g.GetPointCount()):
            x, y = g.GetX(i), g.GetY(i)
            g.SetPoint(i, x, y, z)
    for j in range(g.GetGeometryCount()):
        set_z(g.GetGeometryRef(j), z)


class EnvIndex:
    """Chi muc luoi theo khung bao, du dung cho vai chuc nghin doi tuong."""

    def __init__(self, items, cell=None):
        self.items = items  # list of (env(minx,maxx,miny,maxy), obj)
        if not items:
            self.cell = 1.0
            self.grid = {}
            return
        minx = min(e[0] for e, _ in items); maxx = max(e[1] for e, _ in items)
        miny = min(e[2] for e, _ in items); maxy = max(e[3] for e, _ in items)
        self.cell = cell or max((maxx - minx), (maxy - miny), 1.0) / 200.0
        self.grid = defaultdict(list)
        for idx, (e, _) in enumerate(items):
            for cx in range(int(math.floor(e[0] / self.cell)), int(math.floor(e[1] / self.cell)) + 1):
                for cy in range(int(math.floor(e[2] / self.cell)), int(math.floor(e[3] / self.cell)) + 1):
                    self.grid[(cx, cy)].append(idx)

    def query(self, x, y, r):
        seen = set()
        c = self.cell
        for cx in range(int(math.floor((x - r) / c)), int(math.floor((x + r) / c)) + 1):
            for cy in range(int(math.floor((y - r) / c)), int(math.floor((y + r) / c)) + 1):
                for idx in self.grid.get((cx, cy), ()):
                    if idx in seen:
                        continue
                    seen.add(idx)
                    e, obj = self.items[idx]
                    if e[0] - r <= x <= e[1] + r and e[2] - r <= y <= e[3] + r:
                        yield obj


def _nearest(index, pt, r):
    best, bd = None, r
    for obj in index.query(pt.GetX(), pt.GetY(), r):
        d = obj.geom.Distance(pt)
        if d <= bd:
            best, bd = obj, d
    return best


def _pt2d(g):
    p = ogr.Geometry(ogr.wkbPoint)
    p.AddPoint_2D(g.GetX(), g.GetY())
    return p


def process_contours(lines, texts, params, log=print):
    interval = float(params.get("contour_interval") or 0)
    major = float(params.get("major_interval") or 0)
    radius = float(params.get("contour_label_radius") or 5)
    apply_z = params.get("apply_elevation_to_z", True)

    labels = [(t, parse_number(t.text)) for t in texts]
    labels = [(t, v) for t, v in labels if v is not None]
    # Gan moi nhan so cho duong binh do gan nhat
    flat = []
    for ln in lines:
        g2 = ln.geom.Clone(); g2.FlattenTo2D()
        ln._g2 = g2
        flat.append((g2.GetEnvelope(), ln))
    idx = EnvIndex(flat)
    votes = defaultdict(list)
    for t, v in labels:
        pt = _pt2d(t.geom)
        best, bd = None, radius
        match, md = None, radius
        for ln in idx.query(pt.GetX(), pt.GetY(), radius):
            d = ln._g2.Distance(pt)
            if d <= bd:
                best, bd = ln, d
            z = _const_z(ln.geom)
            if z is not None and abs(z - v) < 1e-3 and d <= md:
                match, md = ln, d
        # Uu tien duong co Z dung bang nhan (nhan thuong dat lech sang duong ben canh)
        target = match or best
        if target is not None:
            votes[id(target)].append(v)

    stats = Counter()
    for ln in lines:
        z = _const_z(ln.geom)
        src, note = None, []
        lv = votes.get(id(ln), [])
        if z is not None:
            src = "Z"
            if lv and any(abs(v - z) > 1e-3 for v in lv):
                note.append("Nhan khac Z")
        elif lv:
            c = Counter(round(v, 3) for v in lv)
            z, _ = c.most_common(1)[0]
            src = "Nhan"
            if len(c) > 1:
                note.append("Nhan mau thuan")
        if z is None:
            note.append("Thieu do cao")
            stats["thieu"] += 1
        else:
            stats[src] += 1
            if interval > 0 and abs(z / interval - round(z / interval)) > 1e-4:
                note.append("Khong chan khoang cao deu")
            if apply_z and src != "Z":
                set_z(ln.geom, z)
        loai = None
        if z is not None and major > 0:
            loai = "Cai" if abs(z / major - round(z / major)) < 1e-4 else "Con"
        if note:
            stats["canh_bao"] += 1
        ln.attrs.update({"CaoDo": z, "NguonCao": src, "Loai": loai,
                         "KiemTra": "; ".join(note) or None})
        del ln._g2
    log(f"    Binh do: {len(lines)} duong | do cao tu Z: {stats['Z']}, tu nhan: {stats['Nhan']}, "
        f"thieu: {stats['thieu']}, canh bao: {stats['canh_bao']}")
    return lines


def _nearest_text(index, pt, r, used=None):
    best, bd = None, r
    for t in index.query(pt.GetX(), pt.GetY(), r):
        if used is not None and id(t) in used:
            continue
        d = t.geom.Distance(pt)
        if d <= bd:
            best, bd = t, d
    return best


def process_points(points, texts, params, role, log=print, name_texts=(), code_texts=()):
    """Diem do cao / diem khong che: lay do cao tu Z, thuoc tinh block, hoac ghi chu gan nhat.
    name_texts / code_texts: chu tren cac layer ten diem / ma diem (co the la so)."""
    radius = float(params.get("spot_label_radius") or 3)
    special = {id(t) for t in name_texts} | {id(t) for t in code_texts}
    texts = [t for t in texts if id(t) not in special]
    tidx = EnvIndex([(t.geom.GetEnvelope(), t) for t in texts], cell=max(radius, 1.0))
    nidx = EnvIndex([(t.geom.GetEnvelope(), t) for t in name_texts], cell=max(radius, 1.0))
    cidx = EnvIndex([(t.geom.GetEnvelope(), t) for t in code_texts], cell=max(radius, 1.0))
    used, used_n, used_c = set(), set(), set()
    stats = Counter()
    for p in points:
        pt = _pt2d(p.geom)
        nt = _nearest_text(nidx, pt, radius, used_n) if name_texts else None
        ct = _nearest_text(cidx, pt, radius, used_c) if code_texts else None
        if nt is not None:
            used_n.add(id(nt))
        if ct is not None:
            used_c.add(id(ct))
            p.attrs["Ma"] = ct.text
        z, src = _const_z(p.geom), "Z"
        if z is None:
            for a in p.block_attrs:
                parts = str(a).split(" ", 1)
                v = parse_number(parts[-1]) if parts else None
                if v is not None:
                    z, src = v, "Block"
                    break
        name = None
        best_num, best_txt, dn, dt = None, None, radius, radius
        for t in tidx.query(pt.GetX(), pt.GetY(), radius):
            d = t.geom.Distance(pt)
            if parse_number(t.text) is not None:
                if d <= dn and id(t) not in used:
                    best_num, dn = t, d
            elif d <= dt:
                best_txt, dt = t, d
        if z is None and best_num is not None:
            z, src = parse_number(best_num.text), "Nhan"
        if best_num is not None:
            used.add(id(best_num))
        if nt is not None:
            name = nt.text
        elif best_txt is not None:
            name = best_txt.text
        if z is None:
            src = None
            stats["thieu"] += 1
        else:
            stats[src] += 1
            if params.get("apply_elevation_to_z", True):
                set_z(p.geom, z)
        p.attrs.update({"CaoDo": z, "NguonCao": src, "Ten": name, "Block": p.block})
        p.attrs.setdefault("Ma", None)

    # Ghi chu so dung mot minh (khong co diem) -> tao diem do cao
    new_pts = []
    if role == "spot" and params.get("text_as_spot_height", True):
        for t in texts:
            v = parse_number(t.text)
            if v is None or id(t) in used:
                continue
            g = ogr.Geometry(ogr.wkbPoint25D)
            g.AddPoint(t.geom.GetX(), t.geom.GetY(), v)
            from .reader import Entity
            e = Entity(layer=t.layer, kind="point", geom=g, handle=t.handle, cls=t.cls)
            e.attrs.update({"CaoDo": v, "NguonCao": "Chu", "Ten": None, "Block": None, "Ma": None})
            new_pts.append(e)
        stats["tu_chu"] = len(new_pts)
    log(f"    {'Diem do cao' if role == 'spot' else 'Diem khong che'}: {len(points)} diem | "
        f"Z: {stats['Z']}, block: {stats['Block']}, nhan: {stats['Nhan']}, thieu: {stats['thieu']}"
        + (f", tao tu ghi chu: {stats['tu_chu']}" if role == "spot" else ""))
    return new_pts
