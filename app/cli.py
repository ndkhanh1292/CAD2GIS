"""Chay bang dong lenh:  python -m app.cli ban_ve.dwg [...] -o thu_muc_ra --tab --dgn"""
import argparse
import glob
import os

from .config import Rules, all_rules
from .pipeline import Options, convert_many
from .reader import scan_layers


def main(argv=None):
    ap = argparse.ArgumentParser(description="Chuyen DWG/DXF dia hinh sang MapInfo TAB / DGN V7")
    ap.add_argument("inputs", nargs="+", help="file .dwg/.dxf hoac thu muc")
    ap.add_argument("-o", "--out", help="thu muc ket qua")
    ap.add_argument("--rules", help="file quy tac JSON (mac dinh: tu nhan loai ban ve)")
    ap.add_argument("--tab", action="store_true", help="xuat MapInfo TAB")
    ap.add_argument("--dgn", action="store_true", help="xuat DGN V7")
    ap.add_argument("--2d", dest="dgn2d", action="store_true", help="DGN 2D (mac dinh 3D)")
    ap.add_argument("--crs", default="vn2000",
                    help="vn2000 (MapInfo datum 104, mac dinh) | vn2000_7p (7 tham so) | none | epsg:xxxx")
    ap.add_argument("--ktt", type=float, default=105.75, help="kinh tuyen truc VN-2000")
    ap.add_argument("--mui", type=int, default=3, choices=[3, 6])
    ap.add_argument("--oda", help="duong dan ODAFileConverter.exe")
    ap.add_argument("--explode", action="store_true", help="pha block")
    ap.add_argument("--chu", default="cp1258", choices=["cp1258", "legacy"],
                    help="ma hoa chu: cp1258 (Unicode) | legacy (giu byte TCVN3/VNI)")
    ap.add_argument("--nguon", default="auto", choices=["auto", "unicode", "tcvn3"],
                    help="ma chu trong ban ve (mac dinh tu nhan)")
    ap.add_argument("--vung", help="'auto' = chi lay vung binh do; hoac xmin,ymin,xmax,ymax")
    ap.add_argument("--layer", action="append",
                    help="chi chuyen layer nay (lap lai nhieu lan, hoac ngan cach bang dau ;)")
    ap.add_argument("--giu-layer", dest="giu_layer", action="store_true",
                    help="moi layer CAD thanh mot lop TAB / level DGN (thay vi gom theo nhom)")
    ap.add_argument("--scan",action="store_true", help="chi liet ke layer va nhom")
    a = ap.parse_args(argv)

    files = []
    for p in a.inputs:
        if os.path.isdir(p):
            files += glob.glob(os.path.join(p, "*.dwg")) + glob.glob(os.path.join(p, "*.dxf"))
        else:
            files.append(p)
    rules = Rules.load(a.rules) if a.rules else "auto"

    if a.scan:
        for f in files:
            print(f"== {f}")
            stats = scan_layers(f, a.oda, a.explode)
            r = rules
            if r == "auto":
                r = max(all_rules(), key=lambda x: x.score(stats.keys()))
                print(f"  Loai ban ve: {r.title}")
            for lay, s in sorted(stats.items()):
                cnt = ", ".join(f"{k}={v}" for k, v in s.items() if v)
                print(f"  {lay:30s} -> {r.classify(lay) or '(bo qua)':15s} {cnt}")
        return

    if not a.out:
        ap.error("can -o/--out")
    if not (a.tab or a.dgn):
        a.tab = a.dgn = True
    clip = None
    if a.vung:
        clip = "auto" if a.vung.lower() == "auto" else tuple(float(v) for v in a.vung.split(","))
    opt = Options(out_dir=a.out, to_tab=a.tab, to_dgn=a.dgn, dgn_3d=not a.dgn2d,
                  crs=a.crs, lon0=a.ktt, zone=a.mui, oda_exe=a.oda, explode_blocks=a.explode,
                  text_mode=a.chu, src_text=a.nguon, clip=clip,
                  layers={s.strip() for v in a.layer for s in v.split(";") if s.strip()} if a.layer else None,
                  group_by="layer" if a.giu_layer else "class")
    convert_many(files, rules, opt)


if __name__ == "__main__":
    main()
