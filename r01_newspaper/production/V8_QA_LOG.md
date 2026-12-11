# R01 V8 — nhật ký kiểm hình

## Lượt 1: ánh sáng native 1080 × 1920

GitHub run: 48808166570. Commit: 7566c1345f534023945a00ad5300a816da3b791b.

Đã nhận đủ 6 PNG, 5/5 batch, mọi CRC/hash/kích thước đều hợp lệ. Kết quả kỹ thuật không được dùng thay cho duyệt hình.

Kết luận trực quan: **CHƯA ĐẠT**.

- F3832: sân khấu tối; đèn chính dùng hướng đường phố +Y trong khi camera sân khấu nhìn +Y. Đổi hướng key sang -Y, kiểm lại sau. Trang phục/mũ/phông/sàn/bố cục đang được thay ở lượt 2.
- Opening F30: giấy nhỏ/nghiêng và vị trí nhân vật/crowd khác mẫu; giao chỉnh bố cục trước khi duyệt.
- Opening F102: góc ăn sáng quá cao và rộng, mặt tối, tóc mẹ/áo cha sai; cần chỉnh riêng cảnh.
- F1855: bố cục bể tương đối gần nhưng mặt nhân vật tối, cỏ vàng xanh, trời chưa đúng sắc. Chỉnh profile/cỏ rồi kiểm lại.
- F2125: tóc dựng sai tóc chải, cốc ở thấp tại thời điểm so sánh, tay quá vàng. Đã tìm được mesh tóc chải thật; đang chỉnh tay/cốc và nội thất.
- Climax F4347: vật liệu đá và khói/lửa vẫn khác mẫu. Sửa vật liệu/phân lớp VFX và kiểm lại cả chuỗi mở đập.

Thời gian render ảnh đầu 95.57–205.55 giây; ảnh opening kế tiếp 124.99 giây. Chưa đủ cơ sở dự báo từ ảnh đầu; đang chuẩn bị pilot liên tục và A/B chỉ tắt screen tracing để đo chất lượng/tốc độ. Không hạ kích thước hình hoặc nội suy khung hình.

## Các vòng còn lại

1. Kiểm hình/camera/material theo ảnh cùng source frame, lặp lại vùng lỗi.
2. Kiểm clip liên tục: tiếp xúc tay-đạo cụ, nhịp cắt, vòng tung đuốc, cửa đập/nước và khói.
3. Kiểm bản ghép đủ 4.646 hình, tiếng/phụ đề, seam và nội dung toàn phim.

Chưa có quyết định VISUAL_PASS hay MOTION_PASS.
