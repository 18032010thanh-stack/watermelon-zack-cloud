# R01 — phạm vi sửa bổ sung cho vòng ảnh V5

Ngày 11/12/2026. Công việc tiếp tục theo đặc tả sửa đã được người dùng duyệt. Chỉ xuất ảnh preview; video final chờ người dùng duyệt chất lượng ảnh thật.

## Phạm vi dự kiến

| Bake | Số ảnh | Lý do cần ảnh thay |
|---|---:|---|
| opening | 5 | OP02 lộ nền trời qua mép X của mặt lát; sửa riêng opening_set và kiểm lại đủ năm góc dùng set này. |
| F0831 | 3 | Trang nhất phải hướng về người đọc; khi nâng, camera thấy mặt báo sau. Kiểm đầu, giữa và cuối nhấc báo. |
| F1423 | 1 | Hai tay ôm hai bên đầu, không dừng ở ngang vai. |
| F1534 | 1 | Nét buồn và nước mắt cùng hiện; không dùng nét giận để thay khóc. |
| F1855 | 3 | Bể nhỏ thành gỗ, phao vòng, người đứng ngoài, thay đổi biểu cảm và tia nước cuối cảnh. |
| F2125 | 1 | Cốc, mặt, ghế và máy in lớn cùng đọc được ở góc uống trà. |
| F3273 | 1 | Đám đông có một tay nâng và miệng hét, tránh tư thế hai tay ngang. |
| F3331 | 1 | Góc toàn lễ hội không lộ mép nền vào trời. |
| F3487 | 1 | Hành động leo/vịn lên mép cao có tay, mặt và quan hệ với mặt đỡ. |
| F3973 | 1 | Không lộ mép nền; mức cháy và phạm vi bao quanh hội chợ phải đọc được. |
| F4099 | 1 | Góc nhìn xuống phải thể hiện vách cao, không thành một sân phẳng. |
| F4462 | 1 | Nhóm dân phía dưới nhìn lên hero và van phía trên đập trong cùng quan hệ không gian. |
| climax | 12 | VAL04 và VAL06 lộ mép nền qua kiểm ảnh/ray; mở môi trường riêng proof, bổ sung lớp phía sau sân khấu và giữ mật độ cháy nối với F3973. Kiểm lại đầy đủ các mốc van, nước, dập lửa và nhóm người sau nước. |

Tổng dự kiến: **13 bake / 16 job render / 32 ảnh**. Riêng 12 ảnh climax chia thành bốn job, mỗi job ba frame không trùng nhau, để xuất song song bằng runner hiện có. Không thay bake, thiết lập ảnh, V10 hoặc workflow. Config và manifest được tạo từ bake thực tế sau khi các sửa đã freeze; chúng là danh sách thực thi, bảng này là giải thích phạm vi.

## Ràng buộc

- Giữ author core, rig, importer, renderer và V10 đã pin. Chỉ sửa adapter, timeline, asset và graphic của dự án.
- Phao sử dụng vòng mesh trích từ asset đã có provenance; vịt, bể và kính dùng asset thật. Mặt báo sau là graphic riêng cho đạo cụ báo của truyện.
- Các sửa nét mặt và mặt báo sau được bật riêng theo action/prop. Các góc lễ hội chỉ mở rộng set theo action tương ứng; mọi ảnh ngoài phạm vi chỉ được tái dùng sau audit dependency.
- Mọi job native giữ Blender 5.0.1, 1080×1920, 24 samples, frame_list rõ ràng, assemble=false và final_video_authorized=false.
- Canary cục bộ chỉ kiểm lỗi trước native. Không dùng canary để thay ảnh giao người dùng hoặc đổi trạng thái QA của PNG native cũ.
- Sau native phải mở và đối chiếu ảnh thật, gắn QA vào đúng SHA-256 của PNG. Giữ ghi nhận lỗi V4 trong hồ sơ cũ; ảnh V5 được đánh giá riêng.
- Ảnh tĩnh không chứng nhận toàn bộ chuyển động, âm thanh, lip sync hoặc nhịp dựng. Chỉ tiến tới video final sau khi người dùng chấp nhận chất lượng ảnh.

## Bằng chứng cần hợp nhất

V3 giữ các ảnh không bị thay dependency; V4 cung cấp các sửa không bị V5 thay thế; V5 thay đúng các job trên. Gói giao cuối phải ghi commit và image hash theo từng ảnh, không gọi các output từ nhiều commit là một run duy nhất. Dùng manifest đầy đủ 118 đơn vị dựng và 15 mốc tiếp xúc/trạng thái để không làm mất ảnh khi ghép các lần xuất có phạm vi hẹp.
