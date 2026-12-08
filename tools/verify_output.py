"""Doc lai ket qua de kiem tra: so doi tuong, toa do, do cao, chu tieng Viet."""
import glob
import os
import sys

from osgeo import gdal, ogr

gdal.UseExceptions()
gdal.SetConfigOption("MITAB_BOUNDS_FILE", None)
out = sys.argv[1]
base = sys.argv[2]

print("== MapInfo TAB")
for tab in sorted(glob.glob(os.path.join(out, base + "_TAB", "*.tab"))):
    with open(tab, "rb") as f:
        cs = [l for l in f.read().split(b"\n") if b"harset" in l]
    ds = gdal.OpenEx(tab, gdal.OF_VECTOR, open_options=["ENCODING="])
    lyr = ds.GetLayer(0)
    f = lyr.GetNextFeature()
    ext = lyr.GetExtent()
    srs = lyr.GetSpatialRef()
    print(f"{os.path.basename(tab):24s} n={lyr.GetFeatureCount():3d} geom={ogr.GeometryTypeToName(lyr.GetGeomType()):12s}"
          f" x={ext[0]:.2f}..{ext[1]:.2f} y={ext[2]:.2f}..{ext[3]:.2f} {cs[0].decode().strip()}"
          f" srs={'co' if srs else 'khong'}")
    if f and ("Chu" in tab or "GhiChu" in tab):
        print("    style:", f.GetStyleString().encode("utf-8", "surrogateescape").decode("cp1258"))
    if "DuongBinhDo.tab" in tab:
        for ft in lyr:
            pass
        lyr.ResetReading()
        vals = sorted({(ft.GetField("CaoDo"), ft.GetField("Loai"), ft.GetField("NguonCao")) for ft in lyr})
        print("    CaoDo/Loai/Nguon:", vals[:6], "...", len(vals))
    if "DiemDoCao.tab" in tab:
        lyr.ResetReading()
        print("    ", [(round(ft.GetField("CaoDo"), 2), ft.GetField("NguonCao")) for ft in lyr][:12])

print("\n== Byte cua chu 'Song Day' trong GhiChu.dat")
with open(os.path.join(out, base + "_TAB", "GhiChu.dat"), "rb") as f:
    d = f.read()
i = d.find(b"S")
while i >= 0 and not d[i:i + 2] == b"S\xf4":
    i = d.find(b"S", i + 1)
print("   ", d[i:i + 12], "->", d[i:i + 12].split(b"\x00")[0].split(b"  ")[0].decode("cp1258"))
with open(os.path.join(out, base + "_TAB", "GhiChu.map"), "rb") as f:
    m = f.read()
print("    .map chua chu CP1258:", "Sông Đáy".encode("cp1258") in m or
      __import__("unicodedata").normalize("NFC", "Sông Đáy") in m.decode("cp1258", "replace"))

print("\n== DGN")
ds = ogr.Open(os.path.join(out, base + ".dgn"))
lyr = ds.GetLayer(0)
from collections import Counter
lv = Counter(); zs = set(); texts = []
x0 = y0 = 1e18; x1 = y1 = -1e18
for ft in lyr:
    lv[(ft.GetField("Level"), ft.GetField("Type"))] += 1
    g = ft.GetGeometryRef()
    if g:
        e = g.GetEnvelope(); x0 = min(x0, e[0]); x1 = max(x1, e[1]); y0 = min(y0, e[2]); y1 = max(y1, e[3])
        if ft.GetField("Level") in (3, 4) and ft.GetField("Type") in (4, 12):
            while g.GetGeometryCount() and not g.GetPointCount():
                g = g.GetGeometryRef(0)
            zs.add(round(g.GetZ(0), 2))
    if ft.GetField("Type") == 17:
        texts.append(ft.GetField("Text"))
print("   level/type:", dict(sorted(lv.items())))
print(f"   extent x={x0:.3f}..{x1:.3f} y={y0:.3f}..{y1:.3f}")
print("   Z binh do:", sorted(zs))
print("   chu:", [t.encode("utf-8", "surrogateescape").decode("cp1258") for t in texts[-3:]])
raw = open(os.path.join(out, base + ".dgn"), "rb").read()
print("   'Song Day' CP1258 trong DGN:", "Sông Đáy".encode("cp1258") in raw)
