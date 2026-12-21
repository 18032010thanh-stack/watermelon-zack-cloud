# Một vòng xem phim tổng hợp

Ghi từng lỗi theo mốc thời gian, shot, commit và bằng chứng. PASS cần bằng chứng đúng phạm vi. FAIL ghi lỗi, nguyên nhân và người xử lý. UNKNOWN chưa đủ bằng chứng. N/A phải có lý do. Gộp các sửa đổi P0 và P1. Chỉ kiểm lại khu vực bị tác động và hai điểm nối.

|Mục|Quan sát khi xem bình thường|Kiểm tra có thể lặp lại|
|---|---|---|
|01 Nhân vật|Đúng tóc, da, dáng, cổ áo, tay và tỷ lệ qua các góc|Đối chiếu registry với cảnh lớp, phố, cảnh chiều và R01|
|02 Biểu cảm|Ánh mắt, miệng và tư thế đi theo lời và hành động|So mặt trước, trong, sau câu với speech.json và mouth.json|
|03 Tư thế|Đầu gối, tay, chân, trọng tâm và mặt đỡ hợp lý|So các phần cơ thể trong frame_receipts với mốc sàn, ghế|
|04 Chuyển động|Có lấy đà, hành động, phản ứng. Không trượt chân hoặc khựng|Xem tốc độ gốc, đối chiếu root_jump và markers.log|
|05 Tiếp xúc|Không lơ lửng, xuyên, mất hoặc nhân đôi vật|Xem trước, đúng lúc và sau khi chạm cốc, bấm nút, đỡ bóng và nhặt mảnh vỡ|
|06 Bối cảnh|Nhìn rõ không gian, chiều sâu và địa lý|Kiểm tra cửa sổ, góc phố, vạch đường, chân trời và mép sàn|
|07 Đạo cụ|Hình dáng, tỷ lệ và chức năng đọc được|So nguồn, điểm tựa, chất liệu và quyền dùng|
|08 Máy quay|Chủ thể rõ, hướng nhìn nhất quán, tránh vật chắn|Xem mỗi cut ở cả hai đầu, phân biệt chủ ý cận cảnh với lỗi cắt|
|09 Ánh sáng|Mặt và bóng tiếp xúc đọc được, có chi tiết tối và sáng|So các điểm cùng nơi, cùng thời tiết, với mẫu native|
|10 Hiệu ứng|Nước, đồng hồ, xe, bóng và nhân vật quay về cùng mốc|Kiểm tra lượt thường, ngoại lệ duy nhất và hỏng vĩnh viễn|
|11 Âm thanh|Thoại rõ, giọng phù hợp, bước chân và hiệu ứng đúng lúc|Nghe xuyên phim, kiểm đỉnh, tiếng nền, khoảng nghỉ và nhạc|
|12 Kể chuyện|Người xem hiểu bí ẩn, động cơ, sai lầm, trả giá và câu cuối|Xem đủ chín đoạn, không bỏ qua lời kết hoặc dùng cảnh lặp kéo dài|

Điều kiện kỹ thuật bắt buộc gồm 14.400 frame duy nhất, native 1080×1920, 30 fps, H.264 và AAC 48 kHz, đúng 480 giây. Giải mã hết hai luồng. Kiểm tra khung đen ngoài chủ ý, đóng băng, khung lặp, khe nối, thứ tự và mã nguồn. P0 chặn nghiệm thu nếu thiếu media, sai quyền, sai câu chuyện, nhận dạng hay độ phủ. P1 là lỗi chất lượng nhìn hoặc nghe rõ. Ghi lại P2 nhỏ để xử lý sau.
