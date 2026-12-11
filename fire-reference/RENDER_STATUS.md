# Active R7 Red correction

Source-driven ram poses, impact timing, diagonal beam contact, outward/front-depth chips and close camera are implemented. Two GitHub review intervals are queued for dispatch after scoped code checks. R6 remains the delivered baseline until actual R7 outputs are inspected.

# Fire reference — trạng thái triển khai

Cập nhật: 11/12/2026, UTC+7.

## Hiện tại — R6 đã hoàn tất render và ghép trên GitHub

Run [48749720515](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48749720515) kết thúc thành công lúc **16:04:53 ngày11/12/2026 (UTC+7)**. Commit render/assembly: `cf1764453e5cb12c94ad446f119b2c1df5e4cc31`.

Master thật: **1080×1920,60fps,2910frame,48,5giây**. Đã tải artifact16503431582, kiểm API SHA-256,ZIP CRC, metadata và decode toàn bộ. V10 artifact_manager đã ingest. SHA-256 MP4 visual: `ae3f8d0c53308c578b9488037a59b3bd8106d6df12dcb8fdd10226f7a607d325`.

Kiểm thời gian trình bày:2910PTS, đầu0,cuối2909000,bước1000tick,timebase1/60000; không thiếu/trùng timestamp. 15MP4 R5 được giữ nguyên hash. Chỉ shard1274..1456 được mã hóa lại, với24PNG R6 thay vào khoảng1274..1298. Receipt cuối ghi riêng provenance R5/R6 và lần mã hóa thêm của158frame giữ lại trong shard bị sửa.

QA actual R6 đóng lỗi chân Madness bật trước slab tại21,30s. F1277→1278 giữ lớp che; F1290→1291 không còn xuyên bê tông; đầu/thân/tay liên tục. Discipline nhả đòn bẩy F1456..1470 cũng đã xem và đạt continuity. Chưa có người dùng duyệt độ giống/chất lượng toàn phim.

48PNG và16clip R5 cùng3PNG/1clip R6 đã đưa ngay vào chat khi nhận. Bản audio dùng track từ video tham chiếu người dùng cung cấp, trim0..48,5s; thao tác mux cuối giữ nguyên bitstream hình GitHub. Không dùng nội dung ROBLOX_CHAT_MASTER_V3 hoặc code tác giả chưa được cung cấp. Chưa đóng gói quy trình phim mới.

## Lịch sử triển khai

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

## R3 và bản sửa tiếp theo

Run [48741751560](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48741751560), commit `1b17930936790d144076630361b1d723f1c4e7a1`: ảnh F945, F2388 và F2909 đã tải, kiểm SHA/CRC/decode, đưa ngay trong chat và lưu. Đoạn 22–24s đã render thành công: 60 frame ở30fps, 1080×1920, decode đạt. Bốn lane, ghép và encode mất382,581s trong bước render. Đây là số đo của đoạn này, không suy rộng cho đoạn đông NPC khi chưa có log.

R4 sửa quan hệ vị trí hero–slab của Purpose, đường NPC đi dưới dầm/qua đá, hướng hạ nạn nhân của Discipline, kiểu chữ MANIA và ngọn lửa nằm dưới chỗ ngồi Motivation. Hai bàn tay Purpose đã được kiểm với vertex dầm Blender thực tại39,8s; sai số trong mặt phẳng XZ nhỏ hơn3e-8m. Ảnh/clip R4 sẽ xác nhận độ đọc bằng hình, không dùng phép kiểm số thay cho xem ảnh.

Bản thử R4 dự kiến kiểm38–40s và47–48,5s ở20fps. Đây là clip xem chuyển động ngắn; mục tiêu bản đủ vẫn60fps. EXIT sign chưa được nhập vì nguồn asset đã chọn trả403; không tự dựng biển thay hoặc ghi khống asset đã có.

Đoạn mở đầu0–2s R3 cũng thành công:529,809s cho60frame full ở30fps; các ảnh F0/F60/F118 và clip đã đưa vào chat. Số đo warm median cộng bốn lane là8,2695s/frame ở đầu phim và6,0259s/frame ở22–24s. Do đó bản đủ sẽ chia16 đoạn liên tiếp, tối đa182frame/đoạn; số job thực sự khởi chạy vẫn phải quan sát, không coi max-parallel là slot đã có. Mục tiêu concurrency16 nhỏ hơn mức20 thấp nhất được công bố tại https://docs.github.com/en/actions/reference/limits . Bản đủ chưa dispatch.

MANIA: white flash F685–686; nền đen F687–743, nền trở lại từF744 đến khoảngF768 (ước lượng cuối±2frame). Chỉ nền/nội thất/lửa nền đổi sáng; nhân vật và đá hành động được giữ. Nhãn có ruột đen và viền đỏ; rank1ST vẫn tô đỏ nhạt. Dữ liệu đo nằm trong `analysis/reference_video/mania_black_end_measurement.json` ở workspace, không đưa frame nguồn lên repo công khai.

## R4 đã có ảnh và clip thực tế

