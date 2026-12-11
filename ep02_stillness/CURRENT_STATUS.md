# EP02 — Ngôi làng không ai được đứng yên

Trạng thái: **đã khóa truyện và timing TTS; đang hoàn tất dựng cảnh mới trước preview**.

- Quyền tiếp tục: EP01 và workflow đã hoàn tất ở commit `63dbcebb71b7161a36f7ea87dd35da9f940fa1ad`; người dùng tiếp tục bằng “tiép”.
- Nhánh riêng: `ep02-stillness-chat`, repository `18032010thanh-stack/watermelon-zack-cloud`.
- Truyện: 14 shot, 244 từ; Bo, bố và bác hàng xóm, cùng sân nhà đã duyệt.
- Giọng: 20 request TTS thật, `vi-VN-NamMinhNeural`, speed 1.0, ba clip đếm dùng lại. Đã đo và giải mã; chưa nghe duyệt.
- Timeline đã đo: **2.338 frame, 24 fps, 97,4166667 giây**. Shot range và event lấy từ audio đã tạo.
- Dùng lại model nhà, ghế, bàn, cốc, mũ, cast/rig và importer EP01. Không cần asset mới.
- Author engine giữ `709befbdfc002d8065014fffa1e86fe174f5b930`; renderer/importer và V10 dùng trực tiếp từ `ep01_gravity`.
- Hình dự kiến: 1920×1080, EEVEE author `final`, 16 samples, như thiết lập đã dùng ở EP01.
- Phần dựng riêng EP02 xử lý đứng im ba giây, giậm so le/đồng bộ, ngồi → đứng, mũ và callback chạy trước ngưỡng khóa.

Bước tiếp theo: hoàn tất bake mới, kiểm các quan hệ chuyển động mới, render 17 ảnh theo shot và 48 frame liên tục lúc đứng dậy/rơi mũ. Xem kết quả thật, sửa lỗi cụ thể nếu có rồi render toàn phim. Phụ đề thêm ở hậu kỳ; không kiểm che mặt từng frame.

Chưa có render EP02 hoặc kết luận duyệt hình EP02 ở checkpoint này. Tài nguyên và thành phẩm EP01 giữ nguyên.
