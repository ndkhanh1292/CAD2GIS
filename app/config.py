"""Doc/ghi quy tac phan nhom layer va he toa do."""
import copy
import fnmatch
import json
import os

from osgeo import osr

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES_DIR = os.path.join(APP_DIR, "rules")
DEFAULT_RULES = os.path.join(RULES_DIR, "dia_hinh.json")


def all_rules():
    import glob
    out = []
    for p in sorted(glob.glob(os.path.join(RULES_DIR, "*.json"))):
        try:
            out.append(Rules.load(p))
        except Exception:
            pass
    return out

KIND_SUFFIX = {"point": "Diem", "line": "Duong", "polygon": "Vung", "text": "Chu"}


class Rules:
    def __init__(self, data, path=None):
        self.data = data
        self.path = path
        self.classes = data.get("classes", [])
        self.by_name = {c["name"]: c for c in self.classes}
        self.default_class = data.get("default_class")
        self.overrides = dict(data.get("overrides", {}))
        self.skip = [p.upper() for p in data.get("skip_layers", [])]
        self.params = dict(data.get("params", {}))

    @classmethod
    def load(cls, path=None):
        path = path or DEFAULT_RULES
        with open(path, "r", encoding="utf-8") as f:
            return cls(json.load(f), path)

    def save(self, path=None):
        path = path or self.path
        data = copy.deepcopy(self.data)
        data["overrides"] = self.overrides
        data["params"] = self.params
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        self.path = path

    def classify(self, layer):
        """Tra ve ten nhom cho layer CAD, hoac None neu bo qua."""
        if layer in self.overrides:
            v = self.overrides[layer]
            return v or None  # "" = bo qua
        up = (layer or "").upper()
        for p in self.skip:
            if fnmatch.fnmatchcase(up, p):
                return None
        for c in self.classes:
            for p in c.get("layers", []):
                if fnmatch.fnmatchcase(up, p.upper()):
                    return c["name"]
        return self.default_class

    def match(self, layer):
        """Nhom khop ro rang (khong tinh nhom mac dinh), None neu khong khop."""
        if layer in self.overrides:
            return self.overrides[layer] or None
        up = (layer or "").upper()
        if any(fnmatch.fnmatchcase(up, p) for p in self.skip):
            return None
        for c in self.classes:
            if any(fnmatch.fnmatchcase(up, p.upper()) for p in c.get("layers", [])):
                return c["name"]
        return None

    def score(self, layers):
        """Muc do phu hop voi danh sach layer: nhom dia hinh (binh do, diem) tinh gap 3."""
        s = 0
        for lay in layers:
            m = self.match(lay)
            if m and m != self.default_class:
                s += 3 if self.by_name.get(m, {}).get("role") else 1
        return s

    @property
    def title(self):
        return self.data.get("_ten") or os.path.splitext(os.path.basename(self.path or ""))[0]

    def output_name(self, cls_name, kind):
        c = self.by_name.get(cls_name, {})
        return cls_name if c.get("geom") == kind else f"{cls_name}_{KIND_SUFFIX[kind]}"


# --- He toa do -------------------------------------------------------------
VN2000_TOWGS84 = ("-191.90441429,-39.30318279,-111.45032835,"
                  "-0.00928836,0.01975479,-0.00427372,0.252906278")

# Kinh tuyen truc cac tinh (Thong tu 973/2001/TT-TCDC) - danh sach rut gon
CENTRAL_MERIDIANS = [102.0, 103.0, 103.5, 104.0, 104.25, 104.5, 104.75, 105.0,
                     105.5, 105.75, 106.0, 106.25, 106.5, 107.0, 107.25, 107.5,
                     107.75, 108.0, 108.25, 108.5]


def build_srs(system, lon0=None, zone=3):
    """system:
    'vn2000'    : VN-2000 kieu MapInfo thong dung - datum 104 (ellipsoid WGS84, khong tham so
                  chuyen doi), giong 'CoordSys Earth Projection 8, 104, "m", KTT, 0, k, 500000, 0'.
                  Phai dung kieu nay khi chong len ban do MapInfo san co, neu khong MapInfo tu
                  chuyen datum va lop moi bi lech ~200 m.
    'vn2000_7p' : VN-2000 day du 7 tham so (TT 973/2001) - datum 9999 trong MapInfo.
    'none' | 'epsg:xxxx'."""
    if not system or system == "none":
        return None
    srs = osr.SpatialReference()
    srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    if system in ("vn2000", "vn2000_7p"):
        k = 0.9999 if int(zone) == 3 else 0.9996
        datum = "+datum=WGS84" if system == "vn2000" else f"+ellps=WGS84 +towgs84={VN2000_TOWGS84}"
        srs.ImportFromProj4(
            f"+proj=tmerc +lat_0=0 +lon_0={lon0} +k={k} +x_0=500000 +y_0=0 {datum} +units=m +no_defs")
        srs.SetProjCS(f"VN-2000 / KTT {lon0} mui {zone} do")
        return srs
    if system.lower().startswith("epsg:"):
        srs.ImportFromEPSG(int(system.split(":")[1]))
        return srs
    raise ValueError(f"He toa do khong hop le: {system}")
