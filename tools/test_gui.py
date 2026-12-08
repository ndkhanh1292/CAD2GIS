"""Kiem thu giao dien khong can man hinh: quet layer, chuyen doi, chup anh."""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["CAD2GIS_SETTINGS"] = "cad2gis_test"  # khong dung cai dat that cua nguoi dung
from PyQt5.QtCore import QEventLoop, Qt, QTimer
from PyQt5.QtWidgets import QApplication, QTabWidget

from app.gui import MainWindow

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sample = os.path.join(root, "sample", "mau_dia_hinh.dxf")
import tempfile
out = os.path.join(tempfile.gettempdir(), "cad2gis_test_gui")
shots = sys.argv[1]

from PyQt5.QtGui import QFont
app = QApplication(sys.argv)
app.setFont(QFont("Segoe UI", 9))
w = MainWindow()
w.settings.clear()
w.resize(1100, 760)
w._add([sample])
w.ed_out.setText(out)
w.show()


def wait_worker():
    loop = QEventLoop()
    w.worker.finished.connect(loop.quit)
    QTimer.singleShot(60000, loop.quit)
    if w.worker.isRunning():
        loop.exec_()
    app.processEvents()


tabs = w.findChild(QTabWidget)
w.lst.setCurrentRow(0)
w.scan()
wait_worker()
print("Hang trong bang layer:", w.tbl.rowCount())
# Gan tay layer LAYER_LA -> GiaoThong
for r in range(w.tbl.rowCount()):
    if w.tbl.item(r, 0).text() == "LAYER_LA":
        cmb = w.tbl.cellWidget(r, 5)
        cmb.setCurrentIndex(cmb.findData("GiaoThong"))
print("Overrides:", w.rules.overrides)
print("Mac dinh da chon:", w.lb_sel.text())
# Chon layer: bo het roi danh dau 3 layer binh do + chon kieu giu nguyen layer CAD
w._check_all(False)
for r in range(w.tbl.rowCount()):
    if w.tbl.item(r, 0).text().startswith("BINHDO"):
        w.tbl.item(r, 0).setCheckState(Qt.Checked)
print("Sau khi chon:", w.lb_sel.text(), sorted(w.checked_layers))
w.cmb_group.setCurrentIndex(w.cmb_group.findData("layer"))
w.tbl.setCurrentCell(w.layer_rows["BINHDO_CAI"], 0)  # to do layer BINHDO_CAI tren hinh
tabs.setCurrentIndex(1); app.processEvents()
w.grab().save(os.path.join(shots, "gui_layers.png"))

import shutil
shutil.rmtree(out, ignore_errors=True)
w.run()
wait_worker()
w.rules.overrides.clear()
print("TAB tao ra:", sorted(f for f in os.listdir(os.path.join(out, "mau_dia_hinh_TAB")) if f.endswith(".tab")))
tabs.setCurrentIndex(0); app.processEvents()
w.grab().save(os.path.join(shots, "gui_main.png"))
w.check_update(silent=False)
if w.upd_worker:
    loop = QEventLoop(); w.upd_worker.finished.connect(loop.quit)
    QTimer.singleShot(30000, loop.quit)
    if w.upd_worker.isRunning():
        loop.exec_()
app.processEvents()
tabs.setCurrentIndex(3); app.processEvents()
w.grab().save(os.path.join(shots, "gui_update.png"))
print("Cap nhat:", w.lb_upd.text())
print("---- log ----")
print(w.log.toPlainText())
print("Files:", sorted(os.listdir(os.path.join(out, "mau_dia_hinh_TAB")))[:6], os.path.exists(os.path.join(out, "mau_dia_hinh.dgn")))
