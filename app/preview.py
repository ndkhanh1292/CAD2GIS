"""Khung xem truoc ban ve: moi layer CAD mot QGraphicsPathItem.
Layer duoc chon ve dam, layer bo chon ve xam nhat, layer dang bam to do."""
import math

from osgeo import ogr
from PyQt5.QtCore import QRectF, Qt
from PyQt5.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import QGraphicsPathItem, QGraphicsScene, QGraphicsView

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


def build_preview(ents):
    """Chay trong luong phu: tra ve {layer: (QPainterPath, QRectF)} (toa do Y da doi dau)."""
    if not ents:
        return {}
    xs0 = [e.geom.GetEnvelope() for e in ents[:: max(1, len(ents) // 2000)]]
    diag = math.hypot(max(e[1] for e in xs0) - min(e[0] for e in xs0),
                      max(e[3] for e in xs0) - min(e[2] for e in xs0)) or 1.0
    mk = diag / 900.0  # co dau diem/chu
    paths = {}
    for e in ents:
        p = paths.get(e.layer)
        if p is None:
            p = paths[e.layer] = QPainterPath()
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
                p.addRect(QRectF(x, y - mk, mk * 2, mk))
            else:
                p.moveTo(x - mk, y); p.lineTo(x + mk, y)
                p.moveTo(x, y - mk); p.lineTo(x, y + mk)
    return {lay: (p, p.boundingRect()) for lay, p in paths.items()}


class PreviewView(QGraphicsView):
    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.Antialiasing, False)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setViewportUpdateMode(QGraphicsView.SmartViewportUpdate)
        self.setBackgroundBrush(QBrush(QColor("#ffffff")))
        self.items_by_layer = {}
        self.bounds = {}
        self.checked = {}
        self.hi = None

    def _pen(self, layer):
        if layer == self.hi:
            pen = QPen(COL_HI, 2.5)
        else:
            pen = QPen(COL_ON if self.checked.get(layer, True) else COL_OFF, 1)
        pen.setCosmetic(True)  # do day tinh theo pixel, khong theo ty le ban do
        return pen

    def set_layers(self, data):
        sc = self.scene()
        sc.clear()
        self.items_by_layer, self.bounds, self.hi = {}, {}, None
        for layer, (path, rect) in data.items():
            it = QGraphicsPathItem(path)
            it.setPen(self._pen(layer))
            it.setZValue(1)
            sc.addItem(it)
            self.items_by_layer[layer] = it
            self.bounds[layer] = rect
        sc.setSceneRect(sc.itemsBoundingRect())
        self.fit_all()

    def set_checked(self, layer, on):
        self.checked[layer] = on
        it = self.items_by_layer.get(layer)
        if it:
            it.setPen(self._pen(layer))
            it.setZValue(1 if on else 0)

    def highlight(self, layer):
        old, self.hi = self.hi, layer
        for lay in (old, layer):
            it = self.items_by_layer.get(lay)
            if it:
                it.setPen(self._pen(lay))
                it.setZValue(3 if lay == layer else (1 if self.checked.get(lay, True) else 0))

    def _fit(self, rect):
        if rect.isNull() or rect.width() <= 0 and rect.height() <= 0:
            return
        m = max(rect.width(), rect.height()) * 0.03 + 1e-6
        self.fitInView(rect.adjusted(-m, -m, m, m), Qt.KeepAspectRatio)

    def fit_all(self):
        self._fit(self.scene().itemsBoundingRect())

    def zoom_to(self, layer):
        if layer in self.bounds:
            self._fit(self.bounds[layer])

    def wheelEvent(self, ev):
        f = 1.25 if ev.angleDelta().y() > 0 else 0.8
        self.scale(f, f)
