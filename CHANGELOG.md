# Nhật ký thay đổi CAD2GIS

## 1.3.2
- **Khung xem trước hiển thị chữ (text) của bản vẽ:**
  - Đúng nội dung, vị trí, cỡ chữ, góc xoay và kiểu canh lề (trái / giữa / phải) như trong CAD.
  - Chữ TCVN3 (.VnTime) được chuyển sang Unicode khi hiển thị.
  - Khi thu nhỏ, chữ quá nhỏ được vẽ thành vạch ngắn cho nhanh và gọn; phóng to sẽ đọc được.
  - Có ô **Hiện chữ** để bật/tắt.

## 1.3.1
- **Khung xem trước ở tab "2. Chọn layer" hiển thị đúng các layer đã chọn:**
  - Mặc định chỉ hiện layer đã chọn và tự phóng tới chúng. Trước đây hình luôn phóng theo toàn bộ bản vẽ, nên layer đã chọn chỉ còn là một chấm.
  - Khi các layer nằm ở nhiều vùng cách xa nhau (bình đồ, trắc dọc, trắc ngang, bảng biểu), app phóng tới vùng bình đồ trước. Nút **Vùng tiếp ›** để xem lần lượt các vùng còn lại.
  - Thêm ô **Chỉ hiện layer đã chọn** / **Tự phóng tới** và nút **Phóng tới layer đã chọn** / **Toàn bộ**.
  - Sửa lỗi hình bị phóng sai khi khung xem trước chưa hiện lên màn hình.

## 1.3.0
- **Tab "2. Chọn layer":**
  - Mở bản vẽ và chọn đúng những layer CAD cần chuyển sang TAB/DGN.
  - Có ô lọc tên và các nút chọn tất cả / bỏ chọn / đảo chọn.
  - Có khung **xem trước bản vẽ**: layer được chọn vẽ đậm, bấm vào một layer thì nó được tô đỏ, nhấp đúp để phóng tới.
- **Tùy chọn "Tách lớp đầu ra → Giữ nguyên từng layer CAD":** mỗi layer thành một file TAB riêng và một level DGN riêng, kèm bảng đối chiếu `_levels.csv`.
- **Lưu tạm DXF:** file DWG chỉ cần ODA chuyển một lần, nên đọc lại và chuyển đổi nhanh hơn khoảng 2 lần.
- **Dòng lệnh:** thêm tùy chọn `--layer` và `--giu-layer`.
- **ODA File Converter** giờ được chạy với môi trường sạch, không nhận các biến Qt/Python của QGIS.

## 1.2.1
- Sửa lỗi ở tab Cập nhật: sau khi tải xong, bộ cài bản mới không được chạy. Máy đang dùng bản 1.2.0 cần cài bản 1.2.1 bằng tay một lần; các bản sau sẽ tự cập nhật.

## 1.2.0
- **Tab 4. Cập nhật:**
  - Kiểm tra bản mới trên GitHub Releases, tối đa 1 lần/ngày khi mở chương trình, hoặc khi bấm nút.
  - Tải bộ cài và kiểm tra mã SHA-256.
  - Cài đè rồi tự mở lại chương trình.
- **Mã nguồn công khai** tại https://github.com/ndkhanh1292/CAD2GIS

## 1.1.3
- **Hệ tọa độ:** mặc định khai báo VN-2000 theo kiểu MapInfo thông dụng (datum 104). Trước đây app khai báo datum 9999 kèm 7 tham số, nên MapInfo dịch lớp từ CAD đi khoảng 200 m so với bản đồ sẵn có.
- **Công cụ `tools\doi_datum_104.py`:** đổi khai báo datum của file TAB cũ mà không đổi số tọa độ.

## 1.1.2
- Tên bảng trong workspace .WOR có thêm tên bản vẽ ở đầu, nên mở nhiều bản vẽ cùng lúc không bị trùng hay lẫn bảng cũ.

## 1.1.1
- **Bề rộng nét:** polyline có độ rộng (width) trong CAD không còn thành nét đỏ dày hàng trăm pt (các "vòng tròn đỏ").
- **Vùng bình đồ:** tự xác định theo cụm đường bình độ lớn nhất, không lấy cả trắc dọc/trắc ngang nữa.
- **Lỗi đối tượng:** vùng tô (hatch) hỏng và chữ có dấu ngoặc kép không còn làm dừng cả bản vẽ.
- **Cảnh báo:** báo khi bản vẽ không nằm ở tọa độ VN-2000.

## 1.1.0
- **Bộ cài online:** tự tải và cài QGIS 3.44 LTR nếu máy chưa có, và hướng dẫn cài ODA File Converter.

## 1.0.0
- **Bản đầu tiên:** chuyển DWG/DXF địa hình sang MapInfo TAB và MicroStation DGN V7 (VN-2000), chuyển chữ TCVN3 sang Unicode, tạo workspace .WOR.