Run [48743599748](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48743599748), commit `e15f1a99ff1248f93d5c47f4adb29e82e9bbfe64`: bốn ảnh F685/F700/F2388/F2909 và hai clip38–40s,47–48,5s đã tải, kiểm digest/CRC/decode và giao trong chat. Tất cả media review của R4 được giữ; chưa có người dùng duyệt chất lượng.

Ảnh xác nhận nền flash không xóa người/đá, nhãn MANIA đã rỗng viền đỏ, ngọn lửa dưới bench đã bỏ, hero giữ dầm nằm trái slab, đầu nạn nhân lúc hạ ở phía trái carrier. Readback runtime thật tạiF2909: cả bốn lane Blender5.0.1 và16samples, khớp tham số yêu cầu.

QA clip R4 đã chốt: đọc40+30frame, xem6mốc mỗi hành động; không có blocker mới về Purpose lùi/bắt/giữ dầm, NPC qua slab hoặc Discipline hạ người. Đây là kết quả cho hai đoạn thử20fps, không thay thế kiểm bản đủ và không phải người dùng duyệt chất lượng.

## Chuẩn bị bản đủ R5

R5 giữ nguyên hình học/chuyển động đã render ởR4, chia0..2910 thành16dải liên tiếp, mỗi dải182frame trừ dải cuối180frame. Đầu ra60fps/1080×1920. Mỗi PNG được đối chiếu với receipt lane/frame/commit/run/hash trước encode; bake mang cùng commit/run. Ghép dùng timescale60.000 và duration chính xác từng dải, kiểm toàn bộ2910timestamp trình bày.

Phép thử riêng bằng hai video màu đơn tổng hợp (không phải ảnh/video dự án) đã kiểm16dải, B-frame theo presetfast/CRF16:2910frame,48,5s, mỗi bước đúng1000tick ở timebase1/60000. Bộ thử chỉ nằm trong analysis, không giao hoặc dùng làm preview. Bản render đủ vẫn phải được kiểm từ output thật.

Workflow đã loại thay đổi thuần tài liệu khỏi đường kích hoạt render để cập nhật trạng thái sau bàn giao không mở lại batch. Artifact cuối có revision trong tên; assembly chọn output hợp lệ mới nhất cho mỗi dải nếu có recovery, nhưng không trộn commit/run. Chưa đóng gói quy trình cho phim mới.


## R2 — sáu ảnh đã giao

Run [48739625757](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48739625757), commit `6c26d7fdf3205eec986057b4c89c5f23479bdcde`: cả sáu job ảnh thành công. F0,945,1380,1698,2388,2909 đã tải, kiểm digest/CRC/decode và đưa vào chat khi sẵn. Nhãn và kết quả bốn tuyến đã được kiểm bằng khung cuối; chưa đồng nghĩa duyệt motion.

Ảnh cho thấy còn sai staging/camera của Madness ngã và Motivation ngồi; camera/đạo cụ ngoài cửa; beam ngắn; khe hở thật ở đòn bẩy. Đã đo mesh nhập: lever cao .08m và sâu .13m, thay vì coi .13m là chiều cao. R3 sửa theo mesh thật, không chỉ kiểm tọa độ target.

Chu kỳ chạy nguồn của Discipline có 8 sample đã ghi rõ đo/nội suy, khoảng37frame/0,6167s. Motion R3 áp dụng chu kỳ này và bàn chân trụ được kiểm trong world. Hai đoạn xem thử tiếp theo 0–2s và22–24s ở30fps dùng để đánh giá chạy/đòn bẩy và đo chi phí render batch; bản đủ vẫn dự kiến60fps.

## R5 đủ 16 đoạn; R6 phục hồi ghép và sửa hẹp

Run R5 `48744947388`, commit `afe52e678fc54359781625cdc79fe58472f632ff`: cả 16 đoạn, 2910 frame ở60fps, đã render, tải và decode thành công. 48 PNG review và16 clip đã đưa vào chat ngay khi nhận. Assembly chưa chạy tới Python: Ubuntu mirror trả404 cho libsndfile1, apt-get thoát100. Giữ nguyên tất cả output, không render lại16đoạn.

Kiểm actual phát hiện chân Madness đổi lớp hiển thị đột ngột tại F1277→1278. R6 giữ chân sau slab tới khi toàn bộ nét chân vượt mép phải; chỉ thuộc tính pinned_leg đổi ởF1278..1290. Đã so toàn bộ11640lane-framepose: mọi giá trị khác và mọi frame ngoài khoảng này giữ nguyên. Render24frameF1274..1297 để có biên đối chiếu, thay đúng24PNG raw vào đoạn1274..1456. 15MP4 R5 khác giữ nguyênbyte; đoạn bị sửa được mã hóa lại từ158frameR5đã giải mã và24PNG R6.

Workflow R6 cập nhật apt indexes trước install để giải quyết404, pinruntime/actionsV10 giữ nguyên. Finalreceipt ghi rõ nguồnR5/R6; không gán nhầm toàn bộ phim là render mới. Chưa có người dùng duyệt chất lượng; chưa đóng gói quy trình phim mới.
