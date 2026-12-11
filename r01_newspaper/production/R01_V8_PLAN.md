# R01 — sửa theo video tham chiếu gửi lại

Ngày 11/12/2026. Nhánh riêng `r01-newspaper-final-v8`, tiếp nối commit
`b8950a525dca45ad877141eadc8bc213f44eb601`.

## Đầu vào và phạm vi đã được giao

Người dùng yêu cầu tiếp tục đến video hoàn chỉnh bằng Blender, render GitHub,
không dừng ở bộ ảnh. Lời nhắn hiện tại cho phép render final và thay thế các mốc
chờ duyệt ảnh trong tài liệu lịch sử. Không phải xác nhận V7 đã đạt.

Video tham chiếu mới: `Tờ-báo-ngày-mai_001_1080p(1).mp4`, 1080×1920,
30 fps, 4.646 frame, thời lượng hình 154,866667 giây. Khóa thứ tự cảnh và nhịp
cắt theo timeline này. Khôi phục giọng đọc gốc từ các file TTS của dự án, căn lại nhịp với các cảnh đã sửa và khóa mã kiểm của WAV/phụ đề V8 trước khi ghép; giữ riêng bản gốc để đối chiếu.

## Những lỗi xác minh trực tiếp

1. **Xổ số, F282–321 và F322–369:** bản cũ đặt cửa cuốn và biển nổi; mẫu là
   máy bóng kính màu xanh trên đế đen, xích đen bắt chéo, khóa vàng dài và biển
   gỗ `CẤM / XỔ SỐ` bên trái. Nền là gạch đỏ/vàng, cửa sổ vàng và cầu thang sắt.
   Người đàn ông tóc bạc mặc đen; góc đầu nghiêng, sau đó cắt sang bé tiền cảnh.
2. **Ánh sáng:** tại F301, V7 có dải sáng hẹp, xám xanh và thiếu vùng đen;
   không thể sửa bằng tăng exposure toàn cảnh. Phải đồng bộ key/fill, vật liệu,
   màu nền, độ tương phản và nguồn sáng nhìn thấy, riêng theo nội/ngoại thất.
3. **Sân khấu:** phục trang clown, góc cận đuốc rơi F3927, khói/lửa và góc
   phản ứng sau nước F4462 vẫn khác nguồn. Xử lý camera và hành động trước
   khi đánh giá độ sáng hay độ chi tiết.
4. **Nội thất:** tiếp tục đối chiếu tóc/da/trang phục, tư thế cốc và khung hình
   ông biên tập; không coi ảnh render thành công là kết quả thẩm mỹ đạt.

## Trình tự thực hiện

### 1. Sửa nền tảng hình ảnh

- Tìm/nhập asset thật cho máy bóng, xích, biển, cầu thang; giữ nguồn và giấy phép.
  Chỉ chỉnh tỉ lệ, màu và bố trí trên mesh đã nhập. Không dùng ảnh AI.
- Sửa kiến trúc theo ảnh khi asset hiện có không đáp ứng đặc thù cảnh.
- Tách profile ánh sáng nắng, mưa, nội thất, xưởng và lễ hội; đồng bộ các đoạn
  proof với các shot cùng bối cảnh để tránh nhảy màu ở điểm ghép.
- Sửa camera/cast/diễn xuất của các cảnh nêu trên; rebake riêng phần thay đổi.

### 2. Lượt kiểm một: hình và nguồn

Render ảnh từ Blender 5.0.1 trên GitHub. Kiểm cạnh frame nguồn ở cùng thời điểm:
chủ thể, bố cục, đạo cụ, trang phục, ánh sáng, bóng đổ, chi tiết nền, che khuất.
Các số màu/khung bao là phép hỗ trợ chẩn đoán, không là chứng nhận giống hình.
Nếu còn sai nghĩa cảnh hoặc thiếu vật chính thì sửa và render đúng phần đó.

### 3. Lượt kiểm hai: chuyển động

Kiểm các chuỗi frame liên tục và clip thật: bước/turn/stop, cầm nắm, thả đồ,
ngã, tiếp xúc bàn/ghế, đuốc chạm rèm, mở van, nước tới và lửa tắt. Kiểm đầu/cuối
shot và điểm cắt. Đo tốc độ render sau frame khởi động để chia shard vừa sức.
Không nhân thời gian shader frame đầu lên cả phim; không bỏ qua chi phí thật.

### 4. Lượt kiểm ba: bản ghép đầy đủ

Render đủ 4.646 frame, ghép cùng WAV/phụ đề đã khóa. Kiểm decode, FPS, resolution,
thứ tự, frame thiếu/trùng/đen, âm thanh và phụ đề tại các điểm cắt. Xem ảnh mẫu
toàn phim và các chuỗi hành động rủi ro; sửa đúng shot và kiểm lại hai điểm nối.
Phân biệt kiểm kỹ thuật với đánh giá hình/chuyển động. Giữ kết quả đã đạt,
không render cả phim ba lần chỉ để đếm ba lượt kiểm.

## Bằng chứng và đích bàn giao

Video MP4 đầy đủ, ảnh đối chiếu thật, log kiểm ba lượt ngắn và commit/run truy lại
được. Không dùng lại frame từ mã/asset khác mà không xác minh đầu vào.
Không tuyên bố `giống y hệt` nếu các hình hoặc hành động còn khác. Không có cảnh
3D gốc và toàn bộ asset gốc nên khả năng tái dựng phải được đánh giá từ hình
thực nhận được; tài liệu kế hoạch không tự chứng nhận mức độ khớp.

Trạng thái đầu: REFERENCE_REVIEWED, REPAIR_IN_PROGRESS; video final chưa tồn tại.
