"""Quy trinh chuyen doi: doc -> phan nhom -> xu ly dia hinh -> xuat."""
import fnmatch
import os
import shutil
from collections import Counter, defaultdict
from dataclasses import dataclass

from osgeo import ogr

from . import reader, textenc, topo, writer
from .config import Rules, all_rules, build_srs


@dataclass
class Options:
    out_dir: str
    to_tab: bool = True
    to_dgn: bool = True
    dgn_3d: bool = True
    crs: str = "vn2000"          # vn2000 (datum 104) | vn2000_7p | none | epsg:xxxx
    lon0: float = 105.75
    zone: int = 3
    oda_exe: str = None
    explode_blocks: bool = False
    dxf_encoding: str = None     # vd: CP1258; de trong = theo ban ve
    text_mode: str = "cp1258"    # cp1258 | legacy (xem textenc.py)
    src_text: str = "auto"       # chu trong ban ve: auto | unicode | tcvn3
    clip: object = None          # None | "auto" (theo vung binh do) | (xmin, ymin, xmax, ymax)
    layers: object = None        # None = moi layer; set ten layer CAD = chi chuyen cac layer nay
    group_by: str = "class"      # class = gom theo nhom; layer = moi layer CAD mot lop/level


def ascii_name(s, maxlen=40):
    """Ten file/lop an toan cho MapInfo 32-bit (khong dau, khong ky tu dac biet)."""
    import re
    import unicodedata
    t = unicodedata.normalize("NFKD", (s or "").replace("đ", "d").replace("Đ", "D"))
    t = re.sub(r"[^A-Za-z0-9]+", "_", t.encode("ascii", "ignore").decode()).strip("_")
    if not t:
        t = "Layer"
    if t[0].isdigit():
        t = "L_" + t
    return t[:maxlen]


def _layer_group_names(by_cls):
    """Ten lop dau ra cho kieu 'giu nguyen layer CAD': {(layer, kind): ten}."""
    from .config import KIND_SUFFIX
    kinds = defaultdict(set)
    for items in by_cls.values():
        for e in items:
            kinds[e.layer].add(e.kind)
    names, used = {}, set()
    for layer in sorted(kinds, key=str.upper):
        base = ascii_name(layer)
        b, i = base, 2
        while b.upper() in used:
            b, i = f"{base}_{i}", i + 1
        used.add(b.upper())
        for k in kinds[layer]:
            names[(layer, k)] = b if len(kinds[layer]) == 1 else f"{b}_{KIND_SUFFIX[k]}"
    return names


def _center(e):
    x0, x1, y0, y1 = e.geom.GetEnvelope()
    return (x0 + x1) / 2, (y0 + y1) / 2


def _clusters(envs, gap):
    """Gom cac khung bao (x0, x1, y0, y1) thanh cum: hai khung cach nhau < gap thi chung cum."""
    cl = []  # [x0, x1, y0, y1, so_luong]
    for x0, x1, y0, y1 in envs:
        cur = [x0, x1, y0, y1, 1]
        merged = True
        while merged:
            merged = False
            for c in cl:
                if (c[0] - gap <= cur[1] and cur[0] <= c[1] + gap and
                        c[2] - gap <= cur[3] and cur[2] <= c[3] + gap):
                    cur = [min(c[0], cur[0]), max(c[1], cur[1]), min(c[2], cur[2]),
                           max(c[3], cur[3]), c[4] + cur[4]]
                    cl.remove(c)
                    merged = True
                    break
        cl.append(cur)
    return sorted(cl, key=lambda c: -c[4])


def _auto_clip(ents, rules, margin, log=print):
    """Vung binh do = cum duong binh do lon nhat (uu tien duong co Z).
    Ban ve tuyen thuong co ca trac doc/trac ngang ve gan do; lay khung bao chung se sai."""
    lines = [e for e in ents if e.kind == "line"
             and rules.by_name.get(e.cls, {}).get("role") == "contour"]
    with_z = [e for e in lines if topo._const_z(e.geom) is not None]
    use = with_z or lines
    if not use:
        return None
    cl = _clusters([e.geom.GetEnvelope() for e in use], gap=max(4 * margin, 200.0))
    x0, x1, y0, y1, n = cl[0]
    if len(cl) > 1:
        log(f"  Co {len(cl)} cum duong binh do; chon cum lon nhat ({n}/{len(use)} duong)")
    return x0 - margin, y0 - margin, x1 + margin, y1 + margin


def _match_any(layer, patterns):
    up = (layer or "").upper()
    return any(fnmatch.fnmatchcase(up, p.upper()) for p in patterns)


