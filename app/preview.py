"""Khung xem truoc ban ve: moi layer CAD mot QGraphicsPathItem.
Mac dinh chi hien cac layer da chon va tu phong toi chung; layer dang bam to do
(ke ca khi chua chon, de nguoi dung biet layer do nam o dau)."""
import math

from osgeo import ogr
from PyQt5.QtCore import QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QBrush, QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import QGraphicsItem, QGraphicsPathItem, QGraphicsScene, QGraphicsView

from . import textenc

COL_ON = QColor("#1f3b57")
COL_OFF = QColor("#c9ced3")
COL_HI = QColor("#e02020")


def _add_line(path, g):
    n = g.GetPointCount()
    if n == 0:
        return
    path.moveTo(g.GetX(0), -g.GetY(0))  # truc Y cua man hinh huong xuong -> doi dau
    for i in range(1, n):
        path.lineTo(g.GetX(i), -g.GetY(i))


import re  # noqa: E402

# Vi tri neo chu trong kieu LABEL cua OGR: 1-3 day, 4-6 giua, 7-9 dinh, 10-12 duong chan chu;
# trong moi nhom: trai / giua / phai
_RE_ANCHOR = re.compile(r"LABEL\([^)]*?[,(]p:(\d+)")


def _display_text(s, tcvn3):
    s = " ".join((s or "").replace("\\P", " ").split())
    if tcvn3 and textenc.is_tcvn3(s):
        s = textenc.tcvn3_to_unicode(s)
    return s


