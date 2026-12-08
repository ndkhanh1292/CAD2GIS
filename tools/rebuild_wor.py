"""Tao lai file .WOR cho cac ket qua da chuyen (khong can chuyen lai ban ve).
Dung:  python tools\\rebuild_wor.py <thu muc ket qua>"""
import glob
import os
import sys

from osgeo import ogr

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import writer  # noqa: E402

out = sys.argv[1]
for tab_dir in sorted(glob.glob(os.path.join(out, "*_TAB"))):
    base = os.path.basename(tab_dir)[:-4]
    written = []
    for tab in sorted(glob.glob(os.path.join(tab_dir, "*.tab"))):
        name = os.path.splitext(os.path.basename(tab))[0]
        if name.endswith("_Chu") or name == "GhiChu":
            kind = "text"
        else:
            ds = ogr.Open(tab)
            f = ds.GetLayer(0).GetNextFeature()
            gt = ogr.GT_Flatten(f.GetGeometryRef().GetGeometryType()) if f and f.GetGeometryRef() else 0
            kind = {ogr.wkbPoint: "point", ogr.wkbLineString: "line", ogr.wkbMultiLineString: "line"}.get(gt, "polygon")
            ds = None
        written.append((name, 0, kind))
    with open(os.path.join(tab_dir, os.listdir(tab_dir)[0]), "rb"):
        pass
    cs = "WindowsVietnamese"
    writer.write_wor(written, tab_dir, os.path.join(out, base + ".WOR"), cs)
