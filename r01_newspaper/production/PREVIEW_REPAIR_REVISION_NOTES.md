# R01 — sửa sau khi kiểm ảnh native

## Phạm vi được duyệt

Người dùng duyệt toàn bộ đặc tả sửa và yêu cầu làm lại cả bể, hoàn thành bộ ảnh preview để họ xem. Chất lượng ảnh cần được người dùng chấp nhận trước khi làm video final. Đợt này chỉ render ảnh, không lắp phim, không đóng quy trình final và không chuyển sang câu chuyện khác.

## Bằng chứng dẫn tới đợt sửa này

Preview native đầu tiên của đợt sửa là commit `bb4825d8f69c59e91e868e3958c7032cf89ba4e0`, run `48742161802`. Tất cả 132 PNG đã về; 131 ảnh có đầy đủ receipt. F3180 đã lưuPNG nhưng Blender chết khi thoát, nên thiếu receipt của runner và cần chạy lại.

Kiểm hình so với đúng frame nguồn cho thấy những lỗi mà kiểm hash/kích thước không thể phát hiện: camera lọt vào nhà/tán cây, máy in và nhân vật đảo vị trí, thiếu người diễn ở cảnh đuốc chạm rèm, người leo đập mất độ cao, biển che động tác, tay chưa chạm van, giấy bị ngập dưới lớp nước, một số cỡ cảnh không đọc được chủ thể. Các báo cáo ban đầu vẫn giữ trạng thái lỗi; việc sửa code không tự chuyển chúng thành đạt.

## Nội dung sửa

- Camera explicit qua mốc±180° đi theo cung ngắn. Góc máy và vùng nền được điều chỉnh theo từng hành động; không dùng một bố cục mặt phố cho mọi cảnh.
- Bể dùng lại mesh Wooden Tub đã có, biến dạng đồng bộ thành dáng có góc bo; thành, viền và nước khớp nhau. Người đứng ngoài trên sân, vịt/kính ở tiền cảnh, phía xa có nhà có sẵn và rừng trên đồi.
- Nhà, cửa, hàng rào, bảng hiệu và phương tiện được đặt theo đúng hướng quay. Đoàn người, lính cứu hỏa và đạo cụ có mặt ở những cảnh nguồn yêu cầu.
- Nội thất dùng lại các asset bàn/ghế/cốc/đĩa/đồ ăn. Phòng có trần và nền nhìn qua cửa sổ; người đọc báo, cầm cốc, quỳ và kéo bàn được bố trí lại để hành động/tiếp xúc đọc được.
- Cảnh ăn sáng và ba proof đầu/cuối được sửa cỡ cảnh, hướng nhìn, tờ báo và tư thế. Điểm cắt và tổng chiều dài nguồn không đổi.
- Lễ hội/đập sửa người cưỡi voi, biểu diễn đuốc, người bị lửa vây, điểm ngắm trên đập, tiếp xúc tay–van, cửa xả, nước tới sân khấu và các cảnh sau cứu hộ.

- Chọn đúng file biểu cảm theo hình đã xem: `angry.png` gốc có nét buồn, `sad.png` có nét giận. Adapter chọn lại hai file này theo ý nghĩa cảnh, không sửa PNG hoặc renderer của tác giả.

## Cách kiểm và xuất ảnh

Các canary cục bộ kiểm những lỗi cụ thể, sau đó xuất lại preview native 1080×1920 bằng runtime V10 Blender 5.0.1. Bản nguồn tác giả và V10 core vẫn khóa nguyên trạng. Bộ 133 ảnh gồm 118 khung đại diện cho các đơn vị dựng và 15 mốc kiểm tiếp xúc/trạng thái. Cửa chớp F1521 có thêm ảnh cuối khi hai cánh đóng để đối chiếu với ảnh đang mở. Con số 118 không khẳng định đã chứng minh118góc máy độc lập trong project gốc.

Các job nhiều frame được chia tải ngay từ đầu trên 12 batch. Nếu một job đã render xong nhưng gặp đúng lỗi segmentation fault lúc Blender thoát, giữ log và chạy lại riêng job đó một lần từ thư mục sạch. Không tạo receipt thành công giả cho tiến trình lỗi.

PNG gốc, receipt, hash bake/scene và commit được đối chiếu trước khi gom ảnh. Việc xem hình là một bước riêng. Mọi ảnh vẫn mang `user_quality_approval=false`; bộ ảnh không chứng nhận chuyển động liên tục, nhịp dựng, giọng TTS hay âm thanh của phim final.

## Giới hạn của bản dựng lại

Đây là bản dựng lại với asset được phép sử dụng. Không có project 3D, lens và toàn bộ asset gốc của video tham chiếu, nên không gọi là trùng pixel. Các khác biệt về khuôn mặt, chất liệu, trang phục và kiến trúc cần nhìn trực tiếp qua bảng nguồn–cũ–mới; không giấu chúng bằng nhãn kiểm kỹ thuật.
