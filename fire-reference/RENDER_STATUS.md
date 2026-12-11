# Fire reference — trạng thái triển khai

Cập nhật: 11/12/2026, UTC+7.

## Đã có ảnh production thật

- Repo: `18032010thanh-stack/watermelon-zack-cloud`.
- Branch: `fire-reference-20261211`.
- Commit đầu: `3a0ee1b37bd0e6e103c9519f1a5333f342b96555`.
- Run: [48738398150](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48738398150).
- Artifact: `16497413273`, `fire-r1-f0-1`, SHA-256 `af4a0ac3fff206897da05895c32573feb2895086f81906b41b44eb164c3ebc66`.
- Ảnh full canvas `FIRE_F000000.png`, 1080×1920, đã tải, kiểm SHA/ZIP CRC/decode và đưa vào chat.
- Runtime thật trên runner: Blender 5.0.1 / EEVEE. Bốn lane và ghép ảnh đầu mất 18,454 giây trong bước render, chưa bao gồm setup runner.
- V10 `status.py` và `artifact_manager.py --ingest` đã chạy; artifact có receipt kiểm digest từ API.

## Kết quả xem ảnh R1

Bố cục và sàn ban đầu đúng; tâm đầu ngang đạt các vị trí đo ở nguồn. Ảnh vẫn cần sửa trước khi làm bản đủ: người bị tủ che, dáng chạy ngắn và sai pha, nightstand không giống tủ nguồn, nền phẳng, một pile/ngọn lửa xuất hiện quá sớm. Chưa tuyên bố đạt chất lượng nguồn hoặc được người dùng duyệt.

## Lần sửa đang chuẩn bị

Sửa import transform, thay tủ bằng asset có sẵn thích hợp hơn; bổ sung chuyển độ sáng và chi tiết mảng kiến trúc vỡ; sửa phân lớp người/nội thất, pha chạy, tay nhặt/thả đòn bẩy, quỹ đạo khuỷu khi đấm và tiếp xúc chân bị kẹt. Ảnh tiếp theo kiểm F0, F945, F1380, F1698, F2388, F2909.

## Kế tiếp

Sau ảnh contact, dùng đoạn chuyển động thật để kiểm tính liên tục và đo tốc độ batch hiện tại. Quyết định phạm vi chia job từ số đo đó. Chưa dispatch toàn bộ phim; chưa đóng gói một quy trình sản xuất phim mới.


## R2 — sáu ảnh đã giao

Run [48739625757](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48739625757), commit `6c26d7fdf3205eec986057b4c89c5f23479bdcde`: cả sáu job ảnh thành công. F0,945,1380,1698,2388,2909 đã tải, kiểm digest/CRC/decode và đưa vào chat khi sẵn. Nhãn và kết quả bốn tuyến đã được kiểm bằng khung cuối; chưa đồng nghĩa duyệt motion.

Ảnh cho thấy còn sai staging/camera của Madness ngã và Motivation ngồi; camera/đạo cụ ngoài cửa; beam ngắn; khe hở thật ở đòn bẩy. Đã đo mesh nhập: lever cao .08m và sâu .13m, thay vì coi .13m là chiều cao. R3 sửa theo mesh thật, không chỉ kiểm tọa độ target.

Chu kỳ chạy nguồn của Discipline có 8 sample đã ghi rõ đo/nội suy, khoảng37frame/0,6167s. Motion R3 áp dụng chu kỳ này và bàn chân trụ được kiểm trong world. Hai đoạn xem thử tiếp theo 0–2s và22–24s ở30fps dùng để đánh giá chạy/đòn bẩy và đo chi phí render batch; bản đủ vẫn dự kiến60fps.
