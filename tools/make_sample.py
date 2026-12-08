"""Tao ban ve dia hinh mau (DXF) de chay thu."""
import math
import os
import sys

from osgeo import ogr

out = sys.argv[1] if len(sys.argv) > 1 else "mau_dia_hinh.dxf"
if os.path.exists(out):
    os.remove(out)
ds = ogr.GetDriverByName("DXF").CreateDataSource(out)
lyr = ds.CreateLayer("entities")
X0, Y0 = 585000.0, 2325000.0  # toa do VN-2000 vung Ha Noi


def add(layer, wkt, style=None, text=None):
    f = ogr.Feature(lyr.GetLayerDefn())
    f.SetField("Layer", layer)
    if style:
        f.SetStyleString(style)
    if text is not None:
        f.SetField("Text", text)
    f.SetGeometry(ogr.CreateGeometryFromWkt(wkt))
    lyr.CreateFeature(f)


# Duong binh do: dong tron dong tam quanh dinh doi, 150 dinh/duong
for k, h in enumerate(range(10, 31)):
    r = 400 - (h - 10) * 18
    pts = [(X0 + r * math.cos(t / 150 * 2 * math.pi) * 1.3,
            Y0 + r * math.sin(t / 150 * 2 * math.pi)) for t in range(151)]
    lay = "BINHDO_CAI" if h % 5 == 0 else "BINHDO_CON"
    if h % 3 == 0:  # mot so duong khong co Z -> lay do cao tu nhan
        wkt = "LINESTRING (" + ",".join(f"{x} {y}" for x, y in pts) + ")"
        lx, ly = pts[40]
        add("BINHDO_GHICHU", f"POINT ({lx + 0.5} {ly + 0.5})",
            f'LABEL(f:"Arial",t:"{h}",s:2g,a:15,c:#ff00ff)', text=str(h))
    else:
        wkt = "LINESTRING Z (" + ",".join(f"{x} {y} {h}" for x, y in pts) + ")"
    add(lay, wkt, "PEN(c:#a0522d,w:0.3mm)")

# Diem do cao: diem + ghi chu, va ghi chu khong co diem
for i in range(12):
    x, y = X0 - 450 + i * 70, Y0 - 380 + (i % 4) * 40
    h = 9.0 + i * 0.37
    if i % 3:
        add("DIEM_DO_CAO", f"POINT Z ({x} {y} 0)")
    add("DIEM_DO_CAO", f"POINT ({x + 1.2} {y + 0.8})", f'LABEL(t:"{h:.2f}",s:1.5g)', text=f"{h:.2f}")

# Diem khong che
add("DIEM_KHONG_CHE", f"POINT Z ({X0 + 600} {Y0 + 300} 12.345)")
add("DIEM_KHONG_CHE", f"POINT ({X0 + 602} {Y0 + 302})", 'LABEL(t:"GPS-01",s:2g)', text="GPS-01")

# Giao thong, thuy he, nha, ghi chu
add("GIAO_THONG", f"LINESTRING ({X0 - 700} {Y0 - 500}, {X0} {Y0 - 450}, {X0 + 700} {Y0 - 520})", "PEN(c:#ff0000,w:0.5mm)")
add("SONG_SUOI", f"LINESTRING ({X0 - 700} {Y0 + 500}, {X0 - 200} {Y0 + 420}, {X0 + 700} {Y0 + 480})", "PEN(c:#0000ff)")
for j in range(5):
    x, y = X0 + 500 + j * 25, Y0 - 300
    add("NHA", f"LINESTRING ({x} {y}, {x + 15} {y}, {x + 15} {y + 12}, {x} {y + 12}, {x} {y})")
add("GHI_CHU", f"POINT ({X0 - 100} {Y0 + 460})", 'LABEL(t:"Sông Đáy",s:5g,a:-5)', text="Sông Đáy")
add("Defpoints", f"POINT ({X0} {Y0})")
add("LAYER_LA", f"LINESTRING ({X0} {Y0}, {X0 + 10} {Y0 + 10})")
ds = None
print("Da tao", out)
