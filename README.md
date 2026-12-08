# CAD2GIS 1.3 – Chuyển bản vẽ DWG/DXF sang MapInfo TAB và MicroStation DGN

**Tải về:** bộ cài mới nhất ở trang [Releases](https://github.com/ndkhanh1292/CAD2GIS/releases/latest).

**Cập nhật:** vào tab **4. Cập nhật** trong chương trình. Khi mở chương trình, app tự kiểm tra bản mới (tối đa một lần mỗi ngày). Bấm *Tải và cài đặt bản mới* để tải bộ cài từ GitHub; app kiểm tra mã SHA-256 của file, cài đè rồi tự mở lại.

## Cài đặt
Cần có trên máy (đều miễn phí):
- **QGIS 3.x** (qgis.org, bản *Standalone installer*), cài trong `C:\Program Files\QGIS*` hoặc `C:\OSGeo4W`. App dùng Python, GDAL và Qt có sẵn của QGIS. Nếu QGIS cài ở chỗ khác, ghi đường dẫn thư mục QGIS (vd. `D:\QGIS 3.34.5`) vào file `qgis_path.txt` đặt cạnh `CAD2GIS.bat`.
- **ODA File Converter** (opendesign.com/guestfiles/oda_file_converter) để đọc mọi phiên bản DWG. Không có thì app chỉ đọc được DXF và DWG bản R2000.

**Cách 1 – Bộ cài `CAD2GIS_Setup_1.3.1.exe` (khuyên dùng):**
1. Chạy file, bấm Tiếp đến hết.
2. Trình cài đặt tự kiểm tra máy:
   - **Thiếu QGIS:** có ô *Tải và cài QGIS 3.44 LTR*, được chọn sẵn. Trình cài tải bản chính thức từ qgis.org (~560 MB, cần Internet) rồi cài. Windows sẽ hỏi quyền quản trị, bấm **Yes**.
   - **Thiếu ODA:** có ô *Cài ODA File Converter*. Trang ODA không cho tải tự động, nên trình cài mở trang tải trong trình duyệt. Bấm *Download*, cài file .msi, rồi quay lại bấm **OK** để trình cài kiểm tra lại.
3. Lối tắt được tạo trên Desktop, Start Menu và menu *Send to*.

Lưu ý: CAD2GIS cần **QGIS 3.x** (dùng Qt5). QGIS 4.x chuyển sang Qt6 nên không dùng được. Máy đã có QGIS 4 thì trình cài vẫn cài thêm QGIS 3.44 LTR; hai bản chạy song song được.

Muốn gỡ thì vào *Settings → Apps → CAD2GIS → Uninstall*. Các file kết quả đã chuyển đổi không bị xóa.

Windows có thể hiện cảnh báo SmartScreen vì bộ cài không có chữ ký số. Khi đó bấm *More info → Run anyway*.

**Cách 2 – Bản portable `CAD2GIS_1.3.1_portable.zip`** (tự cài QGIS 3.x và ODA trước): giải nén vào thư mục bất kỳ, rồi nhấp đúp **`TaoLoiTat.bat`** để tạo lối tắt CAD2GIS ở ba chỗ:
- **Desktop**
- **Start Menu**
- **chuột phải → Send to** (chọn file DWG, chuột phải, *Send to → CAD2GIS*)

Nếu chuyển thư mục app đi chỗ khác, chạy lại `TaoLoiTat.bat`. Muốn gỡ các lối tắt thì chạy `XoaLoiTat.bat`.

## Sử dụng
1. Mở CAD2GIS từ Desktop, rồi **kéo thả** file `.dwg`/`.dxf` hoặc cả thư mục vào cửa sổ.
2. Kiểm tra **Hệ tọa độ**: VN-2000, kinh tuyến trục của tỉnh (mặc định 107.25), múi 3°.
   - **VN-2000 – kiểu MapInfo thông dụng (datum 104)** (mặc định): khai báo giống các bản đồ MapInfo đang dùng (`Earth Projection 8, 104, "m", KTT, 0, 0.9999, 500000, 0`), nên chồng khớp trực tiếp.
   - **VN-2000 – đầy đủ 7 tham số (datum 9999)**: chỉ dùng khi các lớp khác cũng khai báo kiểu này. Nếu đặt lớp này chung bản đồ với lớp datum 104, MapInfo sẽ tự chuyển datum và lớp bị **lệch khoảng 200 m**.
   - Nếu có file TAB cũ bị lệch vì khai báo datum 9999, chạy `tools\doi_datum_104.py file.tab -o thu_muc_moi` để đổi khai báo sang datum 104 mà không đổi số tọa độ (file gốc giữ nguyên).
3. Bấm **Chuyển đổi**.
4. Dùng các nút **Mở trong MapInfo**, **Mở trong MicroStation** hoặc **Mở thư mục** để xem kết quả.

Các tùy chọn mặc định đã hợp cho đa số bản vẽ:
- **Loại bản vẽ: Tự nhận.** App chọn bộ quy tắc khớp nhiều tên layer nhất: *Bản đồ địa hình* hoặc *Bình đồ tuyến đường (Nova-TDN)*.
- **Mã chữ: Tự nhận.** Chữ TCVN3 (.VnTime) được chuyển sang Unicode.
- **Vùng lấy dữ liệu: Chỉ vùng bình đồ.** Tự bỏ trắc dọc, trắc ngang và bảng biểu nằm ngoài vùng có đường bình độ.

App nhớ mọi tùy chọn cho lần mở sau.

## Kết quả (trong thư mục kết quả)
| File | Nội dung |
|---|---|
| `<tên bản vẽ>_TAB\*.tab` | Mỗi nhóm một lớp MapInfo, kèm thuộc tính (CaoDo, Loai, KiemTra, Ten…), charset WindowsVietnamese |
| `<tên bản vẽ>.WOR` | Workspace MapInfo mở sẵn tất cả lớp (chữ trên cùng, vùng dưới cùng) |
| `<tên bản vẽ>.dgn` | MicroStation DGN V7 3D, mỗi nhóm một level, bình độ cái ở level riêng |
| `nhat_ky\CAD2GIS_*.txt` | Nhật ký từng lần chạy |

Cột `KiemTra` của lớp `DuongBinhDo` đánh dấu các đường thiếu độ cao, có nhãn mâu thuẫn hoặc không chẵn khoảng cao đều.

## Chọn layer cần chuyển (tab 2. Chọn layer)
1. Bấm **Mở bản vẽ...**, hoặc chọn một bản vẽ ở tab 1 rồi bấm **Đọc bản vẽ đang chọn**. App liệt kê mọi layer CAD kèm số điểm, đường, vùng, chữ, và vẽ bản vẽ ở khung bên phải.
2. **Đánh dấu** các layer cần chuyển. Có thể dùng ô *Lọc tên layer* cùng các nút *Chọn tất cả / Bỏ chọn tất cả / Đảo chọn*; các nút này chỉ tác động lên những layer đang hiện theo bộ lọc.
   - **Trên hình xem trước:** layer được chọn vẽ đậm, layer bỏ chọn vẽ xám nhạt.
   - **Bấm vào một layer:** layer đó được tô đỏ trên hình. **Nhấp đúp:** phóng tới layer đó.
   - **Điều khiển hình:** lăn chuột để phóng to/thu nhỏ, kéo để di chuyển.
3. Để ô **Chỉ chuyển các layer được đánh dấu** được chọn, rồi bấm **Chuyển đổi**. Lựa chọn áp dụng cho mọi bản vẽ trong danh sách, theo tên layer.

Mục **Tách lớp đầu ra** ở tab 1 có hai cách:
- **Gom theo nhóm** (mặc định): các layer cùng loại (bình độ, điểm độ cao, giao thông…) được gộp vào một lớp TAB và một level DGN.
- **Giữ nguyên từng layer CAD:** mỗi layer thành một file TAB riêng, tên không dấu, ví dụ `CÁC ĐIỂM` → `CAC_DIEM.tab`. Mỗi layer cũng có một level DGN riêng, kèm file `<bản vẽ>_levels.csv` ghi đối chiếu level với layer. DGN V7 chỉ có 63 level.

Cột **Nhóm** quyết định cách xử lý (lấy độ cao bình độ, điểm độ cao…) cùng màu/nét trong DGN. Đổi nhóm cho layer bị xếp sai rồi bấm **Lưu** để app nhớ cho lần sau. Có thể tạo bộ quy tắc mới bằng **Lưu thành...**: file JSON đặt trong `rules\` sẽ tự xuất hiện ở mục *Loại bản vẽ*.

File DWG đã đọc được lưu tạm dưới dạng DXF trong `%LOCALAPPDATA%\CAD2GIS\cache`, tối đa 7 ngày. Nhờ vậy khi chuyển đổi, app không phải chờ ODA chuyển lại.

## Dòng lệnh (xử lý hàng loạt)
```
cad2gis_cli.bat D:\BanVe -o D:\KetQua --vung auto --ktt 107.25
cad2gis_cli.bat ban_ve.dwg --scan          (xem layer -> nhóm)
```

## Cấu trúc
```
CAD2GIS.vbs / CAD2GIS.bat   mở giao diện (vbs: không hiện cửa sổ đen)
TaoLoiTat.bat / XoaLoiTat.bat
app\        mã nguồn (reader, topo, writer, textenc, pipeline, gui, cli)
rules\      bộ quy tắc phân nhóm layer (JSON, sửa được)
sample\     bản vẽ mẫu để chạy thử
tools\      tạo bản vẽ mẫu, kiểm tra kết quả, vẽ biểu tượng
```

## Phát hành bản mới (cho người bảo trì)
1. Sửa code. Tăng `__version__` trong `app\__init__.py`, ví dụ `1.3.1`.
2. Thêm mục `## 1.3.1` vào đầu `CHANGELOG.md`, ghi những gì đã thay đổi.
3. Chạy lệnh:
   ```
   powershell -ExecutionPolicy Bypass -File packaging\release.ps1
   ```
   Script sẽ build bộ cài, commit và push code, rồi tạo GitHub Release kèm bộ cài và bản portable. Các máy đang dùng CAD2GIS sẽ thấy bản mới ở tab *4. Cập nhật*.

Cần có: Git, GitHub CLI (`gh auth login`), Inno Setup 6.
