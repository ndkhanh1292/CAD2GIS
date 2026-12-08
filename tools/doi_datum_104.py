"""Doi khai bao he toa do cua file TAB sang VN-2000 kieu MapInfo datum 104
(Earth Projection 8, 104, "m", KTT, 0, k, 500000, 0) MA KHONG DOI so toa do.

Dung cho file TAB khai bao VN-2000 7 tham so (datum 9999): khi chong len ban do datum 104,
MapInfo tu chuyen datum va lop bi lech ~200 m. File goc KHONG bi sua; ban sao ghi vao -o.

  python tools\\doi_datum_104.py file1.tab [file2.tab ...] -o thu_muc_ra
"""
import argparse
import os

from osgeo import gdal, ogr, osr

gdal.UseExceptions()
ENC = {"WindowsLatin1": "CP1252", "WindowsLatin2": "CP1250", "Neutral": "", "WindowsVietnamese": ""}


def charset_of(tab):
    with open(tab, "rb") as f:
        for line in f.read(4000).split(b"\n"):
            if line.lower().startswith(b"!charset"):
                return line.split()[1].decode("ascii", "replace")
    return "Neutral"


def target_srs(src):
    lon0 = src.GetProjParm(osr.SRS_PP_CENTRAL_MERIDIAN, 105.0)
    k = src.GetProjParm(osr.SRS_PP_SCALE_FACTOR, 0.9999)
    s = osr.SpatialReference()
    s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    s.ImportFromProj4(f"+proj=tmerc +lat_0=0 +lon_0={lon0} +k={k} +x_0=500000 +y_0=0 "
                      f"+datum=WGS84 +units=m +no_defs")
    return s


def convert(tab, out_dir):
    ds = ogr.Open(tab)
    lyr = ds.GetLayer(0)
    src = lyr.GetSpatialRef()
    if src is None or not src.IsProjected():
        print(f"BO QUA {tab}: khong co he toa do chieu")
        return
    dst = target_srs(src)
    cs = charset_of(tab)
    e = lyr.GetExtent()
    n_in = lyr.GetFeatureCount()
    ds = None
    out = os.path.join(out_dir, os.path.basename(tab))
    os.makedirs(out_dir, exist_ok=True)
    for ext in (".tab", ".dat", ".map", ".id", ".ind"):
        for p in (os.path.splitext(out)[0] + ext, os.path.splitext(out)[0] + ext.upper()):
            if os.path.exists(p):
                os.remove(p)
    lco = [f"BOUNDS={e[0] - 1000:.0f},{e[2] - 1000:.0f},{e[1] + 1000:.0f},{e[3] + 1000:.0f}"]
    if ENC.get(cs):
        lco.append("ENCODING=" + ENC[cs])
    r = gdal.VectorTranslate(out, tab, format="MapInfo File", dstSRS=dst, reproject=False,
                             layerCreationOptions=lco)
    n_out = r.GetLayer(0).GetFeatureCount()
    r = None
    if cs == "WindowsVietnamese":  # GDAL chep nguyen byte -> ghi lai ten charset
        with open(out, "rb") as f:
            h = f.read()
        h = h.replace(b"!charset Neutral", b"!charset WindowsVietnamese").replace(
            b'Charset "Neutral"', b'Charset "WindowsVietnamese"')
        with open(out, "wb") as f:
            f.write(h)
    chk = ogr.Open(out)
    e2 = chk.GetLayer(0).GetExtent()
    mi = chk.GetLayer(0).GetSpatialRef().ExportToMICoordSys()
    chk = None
    same = all(abs(a - b) < 0.01 for a, b in zip(e, e2))
    print(f"{os.path.basename(tab)}: {n_out}/{n_in} doi tuong, toa do giu nguyen: {same}\n   -> {out}\n   {mi}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tabs", nargs="+")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    for t in a.tabs:
        convert(t, a.out)