def build_preview(ents, src_text="auto"):
    """Chay trong luong phu: tra ve {layer: (QPainterPath, QRectF, mau_doi_tuong, chu)}
    (toa do Y da doi dau). chu = [(x, y, co_chu, goc, noi_dung)]."""
    if not ents:
        return {}
    if src_text == "auto":
        src_text = textenc.detect_source([e.text for e in ents if e.text])
    tcvn3 = src_text == "tcvn3"
    by_layer = {}
    for e in ents:
        by_layer.setdefault(e.layer, []).append(e)
    paths = {}
    centers = {}
    for layer, items in by_layer.items():
        step = max(1, len(items) // 3000)  # mau doi tuong de tim cac vung tach roi
        cs = []
        for e in items[::step]:
            x0, x1, y0, y1 = e.geom.GetEnvelope()
            # (tam x, tam y, khung bao) - toa do Y da doi dau
            cs.append(((x0 + x1) / 2, -(y0 + y1) / 2, x0, -y1, x1, -y0))
        centers[layer] = cs
        env = [e.geom.GetEnvelope() for e in items[:: max(1, len(items) // 500)]]
        diag = math.hypot(max(v[1] for v in env) - min(v[0] for v in env),
                          max(v[3] for v in env) - min(v[2] for v in env))
        mk = max(diag / 400.0, 0.3)  # co dau diem/chu theo kich thuoc cua chinh layer
        p = QPainterPath()
        texts = []
        for e in items:
            g = e.geom
            t = ogr.GT_Flatten(g.GetGeometryType())
            if t == ogr.wkbLineString:
                _add_line(p, g)
            elif t == ogr.wkbPolygon:
                for i in range(g.GetGeometryCount()):
                    _add_line(p, g.GetGeometryRef(i))
            elif t == ogr.wkbPoint:
                x, y = g.GetX(), -g.GetY()
                if e.kind == "text":
                    s = _display_text(e.text, tcvn3)
                    if s:
                        m = _RE_ANCHOR.search(e.style or "")
                        texts.append((x, y, e.text_height or mk * 2, e.text_angle or 0.0, s,
                                      int(m.group(1)) if m else 1))
                else:
                    p.moveTo(x - mk, y); p.lineTo(x + mk, y)
                    p.moveTo(x, y - mk); p.lineTo(x, y + mk)
        rect = p.boundingRect() if not p.isEmpty() else QRectF()
        if texts:
            # khung bao gan dung cua chu (chu xoay -> lay hinh vuong theo chieu dai)
            r = max(h * 0.6 * len(s) + h for _, _, h, _, s, _ in texts)
            tx0 = min(x for x, *_ in texts) - r; tx1 = max(x for x, *_ in texts) + r
            ty0 = min(y for _, y, *_ in texts) - r; ty1 = max(y for _, y, *_ in texts) + r
            tr = QRectF(tx0, ty0, tx1 - tx0, ty1 - ty0)
            rect = tr if rect.isNull() else rect.united(tr)
        paths[layer] = (p, rect, centers[layer], texts)
    return paths


class TextLayerItem(QGraphicsItem):
    """Ve chu cua mot layer: dung vi tri, co chu, goc xoay. Chu qua nho tren man hinh
    (khi thu nho) ve thanh vach ngan de nhanh va khong roi mat; chi ve chu trong vung dang xem."""
    FONT_PX = 100.0
    CAP = 0.72  # co chu CAD ~ chieu cao chu hoa ~ 0.72 co font

    def __init__(self, texts, rect):
        super().__init__()
        self.texts = texts
        self.rect = rect
        self.color = COL_ON
        self.font = QFont("Arial")
        self.font.setPixelSize(int(self.FONT_PX))
        self.setFlag(QGraphicsItem.ItemUsesExtendedStyleOption, True)

    def boundingRect(self):
        return self.rect

    def set_color(self, c):
        self.color = c
        self.update()

    def paint(self, painter, option, widget=None):
        lod = option.levelOfDetailFromTransform(painter.worldTransform())
        ex = option.exposedRect
        pen = QPen(self.color, 0)  # 0 = net 1 pixel
        painter.setPen(pen)
        painter.setFont(self.font)
        fm = QFontMetricsF(self.font)
        cap = self.FONT_PX * self.CAP
        for x, y, h, a, s, p in self.texts:
            w = h * 0.62 * len(s)
            if x + w < ex.left() or x - w > ex.right() or y + w < ex.top() or y - w > ex.bottom():
                continue  # ngoai vung dang ve
            px = h * lod  # chieu cao chu tren man hinh (pixel)
            if px < 0.5:
                continue
            col = (p - 1) % 3                        # 0 trai, 1 giua, 2 phai
            row = (p - 1) // 3 if 1 <= p <= 12 else 0  # 0 day, 1 giua, 2 dinh, 3 chan chu
            dy = {1: cap / 2, 2: cap}.get(row, 0.0)  # don vi font (truc y huong xuong)
            painter.save()
            painter.translate(x, y)
            painter.rotate(-a)  # truc Y da doi dau -> goc nguoc chieu
            k = h / cap
            painter.scale(k, k)
            if px < 4:
                tw = w / k
                painter.drawLine(QPointF(-tw * col / 2, dy - cap / 2), QPointF(tw - tw * col / 2, dy - cap / 2))
            else:
                tw = fm.horizontalAdvance(s)
                painter.drawText(QPointF(-tw * col / 2, dy), s)
            painter.restore()


def find_regions(points, cell=1500.0):
    """Gom doi tuong (theo diem tam) thanh cac vung tach roi (o luoi lien ke).
    Khung cua vung = hop cac khung bao doi tuong. Tra ve [(QRectF, so_doi_tuong, danh_sach)]."""
    if not points:
        return []
    for _ in range(4):
        cells = {}
        for p in points:
            cells.setdefault((int(p[0] // cell), int(p[1] // cell)), []).append(p)
        if len(cells) <= 4000:
            break
        cell *= 10  # ban ve don vi mm hoac rat rong -> o lon hon
    seen, regions = set(), []
    for start in cells:
        if start in seen:
            continue
        stack, comp = [start], []
        seen.add(start)
        while stack:
            c = stack.pop()
            comp.extend(cells[c])
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    n = (c[0] + dx, c[1] + dy)
                    if n in cells and n not in seen:
                        seen.add(n)
                        stack.append(n)
        x0 = min(p[2] for p in comp); y0 = min(p[3] for p in comp)
        x1 = max(p[4] for p in comp); y1 = max(p[5] for p in comp)
        regions.append((QRectF(x0, y0, x1 - x0, y1 - y0), len(comp), comp))
    return regions


class PreviewView(QGraphicsView):
    shown_changed = pyqtSignal(int)          # so layer dang hien
    region_changed = pyqtSignal(int, int)    # vung dang xem (1..n), so vung

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.Antialiasing, True)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setViewportUpdateMode(QGraphicsView.SmartViewportUpdate)
        self.setBackgroundBrush(QBrush(QColor("#ffffff")))
        self.items_by_layer, self.bounds, self.checked, self.centers = {}, {}, {}, {}
        self.text_items = {}
        self.show_text = True
        self.priority_layers = set()  # layer binh do: vung chua chung duoc xem truoc
        self.regions, self.region_idx = [], 0
        self.hi = None
        self.only_checked = True   # an layer chua chon
        self.auto_fit = True       # tu phong toi layer dang hien khi doi lua chon
        self._pending_fit = False
        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.setInterval(150)
        self._fit_timer.timeout.connect(self.fit_visible)

    # --- ve -----------------------------------------------------------------
    def _style(self, layer):
        it = self.items_by_layer.get(layer)
        if not it:
            return
        on = self.checked.get(layer, True)
        if layer == self.hi:
            pen, z, vis = QPen(COL_HI, 2.5), 3, True
        elif on:
            pen, z, vis = QPen(COL_ON, 1.3), 1, True
        else:
            pen, z, vis = QPen(COL_OFF, 1), 0, not self.only_checked
        pen.setCosmetic(True)  # do day tinh theo pixel, khong theo ty le ban do
        it.setPen(pen)
        it.setZValue(z)
        it.setVisible(vis)
        ti = self.text_items.get(layer)
        if ti:
            ti.set_color(pen.color())
            ti.setZValue(z + 0.5)
            ti.setVisible(vis and self.show_text)

    def _emit_count(self):
        self.shown_changed.emit(sum(1 for it in self.items_by_layer.values() if it.isVisible()))

    def set_layers(self, data):
        sc = self.scene()
        sc.clear()
        self.items_by_layer, self.bounds, self.centers, self.hi = {}, {}, {}, None
        self.text_items = {}
        for layer, (path, rect, cs, texts) in data.items():
            it = QGraphicsPathItem(path)
            sc.addItem(it)
            self.items_by_layer[layer] = it
            if texts:
                ti = TextLayerItem(texts, rect)
                sc.addItem(ti)
                self.text_items[layer] = ti
            self.bounds[layer] = rect
            self.centers[layer] = cs
            self._style(layer)
        sc.setSceneRect(sc.itemsBoundingRect())
        self.request_fit(now=True)

    def set_checked(self, layer, on):
        self.checked[layer] = on
        self._style(layer)

    def refresh(self):
        """Goi sau khi doi nhieu layer cung luc."""
        for lay in self.items_by_layer:
            self._style(lay)
        self._emit_count()
        if self.auto_fit:
            self.request_fit()

    def set_only_checked(self, on):
        self.only_checked = on
        self.refresh()

    def set_show_text(self, on):
        self.show_text = on
        for lay in self.items_by_layer:
            self._style(lay)

    def highlight(self, layer):
        old, self.hi = self.hi, layer
        self._style(old)
        self._style(layer)
        self._emit_count()

    # --- phong to -----------------------------------------------------------
    def _visible_rect(self):
        r = QRectF()
        for lay, it in self.items_by_layer.items():
            if it.isVisible() and lay in self.bounds:
                b = self.bounds[lay]
                r = b if r.isNull() else r.united(b)
        return r

    def _fit(self, rect):
        if rect.isNull() or (rect.width() <= 0 and rect.height() <= 0):
            return
        if not self.isVisible() or self.viewport().width() < 50:
            self._pending_fit = True  # khung chua hien -> phong khi hien len (showEvent)
            return
        self._pending_fit = False
        m = max(rect.width(), rect.height()) * 0.04 + 1.0
        self.fitInView(rect.adjusted(-m, -m, m, m), Qt.KeepAspectRatio)

    def request_fit(self, now=False):
        if now:
            self.fit_visible()
        else:
            self._fit_timer.start()

    def fit_visible(self):
        """Phong toi cac layer dang hien. Neu chung nam o nhieu vung cach xa nhau (binh do,
        trac doc, bang bieu...), phong toi vung uu tien: vung co duong binh do, roi vung nhieu doi tuong."""
        vis = [lay for lay, it in self.items_by_layer.items() if it.isVisible()]
        pts, prio = [], set()
        for lay in vis:
            cs = self.centers.get(lay, [])
            pts.extend(cs)
            if lay in self.priority_layers:
                prio.update(cs)
        regs = find_regions(pts)
        regs.sort(key=lambda r: (-sum(1 for p in r[2] if p in prio), -r[1]))
        self.regions = [r[0] for r in regs]
        self.region_idx = 0
        self.region_changed.emit(1 if self.regions else 0, len(self.regions))
        if self.regions:
            self._fit(self._pad(self.regions[0]))
        else:
            r = self._visible_rect()
            self._fit(r if not r.isNull() else self.scene().itemsBoundingRect())

    def _pad(self, rect):
        m = max(rect.width(), rect.height(), 20.0) * 0.08
        return rect.adjusted(-m, -m, m, m)

    def next_region(self):
        if len(self.regions) > 1:
            self.region_idx = (self.region_idx + 1) % len(self.regions)
            self.region_changed.emit(self.region_idx + 1, len(self.regions))
            self._fit(self._pad(self.regions[self.region_idx]))

    def fit_all(self):
        self._fit(self.scene().itemsBoundingRect())

    def zoom_to(self, layer):
        if layer in self.bounds:
            self._fit(self.bounds[layer])

    # --- su kien ------------------------------------------------------------
    def showEvent(self, ev):
        super().showEvent(ev)
        if self._pending_fit:
            QTimer.singleShot(0, self.fit_visible)

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        if self._pending_fit:
            QTimer.singleShot(0, self.fit_visible)

    def wheelEvent(self, ev):
        f = 1.25 if ev.angleDelta().y() > 0 else 0.8
        self.scale(f, f)
