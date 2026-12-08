"""Giao dien desktop CAD2GIS (PyQt5 di kem QGIS)."""
import glob
import os
import sys
import traceback

from PyQt5.QtCore import QDateTime, QSettings, Qt, QThread, QTimer, pyqtSignal
import subprocess

from PyQt5.QtGui import QFont, QIcon
from PyQt5.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog,
    QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget,
    QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QSpinBox,
    QSplitter, QTableWidget, QTableWidgetItem, QTabWidget, QTextBrowser, QVBoxLayout, QWidget)

from . import __version__, textenc, updater
from .config import CENTRAL_MERIDIANS, DEFAULT_RULES, Rules, all_rules
from .pipeline import Options, convert_many
from .preview import PreviewView, build_preview
from .reader import find_oda, layer_stats, read_drawing

SKIP = "(bỏ qua)"
CAD_EXT = (".dwg", ".dxf")


def find_exe(patterns):
    for pat in patterns:
        hits = sorted(glob.glob(pat, recursive=True), reverse=True)
        if hits:
            return hits[0]
    return None


MAPINFO_EXE = [r"C:\Program Files (x86)\MapInfo\**\MapInfow.exe",
               r"C:\Program Files\MapInfo\**\MapInfoPro.exe",
               r"C:\Program Files\MapInfo\**\MapInfow.exe"]
USTATION_EXE = [r"C:\Program Files (x86)\Bentley\**\ustation.exe",
                r"C:\Program Files\Bentley\**\ustation.exe",
                r"C:\Program Files\Bentley\**\microstation.exe"]