def _close_lines(ents):
    """Duong khep kin -> vung (cho nhom kieu vung)."""
    out = []
    for e in ents:
        g = e.geom
        if e.kind == "line" and g.GetPointCount() >= 4:
            x0, y0 = g.GetX(0), g.GetY(0)
            x1, y1 = g.GetX(g.GetPointCount() - 1), g.GetY(g.GetPointCount() - 1)
            if abs(x0 - x1) < 1e-6 and abs(y0 - y1) < 1e-6:
                ring = ogr.Geometry(ogr.wkbLinearRing)
                for i in range(g.GetPointCount()):
                    ring.AddPoint(g.GetX(i), g.GetY(i), g.GetZ(i))
                poly = ogr.Geometry(ogr.wkbPolygon)
                poly.AddGeometry(ring)
                e.geom, e.kind = poly, "polygon"
        out.append(e)
    return out


def convert_file(path, rules: Rules, opt: Options, log=print):
    warnings = []
    _log = log

    def log(s):  # ghi lai cac canh bao ("!") de bao cho nguoi dung sau khi chuyen xong
        if s.lstrip().startswith("!"):
            warnings.append(s.strip().lstrip("! ").strip())
        _log(s)

    log(f"Dang xu ly: {os.path.basename(path)}")
    ds, tmp = reader.open_cad(path, opt.oda_exe, opt.explode_blocks, opt.dxf_encoding, log)
    try:
        ents = reader.read_entities(ds)
    finally:
        ds = None
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    log(f"  Doc duoc {len(ents)} doi tuong")
    if opt.layers is not None:
        n_all, n_lay = len(ents), len({e.layer for e in ents})
        ents = [e for e in ents if e.layer in opt.layers]
        n_sel = len({e.layer for e in ents})
        log(f"  Chi chuyen layer da chon: {n_sel}/{n_lay} layer, {len(ents)}/{n_all} doi tuong")
        if not ents:
            raise RuntimeError("Ban ve khong co layer nao trong danh sach da chon.")

    # 0. Chu TCVN3 -> Unicode
    src = opt.src_text
    if src == "auto":
        src = textenc.detect_source([e.text for e in ents if e.text])
        log(f"  Ma chu trong ban ve: {'TCVN3 (.VnTime)' if src == 'tcvn3' else 'Unicode'}")
    if src == "tcvn3":
        n = 0
        for e in ents:
            if e.text and textenc.is_tcvn3(e.text):
                e.text = textenc.tcvn3_to_unicode(e.text); n += 1
            e.block_attrs = [textenc.tcvn3_to_unicode(a) if textenc.is_tcvn3(a) else a
                             for a in e.block_attrs]
        log(f"  Chuyen {n} chuoi TCVN3 sang Unicode")

    # 0b. Tu nhan loai ban ve (chon bo quy tac khop nhieu layer nhat)
    if rules is None or rules == "auto":
        layers = sorted({e.layer for e in ents})
        cands = [(r.score(layers), r) for r in all_rules()]
        cands.sort(key=lambda t: -t[0])
        rules = cands[0][1]
        log("  Loai ban ve: " + rules.title + "  (diem khop: "
            + ", ".join(f"{r.title}={s}" for s, r in cands) + ")")

    # 1. Phan nhom
    by_cls = defaultdict(list)
    skipped = 0
    for e in ents:
        e.cls = rules.classify(e.layer)
        if e.cls is None:
            skipped += 1
            continue
        if e.cls not in rules.by_name:
            log(f"  Nhom '{e.cls}' cua layer '{e.layer}' khong co trong quy tac -> {rules.default_class}")
            e.cls = rules.default_class
            if e.cls is None:
                skipped += 1
                continue
        by_cls[e.cls].append(e)
    if skipped:
        log(f"  Bo qua {skipped} doi tuong (layer khong xuat)")

    # 1b. Loc theo vung (bo trac doc, trac ngang, bang bieu nam ngoai binh do)
    p = rules.params
    bbox = opt.clip
    if bbox == "auto":
        allc = [e for items in by_cls.values() for e in items]
        bbox = _auto_clip(allc, rules, float(p.get("clip_margin", 50)), log)
        if bbox is None:
            log("  ! Khong co duong binh do de tu xac dinh vung -> lay toan bo")
    if bbox:
        x0, y0, x1, y1 = bbox
        removed = 0
        for cname in list(by_cls):
            keep = []
            for e in by_cls[cname]:
                cx, cy = _center(e)
                if x0 <= cx <= x1 and y0 <= cy <= y1:
                    keep.append(e)
                else:
                    removed += 1
            if keep:
                by_cls[cname] = keep
            else:
                del by_cls[cname]
        log(f"  Vung lay du lieu X {x0:.1f}..{x1:.1f}, Y {y0:.1f}..{y1:.1f}: bo {removed} doi tuong ngoai vung")

    # 1c. Kiem tra toa do co nam trong mien VN-2000 cua Viet Nam khong
    kept = [e for items in by_cls.values() for e in items]
    if kept and opt.crs in ("vn2000", "vn2000_7p"):
        cx = sorted(_center(e)[0] for e in kept)[len(kept) // 2]
        cy = sorted(_center(e)[1] for e in kept)[len(kept) // 2]
        if not (100000 < cx < 900000 and 900000 < cy < 2700000):
            log(f"  ! Ban ve khong o toa do VN-2000 (diem giua X={cx:.0f}, Y={cy:.0f}) -> ket qua se "
                f"KHONG chong khop ban do. Can nan chinh ban ve ve toa do that trong CAD truoc.")

    # 2. Xu ly theo vai tro
    all_texts = [e for items in by_cls.values() for e in items if e.kind == "text"]
    for cname, items in by_cls.items():
        c = rules.by_name[cname]
        if c.get("geom") == "polygon":
            items[:] = _close_lines(items)
        role = c.get("role")
        texts = [e for e in items if e.kind == "text"]
        if role == "contour":
            topo.process_contours([e for e in items if e.kind == "line"], texts, p, log)
        elif role in ("spot", "control"):
            names = [t for t in all_texts if _match_any(t.layer, c.get("name_layers", []))]
            codes = [t for t in all_texts if _match_any(t.layer, c.get("code_layers", []))]
            pc = dict(p)
            if c.get("label_radius"):
                pc["spot_label_radius"] = c["label_radius"]
            items.extend(topo.process_points([e for e in items if e.kind == "point"], texts, pc, role,
                                             log, names, codes))

    # 3. Gom theo lop xuat
    groups = defaultdict(list)
    level_map = None
    if opt.group_by == "layer":
        lnames = _layer_group_names(by_cls)
        for items in by_cls.values():
            for e in items:
                groups[(lnames[(e.layer, e.kind)], e.kind)].append(e)
        # DGN V7 chi co level 1..63: moi layer CAD mot level theo thu tu ten
        layers = sorted({e.layer for items in by_cls.values() for e in items}, key=str.upper)
        level_map = {lay: (i % 63) + 1 for i, lay in enumerate(layers)}
        if len(layers) > 63:
            log(f"  ! Co {len(layers)} layer nhung DGN V7 chi co 63 level: mot so layer dung chung level")
    else:
        for cname, items in by_cls.items():
            for e in items:
                groups[(rules.output_name(cname, e.kind), e.kind)].append(e)
    summary = Counter({name: len(v) for (name, _), v in groups.items()})
    for name, n in sorted(summary.items()):
        log(f"    - {name}: {n}")

    # 4. Xuat
    srs = build_srs(opt.crs, opt.lon0, opt.zone)
    base = os.path.splitext(os.path.basename(path))[0]
    res = {"summary": summary, "rules": rules.title, "tab_dir": None, "wor": None, "dgn": None,
           "warnings": warnings}
    if opt.to_tab:
        tab_dir = os.path.join(opt.out_dir, base + "_TAB")
        written = writer.write_tab(groups, tab_dir, srs, opt.text_mode, log)
        wor = os.path.join(opt.out_dir, base + ".WOR")
        writer.write_wor(written, tab_dir, wor, textenc.charset(opt.text_mode), log)
        res.update(tab_dir=tab_dir, wor=wor)
    if opt.to_dgn:
        dgn = os.path.join(opt.out_dir, base + ".dgn")
        writer.write_dgn(groups, dgn, rules, opt.dgn_3d, opt.text_mode, log, level_map=level_map)
        res["dgn"] = dgn
        if level_map:  # bang tra level DGN <-> layer CAD
            import csv
            with open(os.path.splitext(dgn)[0] + "_levels.csv", "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                w.writerow(["Level", "Layer CAD"])
                for lay, lv in sorted(level_map.items(), key=lambda t: t[1]):
                    w.writerow([lv, lay])
    log("  Xong.\n")
    return res


def convert_many(paths, rules, opt, log=print, progress=None, should_stop=None):
    """Chuyen nhieu ban ve; ghi nhat ky vao <thu muc ket qua>/nhat_ky/."""
    import datetime
    os.makedirs(os.path.join(opt.out_dir, "nhat_ky"), exist_ok=True)
    log_path = os.path.join(opt.out_dir, "nhat_ky",
                            datetime.datetime.now().strftime("CAD2GIS_%Y%m%d_%H%M%S.txt"))
    fh = open(log_path, "w", encoding="utf-8")

    def tee(s):
        fh.write(s + "\n"); fh.flush()
        log(s)

    tee(f"CAD2GIS - {datetime.datetime.now():%d/%m/%Y %H:%M}  | he toa do: {opt.crs} "
        f"KTT {opt.lon0} mui {opt.zone}")
    results = {}
    try:
        for i, pth in enumerate(paths):
            if should_stop and should_stop():
                tee("Da dung theo yeu cau.")
                break
            try:
                results[pth] = convert_file(pth, rules, opt, tee)
            except Exception as ex:  # tiep tuc file khac
                tee(f"  LOI: {ex}\n")
                results[pth] = None
            if progress:
                progress(i + 1, len(paths))
        tee(f"Nhat ky: {log_path}")
    finally:
        fh.close()
    return results