class Worker(QThread):
    log = pyqtSignal(str)
    progress = pyqtSignal(int, int)
    done = pyqtSignal(object)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn
        self.stop = False

    def run(self):
        try:
            res = self.fn(self)
        except Exception:
            self.log.emit("LỖI:\n" + traceback.format_exc())
            res = None
        self.done.emit(res)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"CAD2GIS {__version__} - Chuyển bản vẽ địa hình DWG/DXF sang MapInfo / MicroStation")
        self.resize(1100, 760)
        # CAD2GIS_SETTINGS: ten khac cho lan chay thu, de khong ghi de cai dat cua nguoi dung
        self.settings = QSettings("CAD2GIS", os.environ.get("CAD2GIS_SETTINGS", "cad2gis"))
        self.rules = None
        self.worker = None

        tabs = QTabWidget()
        self.tabs = tabs
        tabs.addTab(self._tab_main(), "1. Chuyển đổi")
        tabs.addTab(self._tab_layers(), "2. Chọn layer")
        tabs.addTab(self._tab_params(), "3. Tham số địa hình")
        tabs.addTab(self._tab_update(), "4. Cập nhật")
        self.upd_worker = None
        self.upd_info = None

        self.log = QPlainTextEdit(readOnly=True)
        self.log.setStyleSheet("font-family: Consolas, monospace; font-size: 9pt;")
        self.bar = QProgressBar()
        self.btn_run = QPushButton("▶  Chuyển đổi")
        self.btn_run.setMinimumHeight(34)
        self.btn_run.clicked.connect(self.run)
        self.btn_stop = QPushButton("Dừng")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self.stop)

        self.setWindowIcon(QIcon(os.path.join(os.path.dirname(__file__), "icon.png")))
        self.setAcceptDrops(True)

        bottom = QWidget()
        bl = QVBoxLayout(bottom)
        row = QHBoxLayout()
        row.addWidget(self.bar, 1); row.addWidget(self.btn_stop); row.addWidget(self.btn_run)
        bl.addLayout(row)
        # Hang ket qua: chon ban ve da chuyen va mo nhanh
        rr = QHBoxLayout()
        rr.addWidget(QLabel("Kết quả:"))
        self.cmb_res = QComboBox()
        self.cmb_res.setMinimumWidth(260)
        rr.addWidget(self.cmb_res, 1)
        self.btn_folder = QPushButton("Mở thư mục")
        self.btn_mi = QPushButton("Mở trong MapInfo")
        self.btn_ms = QPushButton("Mở trong MicroStation")
        self.btn_folder.clicked.connect(lambda: self._open_result("folder"))
        self.btn_mi.clicked.connect(lambda: self._open_result("wor"))
        self.btn_ms.clicked.connect(lambda: self._open_result("dgn"))
        for b in (self.btn_folder, self.btn_mi, self.btn_ms):
            b.setEnabled(False)
            rr.addWidget(b)
        bl.addLayout(rr)
        bl.addWidget(self.log)
        self.results = {}
        split = QSplitter(Qt.Vertical)
        split.addWidget(tabs); split.addWidget(bottom)
        split.setSizes([480, 280])
        self.setCentralWidget(split)

        self._load_settings()
        QTimer.singleShot(4000, self._auto_check)  # kiem tra ban moi (toi da 1 lan/ngay)
        mode = self.settings.value("rules_mode", "auto")
        if mode != "auto" and os.path.isfile(mode):
            self.load_rules(mode, select=True)
        else:
            self.load_rules(self.ed_rules.text() if os.path.isfile(self.ed_rules.text()) else DEFAULT_RULES)

    # ---------------------------------------------------------------- tabs
    def _tab_main(self):
        w = QWidget()
        lay = QHBoxLayout(w)

        gin = QGroupBox("Bản vẽ đầu vào (DWG / DXF) — kéo thả file hoặc thư mục vào đây")
        v = QVBoxLayout(gin)
        self.lst = QListWidget()
        self.lst.setToolTip("Kéo thả file .dwg / .dxf hoặc cả thư mục vào cửa sổ")
        self.lst.setSelectionMode(QAbstractItemView.ExtendedSelection)
        v.addWidget(self.lst)
        r = QHBoxLayout()
        for text, fn in (("Thêm file...", self.add_files), ("Thêm thư mục...", self.add_dir),
                         ("Xóa chọn", self.remove_sel), ("Xóa hết", self.lst.clear)):
            b = QPushButton(text); b.clicked.connect(fn); r.addWidget(b)
        v.addLayout(r)
        lay.addWidget(gin, 3)

        right = QVBoxLayout()
        gout = QGroupBox("Đầu ra")
        f = QFormLayout(gout)
        self.cmb_rules = QComboBox()
        self.cmb_rules.addItem("Tự nhận theo tên layer", "auto")
        for r in all_rules():
            self.cmb_rules.addItem(r.title, r.path)
        self.cmb_rules.activated.connect(self._rules_picked)
        f.addRow("Loại bản vẽ:", self.cmb_rules)
        self.ed_out = QLineEdit()
        b = QPushButton("..."); b.setFixedWidth(30); b.clicked.connect(self.pick_out)
        h = QHBoxLayout(); h.addWidget(self.ed_out); h.addWidget(b)
        f.addRow("Thư mục kết quả:", h)
        self.cmb_group = QComboBox()
        self.cmb_group.addItem("Gom theo nhóm (bình độ, điểm độ cao, giao thông…)", "class")
        self.cmb_group.addItem("Giữ nguyên từng layer CAD", "layer")
        self.cmb_group.setToolTip("Gom theo nhóm: các layer cùng loại gộp vào một lớp TAB / một level DGN.\n"
                                  "Giữ nguyên: mỗi layer CAD thành một file TAB riêng và một level DGN riêng.")
        f.addRow("Tách lớp đầu ra:", self.cmb_group)
        self.cb_tab = QCheckBox("MapInfo TAB")
        self.cb_dgn = QCheckBox("MicroStation DGN V7")
        self.cb_3d = QCheckBox("DGN 3D (giữ độ cao Z)")
        f.addRow(self.cb_tab); f.addRow(self.cb_dgn); f.addRow(self.cb_3d)
        self.cmb_text = QComboBox()
        for k, (label, cs) in textenc.MODES.items():
            self.cmb_text.addItem(f"{label}", k)
        f.addRow("Mã hóa chữ:", self.cmb_text)
        right.addWidget(gout)

        gcrs = QGroupBox("Hệ tọa độ")
        f = QFormLayout(gcrs)
        self.cmb_crs = QComboBox()
        self.cmb_crs.addItem("VN-2000 – kiểu MapInfo thông dụng (datum 104)", "vn2000")
        self.cmb_crs.addItem("VN-2000 – đầy đủ 7 tham số (datum 9999)", "vn2000_7p")
        self.cmb_crs.addItem("Không gán (giữ tọa độ, không khai báo)", "none")
        self.cmb_crs.addItem("Mã EPSG...", "epsg")
        self.cmb_crs.currentIndexChanged.connect(self._crs_changed)
        f.addRow("Hệ:", self.cmb_crs)
        self.cmb_ktt = QComboBox(editable=True)
        for m in CENTRAL_MERIDIANS:
            self.cmb_ktt.addItem(f"{m:g}")
        f.addRow("Kinh tuyến trục:", self.cmb_ktt)
        self.cmb_zone = QComboBox()
        self.cmb_zone.addItem("Múi 3° (k=0.9999)", 3)
        self.cmb_zone.addItem("Múi 6° (k=0.9996)", 6)
        f.addRow("Múi chiếu:", self.cmb_zone)
        self.ed_epsg = QLineEdit(placeholderText="vd: 3405")
        f.addRow("EPSG:", self.ed_epsg)
        right.addWidget(gcrs)

        gcad = QGroupBox("Đọc DWG")
        f = QFormLayout(gcad)
        self.ed_oda = QLineEdit(placeholderText="Tự tìm trong C:\\Program Files\\ODA")
        b = QPushButton("..."); b.setFixedWidth(30); b.clicked.connect(self.pick_oda)
        h = QHBoxLayout(); h.addWidget(self.ed_oda); h.addWidget(b)
        f.addRow("ODA File Converter:", h)
        self.lb_oda = QLabel()
        self.lb_oda.setWordWrap(True)
        f.addRow(self.lb_oda)
        self.cb_explode = QCheckBox("Phá block (explode) khi đọc")
        f.addRow(self.cb_explode)
        self.cmb_src = QComboBox()
        self.cmb_src.addItem("Tự nhận", "auto")
        self.cmb_src.addItem("Unicode", "unicode")
        self.cmb_src.addItem("TCVN3 (.VnTime) → Unicode", "tcvn3")
        f.addRow("Mã chữ trong bản vẽ:", self.cmb_src)
        self.cmb_clip = QComboBox()
        self.cmb_clip.addItem("Toàn bộ bản vẽ", "all")
        self.cmb_clip.addItem("Chỉ vùng bình đồ (tự xác định theo đường bình độ)", "auto")
        self.cmb_clip.addItem("Nhập khung Xmin,Ymin,Xmax,Ymax", "box")
        self.cmb_clip.currentIndexChanged.connect(
            lambda: self.ed_clip.setEnabled(self.cmb_clip.currentData() == "box"))
        f.addRow("Vùng lấy dữ liệu:", self.cmb_clip)
        self.ed_clip = QLineEdit(placeholderText="473900,2423950,475400,2425250")
        f.addRow("Khung:", self.ed_clip)
        right.addWidget(gcad)
        right.addStretch()
        lay.addLayout(right, 2)
        return w

    def _tab_layers(self):
        w = QWidget()
        v = QVBoxLayout(w)
        r = QHBoxLayout()
        b = QPushButton("Mở bản vẽ...")
        b.clicked.connect(self.open_drawing)
        r.addWidget(b)
        b = QPushButton("Đọc bản vẽ đang chọn ở tab 1")
        b.clicked.connect(self.scan)
        r.addWidget(b)
        self.lb_drawing = QLabel("Chưa đọc bản vẽ nào.")
        r.addWidget(self.lb_drawing, 1)
        v.addLayout(r)

        r = QHBoxLayout()
        self.ed_filter = QLineEdit(placeholderText="Lọc tên layer...")
        self.ed_filter.textChanged.connect(self._filter_layers)
        r.addWidget(self.ed_filter, 1)
        for text, fn in (("Chọn tất cả", lambda: self._check_all(True)),
                         ("Bỏ chọn tất cả", lambda: self._check_all(False)),
                         ("Đảo chọn", lambda: self._check_all(None))):
            b = QPushButton(text); b.clicked.connect(fn); r.addWidget(b)
        self.lb_sel = QLabel("")
        r.addWidget(self.lb_sel)
        v.addLayout(r)

        self.cb_only_sel = QCheckBox("Chỉ chuyển các layer được đánh dấu "
                                     "(áp dụng cho mọi bản vẽ trong danh sách, theo tên layer)")
        self.cb_only_sel.setEnabled(False)
        v.addWidget(self.cb_only_sel)

        split = QSplitter(Qt.Horizontal)
        self.tbl = QTableWidget(0, 6)
        self.tbl.setHorizontalHeaderLabels(["Layer CAD", "Điểm", "Đường", "Vùng", "Chữ", "Nhóm"])
        hh = self.tbl.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Interactive)
        self.tbl.setColumnWidth(0, 200)
        for c in range(1, 5):
            hh.setSectionResizeMode(c, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(5, QHeaderView.Interactive)
        self.tbl.setColumnWidth(5, 165)
        hh.setStretchLastSection(True)
        self.tbl.setMinimumWidth(430)
        self.tbl.verticalHeader().setVisible(False)
        self.tbl.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tbl.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tbl.itemChanged.connect(self._layer_item_changed)
        self.tbl.currentCellChanged.connect(lambda r, *_: self._highlight_row(r))
        self.tbl.cellDoubleClicked.connect(lambda r, _c: self._zoom_row(r))
        split.addWidget(self.tbl)
        pv = QWidget()
        pl = QVBoxLayout(pv)
        pl.setContentsMargins(0, 0, 0, 0)
        self.preview = PreviewView()
        self.preview.setToolTip("Lăn chuột: phóng to/thu nhỏ · Kéo: di chuyển\n"
                                "Bấm một layer trong bảng: tô đỏ (kể cả layer chưa chọn) · "
                                "Nhấp đúp: phóng tới layer")
        pl.addWidget(self.preview, 1)
        r = QHBoxLayout()
        self.cb_pv_only = QCheckBox("Chỉ hiện layer đã chọn")
        self.cb_pv_only.setChecked(True)
        self.cb_pv_only.toggled.connect(self.preview.set_only_checked)
        self.cb_pv_fit = QCheckBox("Tự phóng tới")
        self.cb_pv_fit.setChecked(True)
        self.cb_pv_fit.toggled.connect(lambda on: setattr(self.preview, "auto_fit", on))
        self.cb_pv_text = QCheckBox("Hiện chữ")
        self.cb_pv_text.setChecked(True)
        self.cb_pv_text.setToolTip("Chữ nhỏ quá trên màn hình được vẽ thành vạch ngắn; phóng to để đọc.")
        self.cb_pv_text.toggled.connect(self.preview.set_show_text)
        r.addWidget(self.cb_pv_only); r.addWidget(self.cb_pv_fit); r.addWidget(self.cb_pv_text)
        self.lb_pv = QLabel("")
        r.addWidget(self.lb_pv, 1)
        pl.addLayout(r)
        r = QHBoxLayout()
        r.addStretch(1)
        self._pv_info = [0, 0, 0]  # so layer hien, vung dang xem, so vung

        def pv_label():
            n, i, k = self._pv_info
            t = f"đang hiện {n} layer" if n else "chưa chọn layer nào"
            if k > 1:
                t += f" · vùng {i}/{k}"
            self.lb_pv.setText(t)
            self.btn_region.setEnabled(k > 1)

        def on_shown(n):
            self._pv_info[0] = n; pv_label()

        def on_region(i, k):
            self._pv_info[1:] = [i, k]; pv_label()
        self.preview.shown_changed.connect(on_shown)
        self.preview.region_changed.connect(on_region)
        self.btn_region = QPushButton("Vùng tiếp ›")
        self.btn_region.setToolTip("Các layer đang hiện nằm ở nhiều vùng cách xa nhau "
                                   "(bình đồ, trắc dọc, trắc ngang, bảng biểu...). Bấm để xem lần lượt.")
        self.btn_region.setEnabled(False)
        self.btn_region.clicked.connect(self.preview.next_region)
        r.addWidget(self.btn_region)
        b = QPushButton("Phóng tới layer đã chọn"); b.clicked.connect(self.preview.fit_visible); r.addWidget(b)
        b = QPushButton("Toàn bộ"); b.clicked.connect(self.preview.fit_all); r.addWidget(b)
        pl.addLayout(r)
        split.addWidget(pv)
        split.setStretchFactor(0, 0)
        split.setStretchFactor(1, 1)
        split.setSizes([520, 620])
        v.addWidget(split, 1)

        r = QHBoxLayout()
        self.ed_rules = QLineEdit(readOnly=True)
        r.addWidget(QLabel("Cột 'Nhóm' theo file quy tắc:")); r.addWidget(self.ed_rules, 1)
        for text, fn in (("Mở...", self.open_rules), ("Lưu", self.save_rules),
                         ("Lưu thành...", self.save_rules_as)):
            b = QPushButton(text); b.clicked.connect(fn); r.addWidget(b)
        v.addLayout(r)
        self.layer_rows = {}
        self.checked_layers = set()
        self._known_checks = {}
        return w

    def _tab_params(self):
        w = QWidget()
        f = QFormLayout(w)

        def dsb(lo, hi, step, suffix=" m"):
            s = QDoubleSpinBox(); s.setRange(lo, hi); s.setDecimals(2); s.setSingleStep(step); s.setSuffix(suffix)
            return s
        self.sp_int = dsb(0, 1000, 0.5)
        self.sp_major = dsb(0, 5000, 1)
        self.sp_crad = dsb(0.1, 500, 0.5)
        self.sp_srad = dsb(0.1, 500, 0.5)
        self.cb_txtspot = QCheckBox("Ghi chú số đứng riêng (không có điểm) → tạo điểm độ cao")
        self.cb_applyz = QCheckBox("Gán độ cao tìm được vào tọa độ Z (cho DGN 3D)")
        f.addRow("Khoảng cao đều bình độ:", self.sp_int)
        f.addRow("Khoảng cao bình độ cái:", self.sp_major)
        f.addRow("Bán kính tìm nhãn bình độ:", self.sp_crad)
        f.addRow("Bán kính tìm ghi chú điểm độ cao:", self.sp_srad)
        f.addRow(self.cb_txtspot)
        f.addRow(self.cb_applyz)
        f.addRow(QLabel(
            "Cách gán độ cao:\n"
            " • Bình độ: lấy Z của đường; nếu Z = 0 thì lấy nhãn số gần nhất (trong bán kính). "
            "Đánh dấu cột KiemTra khi thiếu độ cao, nhãn mâu thuẫn hoặc không chẵn khoảng cao đều.\n"
            " • Điểm độ cao / khống chế: lấy Z → thuộc tính block → ghi chú số gần nhất.\n"
            " • Bình độ cái (độ cao chia hết khoảng cao cái) được đưa sang level riêng trong DGN."))
        return w

    def _tab_update(self):
        w = QWidget()
        v = QVBoxLayout(w)
        kind = "bản cài đặt" if updater.is_installed() else "bản portable / thư mục riêng"
        self.lb_ver = QLabel(f"<b>Phiên bản đang dùng: {__version__}</b> ({kind})<br>"
                             f"Bản mới được phát hành tại "
                             f"<a href='{updater.RELEASES_PAGE}'>{updater.RELEASES_PAGE}</a>")
        self.lb_ver.setOpenExternalLinks(True)
        v.addWidget(self.lb_ver)
        r = QHBoxLayout()
        self.btn_check = QPushButton("Kiểm tra cập nhật")
        self.btn_check.clicked.connect(lambda: self.check_update(silent=False))
        self.btn_install = QPushButton("Tải và cài đặt bản mới")
        self.btn_install.setEnabled(False)
        self.btn_install.clicked.connect(self.install_update)
        self.cb_autoupd = QCheckBox("Tự kiểm tra khi mở chương trình")
        r.addWidget(self.btn_check); r.addWidget(self.btn_install); r.addStretch(); r.addWidget(self.cb_autoupd)
        v.addLayout(r)
        self.lb_upd = QLabel("Chưa kiểm tra.")
        self.lb_upd.setWordWrap(True)
        v.addWidget(self.lb_upd)
        self.upd_bar = QProgressBar()
        self.upd_bar.setVisible(False)
        v.addWidget(self.upd_bar)
        self.notes = QTextBrowser()
        self.notes.setOpenExternalLinks(True)
        self.notes.setPlaceholderText("Nội dung thay đổi của bản mới sẽ hiện ở đây.")
        v.addWidget(self.notes, 1)
        return w

    # ------------------------------------------------------------ cap nhat
    def _start_upd(self, fn, on_done):
        if self.upd_worker and self.upd_worker.isRunning():
            return False
        self.upd_worker = Worker(fn)
        self.upd_worker.progress.connect(
            lambda i, n: (self.upd_bar.setMaximum(max(n, 1)), self.upd_bar.setValue(i)))
        self.upd_worker.done.connect(on_done)
        self.upd_worker.start()
        return True

    def check_update(self, silent=False):
        def job(wk):
            try:
                return updater.check_latest()
            except Exception as ex:
                return {"error": str(ex)}

        def done(info):
            self.btn_check.setEnabled(True)
            self.settings.setValue("last_update_check", QDateTime.currentDateTime().toString(Qt.ISODate))
            if not info or info.get("error"):
                if not silent:
                    self.lb_upd.setText("Không kiểm tra được: " + (info or {}).get("error", ""))
                return
            self.upd_info = info
            if info["newer"]:
                self.lb_upd.setText(f"<b style='color:#1b7f3b'>Có bản mới {info['version']}</b> "
                                    f"(phát hành {info['published']}). Bấm <i>Tải và cài đặt bản mới</i>.")
                self.btn_install.setEnabled(bool(info.get("asset")))
                self.tabs.setTabText(3, "4. Cập nhật ●")
                if silent:
                    self.append(f"Có bản CAD2GIS mới {info['version']} — xem tab 4. Cập nhật.")
            else:
                self.lb_upd.setText(f"Bạn đang dùng bản mới nhất ({__version__}).")
                self.btn_install.setEnabled(False)
            self.notes.setMarkdown(f"## CAD2GIS {info['version']}\n\n{info['notes']}")

        if not silent:
            self.lb_upd.setText("Đang kiểm tra...")
            self.btn_check.setEnabled(False)
        self._start_upd(job, done)

    def _auto_check(self):
        if not self.cb_autoupd.isChecked():
            return
        last = QDateTime.fromString(self.settings.value("last_update_check", ""), Qt.ISODate)
        if last.isValid() and last.secsTo(QDateTime.currentDateTime()) < 20 * 3600:
            return  # moi kiem tra trong ngay
        self.check_update(silent=True)

    def install_update(self):
        info = self.upd_info
        if not info or not info.get("asset"):
            return
        a = info["asset"]
        if self.worker and self.worker.isRunning():
            QMessageBox.information(self, "Cập nhật", "Đang chuyển đổi bản vẽ, hãy chờ xong rồi cập nhật.")
            return
        msg = (f"Tải bộ cài {a['name']} ({a['size'] / 1048576:.1f} MB) từ GitHub và cài bản {info['version']}?\n\n"
               + ("CAD2GIS sẽ tự đóng, cài bản mới rồi mở lại."
                  if updater.is_installed() else
                  "Bạn đang dùng bản portable: bộ cài sẽ mở ra để bạn chọn nơi cài."))
        if QMessageBox.question(self, "Cập nhật", msg) != QMessageBox.Yes:
            return

        def job(wk):
            return updater.download(a, progress=wk.progress.emit, should_stop=lambda: wk.stop)

        def done(path):
            self.upd_bar.setVisible(False)
            self.btn_install.setEnabled(True)
            if not path:
                self.lb_upd.setText("Tải bản mới không thành công, xem nhật ký bên dưới.")
                return
            self._save_settings()
            updater.run_installer(path)
            if updater.is_installed():
                QApplication.instance().quit()

        self.btn_install.setEnabled(False)
        self.upd_bar.setVisible(True)
        self.upd_bar.setValue(0)
        self.lb_upd.setText("Đang tải bộ cài...")
        if self._start_upd(job, done):
            self.upd_worker.log.connect(self.append)

    # ---------------------------------------------------------- settings
    def _load_settings(self):
        s = self.settings
        self.ed_out.setText(s.value("out", ""))
        self.cb_tab.setChecked(s.value("tab", True, bool))
        self.cb_dgn.setChecked(s.value("dgn", True, bool))
        self.cb_3d.setChecked(s.value("dgn3d", True, bool))
        self.cmb_text.setCurrentIndex(max(0, self.cmb_text.findData(s.value("text", "cp1258"))))
        self.cmb_crs.setCurrentIndex(max(0, self.cmb_crs.findData(s.value("crs", "vn2000"))))
        self.cmb_ktt.setCurrentText(s.value("ktt", "107.25"))
        self.cmb_zone.setCurrentIndex(max(0, self.cmb_zone.findData(int(s.value("zone", 3)))))
        self.ed_epsg.setText(s.value("epsg", ""))
        self.ed_oda.setText(s.value("oda", ""))
        self.cb_explode.setChecked(s.value("explode", False, bool))
        self.ed_rules.setText(s.value("rules", DEFAULT_RULES))
        self.cmb_src.setCurrentIndex(max(0, self.cmb_src.findData(s.value("src", "auto"))))
        self.cmb_clip.setCurrentIndex(max(0, self.cmb_clip.findData(s.value("clip", "auto"))))
        self.ed_clip.setText(s.value("clipbox", ""))
        self.ed_clip.setEnabled(self.cmb_clip.currentData() == "box")
        self.cb_autoupd.setChecked(s.value("auto_update", True, bool))
        self.cmb_group.setCurrentIndex(max(0, self.cmb_group.findData(s.value("group_by", "class"))))
        self.ed_oda.textChanged.connect(self._update_oda)
        self._update_oda()
        self._crs_changed()

    def _save_settings(self):
        s = self.settings
        s.setValue("out", self.ed_out.text()); s.setValue("tab", self.cb_tab.isChecked())
        s.setValue("dgn", self.cb_dgn.isChecked()); s.setValue("dgn3d", self.cb_3d.isChecked())
        s.setValue("text", self.cmb_text.currentData()); s.setValue("crs", self.cmb_crs.currentData())
        s.setValue("ktt", self.cmb_ktt.currentText()); s.setValue("zone", self.cmb_zone.currentData())
        s.setValue("epsg", self.ed_epsg.text()); s.setValue("oda", self.ed_oda.text())
        s.setValue("explode", self.cb_explode.isChecked()); s.setValue("rules", self.ed_rules.text())
        s.setValue("src", self.cmb_src.currentData()); s.setValue("clip", self.cmb_clip.currentData())
        s.setValue("clipbox", self.ed_clip.text())
        s.setValue("rules_mode", self.cmb_rules.currentData())
        s.setValue("auto_update", self.cb_autoupd.isChecked())
        s.setValue("group_by", self.cmb_group.currentData())

    def closeEvent(self, ev):
        self._save_settings()
        super().closeEvent(ev)

    def _crs_changed(self):
        k = self.cmb_crs.currentData()
        vn = k in ("vn2000", "vn2000_7p")
        self.cmb_ktt.setEnabled(vn); self.cmb_zone.setEnabled(vn)
        self.cmb_crs.setToolTip(
            "Datum 104: giống các bản đồ MapInfo đang dùng ở Việt Nam, chồng khớp trực tiếp.\n"
            "7 tham số: VN-2000 chuẩn theo TT 973; nếu chồng lên lớp datum 104 MapInfo sẽ dịch ~200 m.")
        self.ed_epsg.setEnabled(k == "epsg")

    def _update_oda(self):
        p = find_oda(self.ed_oda.text().strip() or None)
        if p:
            self.lb_oda.setText(f"Đã tìm thấy: {p}")
            self.lb_oda.setStyleSheet("color: #1b7f3b;")
        else:
            self.lb_oda.setText("Chưa có ODA File Converter: chỉ đọc được DXF và DWG bản R2000. "
                                "Cài miễn phí tại opendesign.com/guestfiles/oda_file_converter.")
            self.lb_oda.setStyleSheet("color: #b45309;")

    # ------------------------------------------------------------ files
    def add_files(self):
        fs, _ = QFileDialog.getOpenFileNames(self, "Chọn bản vẽ", self.settings.value("lastdir", ""),
                                             "Bản vẽ CAD (*.dwg *.dxf)")
        if fs:
            self.settings.setValue("lastdir", os.path.dirname(fs[0]))
        self._add(fs)

    def add_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn thư mục", self.settings.value("lastdir", ""))
        if d:
            self._add(sorted(glob.glob(os.path.join(d, "*.dwg")) + glob.glob(os.path.join(d, "*.dxf"))))

    def _add(self, fs):
        was_empty = self.lst.count() == 0
        have = {self.lst.item(i).text() for i in range(self.lst.count())}
        for f in fs:
            f = os.path.normpath(f)
            if f not in have:
                self.lst.addItem(f)
        # Dot ban ve moi -> ket qua mac dinh nam canh ban ve (doi duoc)
        if fs and (was_empty or not self.ed_out.text()):
            self.ed_out.setText(os.path.join(os.path.dirname(os.path.normpath(fs[0])), "KetQua_GIS"))

    def remove_sel(self):
        for it in self.lst.selectedItems():
            self.lst.takeItem(self.lst.row(it))

    def pick_out(self):
        d = QFileDialog.getExistingDirectory(self, "Thư mục kết quả", self.ed_out.text())
        if d:
            self.ed_out.setText(os.path.normpath(d))

    def pick_oda(self):
        f, _ = QFileDialog.getOpenFileName(self, "ODAFileConverter.exe", r"C:\Program Files",
                                           "ODAFileConverter.exe")
        if f:
            self.ed_oda.setText(os.path.normpath(f))

    # ------------------------------------------------------------ rules
    def _rules_picked(self, _i):
        d = self.cmb_rules.currentData()
        if d != "auto":
            self.load_rules(d, select=True)

    def _is_auto(self):
        return self.cmb_rules.currentData() == "auto"

    def load_rules(self, path, select=False):
        """Nap bo quy tac de sua o tab 2; select=True thi dung bo nay khi chuyen doi."""
        try:
            self.rules = Rules.load(path)
        except Exception as ex:
            QMessageBox.warning(self, "Quy tắc", f"Không đọc được {path}:\n{ex}")
            self.rules = Rules.load(DEFAULT_RULES)
        self.ed_rules.setText(self.rules.path)
        if select:
            i = self.cmb_rules.findData(self.rules.path)
            if i < 0:
                self.cmb_rules.addItem(self.rules.title, self.rules.path)
                i = self.cmb_rules.count() - 1
            self.cmb_rules.setCurrentIndex(i)
        p = self.rules.params
        self.sp_int.setValue(float(p.get("contour_interval", 1)))
        self.sp_major.setValue(float(p.get("major_interval", 5)))
        self.sp_crad.setValue(float(p.get("contour_label_radius", 5)))
        self.sp_srad.setValue(float(p.get("spot_label_radius", 3)))
        self.cb_txtspot.setChecked(bool(p.get("text_as_spot_height", True)))
        self.cb_applyz.setChecked(bool(p.get("apply_elevation_to_z", True)))
        self._refresh_table_classes()

    def _params_to_rules(self):
        self.rules.params.update({
            "contour_interval": self.sp_int.value(), "major_interval": self.sp_major.value(),
            "contour_label_radius": self.sp_crad.value(), "spot_label_radius": self.sp_srad.value(),
            "text_as_spot_height": self.cb_txtspot.isChecked(),
            "apply_elevation_to_z": self.cb_applyz.isChecked()})

    def open_rules(self):
        f, _ = QFileDialog.getOpenFileName(self, "Mở quy tắc", os.path.dirname(self.ed_rules.text()), "JSON (*.json)")
        if f:
            self.load_rules(f, select=True)

    def save_rules(self):
        self._params_to_rules()
        try:
            self.rules.save()
            self.append(f"Đã lưu quy tắc: {self.rules.path}")
        except Exception as ex:
            QMessageBox.warning(self, "Lưu quy tắc", str(ex))

    def save_rules_as(self):
        f, _ = QFileDialog.getSaveFileName(self, "Lưu quy tắc", self.ed_rules.text(), "JSON (*.json)")
        if f:
            self._params_to_rules()
            self.rules.save(f)
            self.ed_rules.setText(f)
            self.append(f"Đã lưu quy tắc: {f}")

    def _refresh_table_classes(self):
        for r in range(self.tbl.rowCount()):
            self._set_row_combo(r, self.tbl.item(r, 0).text())

    def _set_row_combo(self, row, layer):
        cmb = QComboBox()
        cmb.addItem(SKIP, "")
        for c in self.rules.classes:
            cmb.addItem(f"{c['name']} - {c.get('title', '')}", c["name"])
        cur = self.rules.classify(layer)
        cmb.setCurrentIndex(max(0, cmb.findData(cur or "")))
        cmb.setStyleSheet("background:#fff3c4;" if layer in self.rules.overrides else "")

        def changed(_i, layer=layer, cmb=cmb):
            self.rules.overrides[layer] = cmb.currentData()
            cmb.setStyleSheet("background:#fff3c4;")
        cmb.currentIndexChanged.connect(changed)
        self.tbl.setCellWidget(row, 5, cmb)

    def open_drawing(self):
        f, _ = QFileDialog.getOpenFileName(self, "Mở bản vẽ", self.settings.value("lastdir", ""),
                                           "Bản vẽ CAD (*.dwg *.dxf)")
        if not f:
            return
        self.settings.setValue("lastdir", os.path.dirname(f))
        self._add([f])
        f = os.path.normpath(f)
        for i in range(self.lst.count()):
            self.lst.item(i).setSelected(self.lst.item(i).text() == f)
        self.scan(f)

    def scan(self, path=None):
        if not path:
            items = self.lst.selectedItems() or ([self.lst.item(0)] if self.lst.count() else [])
            if not items:
                QMessageBox.information(self, "Đọc bản vẽ", "Hãy bấm 'Mở bản vẽ...' hoặc thêm bản vẽ ở tab 1.")
                return
            path = items[0].text()
        oda, explode = self.ed_oda.text().strip() or None, self.cb_explode.isChecked()
        self.append(f"Đọc bản vẽ: {path}")
        self.lb_drawing.setText(f"Đang đọc {os.path.basename(path)}...")

        src = self.cmb_src.currentData()

        def job(wk):
            ents = read_drawing(path, oda, explode, log=wk.log.emit)
            return path, layer_stats(ents), build_preview(ents, src)
        self._start(job, self._show_scan)

    def _show_scan(self, res):
        if not res:
            self.lb_drawing.setText("Không đọc được bản vẽ (xem nhật ký).")
            return
        path, stats, preview = res
        if self._is_auto():
            best = max(all_rules(), key=lambda r: r.score(stats.keys()))
            self.load_rules(best.path, select=True)
            self.append(f"Loại bản vẽ nhận được: {best.title} (đã chọn ở tab 1, có thể đổi).")
        self.tbl.blockSignals(True)
        self.tbl.setRowCount(0)
        self.layer_rows = {}
        for layer, s in sorted(stats.items(), key=lambda kv: kv[0].upper()):
            r = self.tbl.rowCount()
            self.tbl.insertRow(r)
            it = QTableWidgetItem(layer)
            it.setFlags((it.flags() | Qt.ItemIsUserCheckable) & ~Qt.ItemIsEditable)
            on = self._known_checks.get(layer, self.rules.classify(layer) is not None)
            it.setCheckState(Qt.Checked if on else Qt.Unchecked)
            self.tbl.setItem(r, 0, it)
            for i, k in enumerate(("point", "line", "polygon", "text")):
                c = QTableWidgetItem(str(s[k]) if s[k] else "")
                c.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                c.setFlags(c.flags() & ~Qt.ItemIsEditable)
                self.tbl.setItem(r, i + 1, c)
            self._set_row_combo(r, layer)
            self.layer_rows[layer] = r
        self.tbl.blockSignals(False)
        self.tabs.setCurrentIndex(1)  # hien khung xem truoc truoc khi phong hinh
        self.preview.checked = {lay: self.tbl.item(r, 0).checkState() == Qt.Checked
                                for lay, r in self.layer_rows.items()}
        self.preview.priority_layers = {
            lay for lay in self.layer_rows
            if self.rules.by_name.get(self.rules.classify(lay) or "", {}).get("role") == "contour"}
        self.preview.set_layers(preview)
        self._sync_checks()
        self._filter_layers(self.ed_filter.text())
        self.cb_only_sel.setEnabled(True)
        self.cb_only_sel.setChecked(True)
        n = sum(sum(s.values()) for s in stats.values())
        self.lb_drawing.setText(f"<b>{os.path.basename(path)}</b>: {len(stats)} layer, {n} đối tượng")
        self.append(f"Tìm thấy {len(stats)} layer. Đánh dấu các layer cần chuyển ở tab 2.")
        self.tabs.setCurrentIndex(1)

    def _sync_checks(self):
        self.checked_layers = set()
        for layer, r in self.layer_rows.items():
            on = self.tbl.item(r, 0).checkState() == Qt.Checked
            self._known_checks[layer] = on
            if on:
                self.checked_layers.add(layer)
            self.preview.checked[layer] = on
        self.preview.refresh()
        self.lb_sel.setText(f"Đã chọn {len(self.checked_layers)}/{len(self.layer_rows)} layer")

    def _layer_item_changed(self, item):
        if item.column() == 0:
            self._sync_checks()

    def _check_all(self, state):
        self.tbl.blockSignals(True)
        for r in range(self.tbl.rowCount()):
            if self.tbl.isRowHidden(r):
                continue  # chi tac dong len cac layer dang hien (theo bo loc)
            it = self.tbl.item(r, 0)
            on = (it.checkState() != Qt.Checked) if state is None else state
            it.setCheckState(Qt.Checked if on else Qt.Unchecked)
        self.tbl.blockSignals(False)
        self._sync_checks()

    def _filter_layers(self, text):
        t = (text or "").strip().lower()
        for layer, r in self.layer_rows.items():
            self.tbl.setRowHidden(r, bool(t) and t not in layer.lower())

    def _row_layer(self, r):
        it = self.tbl.item(r, 0) if r is not None and r >= 0 else None
        return it.text() if it else None

    def _highlight_row(self, r):
        self.preview.highlight(self._row_layer(r))

    def _zoom_row(self, r):
        lay = self._row_layer(r)
        if lay:
            self.preview.zoom_to(lay)

    # -------------------------------------------------------------- run
    def append(self, s):
        self.log.appendPlainText(s)

    def _options(self):
        crs = self.cmb_crs.currentData()
        if crs == "epsg":
            crs = "epsg:" + self.ed_epsg.text().strip()
        clip = self.cmb_clip.currentData()
        if clip == "all":
            clip = None
        elif clip == "box":
            vals = [float(v) for v in self.ed_clip.text().replace(";", ",").split(",")]
            if len(vals) != 4:
                raise ValueError("khung phải có 4 số Xmin,Ymin,Xmax,Ymax")
            clip = tuple(vals)
        layers = None
        if self.cb_only_sel.isEnabled() and self.cb_only_sel.isChecked():
            if not self.checked_layers:
                raise ValueError("chưa đánh dấu layer nào ở tab 2. Chọn layer")
            layers = set(self.checked_layers)
        return Options(
            layers=layers, group_by=self.cmb_group.currentData(),
            src_text=self.cmb_src.currentData(), clip=clip,
            out_dir=self.ed_out.text().strip(), to_tab=self.cb_tab.isChecked(),
            to_dgn=self.cb_dgn.isChecked(), dgn_3d=self.cb_3d.isChecked(), crs=crs,
            lon0=float(self.cmb_ktt.currentText().replace(",", ".")),
            zone=self.cmb_zone.currentData(), oda_exe=self.ed_oda.text().strip() or None,
            explode_blocks=self.cb_explode.isChecked(), text_mode=self.cmb_text.currentData())

    def run(self):
        files = [self.lst.item(i).text() for i in range(self.lst.count())]
        if not files:
            QMessageBox.information(self, "Chuyển đổi", "Chưa có bản vẽ nào.")
            return
        try:
            opt = self._options()
        except ValueError as ex:
            QMessageBox.warning(self, "Chuyển đổi", f"Tham số không hợp lệ: {ex}")
            return
        if not opt.out_dir:
            QMessageBox.information(self, "Chuyển đổi", "Hãy chọn thư mục kết quả.")
            return
        if not (opt.to_tab or opt.to_dgn):
            QMessageBox.information(self, "Chuyển đổi", "Hãy chọn ít nhất một định dạng đầu ra.")
            return
        self._params_to_rules()
        self._save_settings()
        rules = "auto" if self._is_auto() else self.rules

        def job(wk):
            return convert_many(files, rules, opt, log=wk.log.emit,
                                progress=wk.progress.emit, should_stop=lambda: wk.stop)
        self.bar.setValue(0)
        self._start(job, self._run_done)

    def _run_done(self, res):
        if not res:
            return
        ok = {k: v for k, v in res.items() if v is not None}
        self.append(f"=== Hoàn thành {len(ok)}/{len(res)} bản vẽ. Kết quả: {self.ed_out.text()}")
        self.results.update(ok)
        self.cmb_res.clear()
        for path, r in self.results.items():
            self.cmb_res.addItem(f"{os.path.basename(path)}  ({r['rules']})", path)
        self.cmb_res.setCurrentIndex(self.cmb_res.count() - 1)
        for b in (self.btn_folder, self.btn_mi, self.btn_ms):
            b.setEnabled(bool(self.results))
        msgs = []
        for path, r in res.items():
            name = os.path.basename(path)
            if r is None:
                msgs.append(f"• {name}: LỖI, không chuyển được (xem nhật ký).")
            else:
                msgs += [f"• {name}: {w}" for w in r.get("warnings", [])[:5]]
        if msgs:
            QMessageBox.warning(self, "Cần kiểm tra",
                                "Chuyển đổi xong nhưng có điểm cần lưu ý:\n\n" + "\n\n".join(msgs[:12]))

    def _open_result(self, what):
        r = self.results.get(self.cmb_res.currentData())
        if not r:
            return
        try:
            if what == "folder":
                os.startfile(os.path.dirname(r["wor"] or r["dgn"]))
            elif what == "wor":
                if not r["wor"]:
                    raise RuntimeError("Lần chuyển này không xuất MapInfo TAB.")
                exe = find_exe(MAPINFO_EXE)
                subprocess.Popen([exe, r["wor"]]) if exe else os.startfile(r["wor"])
            elif what == "dgn":
                if not r["dgn"]:
                    raise RuntimeError("Lần chuyển này không xuất DGN.")
                exe = find_exe(USTATION_EXE)
                subprocess.Popen([exe, r["dgn"]]) if exe else os.startfile(r["dgn"])
        except Exception as ex:
            QMessageBox.warning(self, "Mở kết quả", str(ex))

    # ------------------------------------------------------- keo tha
    def dragEnterEvent(self, ev):
        if ev.mimeData().hasUrls():
            ev.acceptProposedAction()

    def dropEvent(self, ev):
        fs = []
        for u in ev.mimeData().urls():
            p = u.toLocalFile()
            if os.path.isdir(p):
                fs += sorted(glob.glob(os.path.join(p, "*.dwg")) + glob.glob(os.path.join(p, "*.dxf")))
            elif p.lower().endswith(CAD_EXT):
                fs.append(p)
        if fs:
            self._add(fs)
            self.append(f"Đã thêm {len(fs)} bản vẽ.")
        else:
            self.append("Chỉ nhận file .dwg / .dxf hoặc thư mục chứa chúng.")

    def _start(self, fn, on_done):
        if self.worker and self.worker.isRunning():
            return
        self.worker = Worker(fn)
        self.worker.log.connect(self.append)
        self.worker.progress.connect(lambda i, n: (self.bar.setMaximum(n), self.bar.setValue(i)))
        self.worker.done.connect(on_done)
        self.worker.finished.connect(lambda: (self.btn_run.setEnabled(True), self.btn_stop.setEnabled(False)))
        self.btn_run.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.worker.start()

    def stop(self):
        if self.worker:
            self.worker.stop = True
            self.append("Sẽ dừng sau bản vẽ hiện tại...")


def main():
    if os.name == "nt":  # bieu tuong rieng tren thanh taskbar (khong dung bieu tuong Python)
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("CAD2GIS.App")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName("CAD2GIS")
    app.setWindowIcon(QIcon(os.path.join(os.path.dirname(__file__), "icon.png")))
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 9))
    w = MainWindow()
    if len(sys.argv) > 1:
        w._add(sys.argv[1:])
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
