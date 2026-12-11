# R01 — sửa từ ảnh native V3 trước khi bàn giao preview

Ngày 11/12/2026. User đã duyệt đặc tả và yêu cầu hoàn tất ảnh preview; video final vẫn chưa được phép chạy.

## Những sửa của root

| Cụm | Phát hiện trên ảnh thật | Sửa trong scene |
|---|---|---|
| F0559 | Thêm sách xanh không có ở nguồn; mũ quá rộng so với đầu | Bỏ sách, dáng ngồi đợi và mặt buồn, camera thấy ghế/sàn; thu nhỏ beret và trả phần giày xanh/trắng |
| OP03 | Mẹ đọc báo thay vì uống cốc | Dùng cốc asset đã có, theo cổ tay; bỏ trang của mẹ, giữ bố đọc; chọn mặt trung tính |
| F0831 | Mặt cười ở đầu và tờ báo che hết mắt ở cuối | Mặt trung tính; giữ báo được đỡ trên bàn trước khi nhấc; hạ offset trang trong cả chuyển tiếp và trạng thái cầm |
| F0873 | Dư tường, trang báo chưa được ưu tiên trong khung | Chỉnh camera qua vai, vẫn đọc đủ headline |
| F1017 | Mẹ bị cắt nửa đầu | Căn tâm giữa hai cha mẹ, nới cỡ cảnh, đặt lại tay và người ở tiền cảnh; dời ghế và suất ăn của hero theo vị trí ngồi mới |
| F2668 | Ba lô nhấc từ sàn thay vì giường | Bé đứng cạnh giường có sẵn; túi đặt trên đúng mặt chăn, tay nắm rồi nâng; camera thấy phía mặt và mặt giường |
| Baker style | Beret gần gấp hai bề rộng đầu | Giảm bề ngang mũ; kiểm lại ảnh bánh tựa mũ ở frame102/143 để tránh tạo khe tiếp xúc mới |
| Bánh sau va chạm | Các tầng còn nguyên dạng hoàn hảo | Nén nhẹ tầng trên sau chạm mũ, nén hai tầng bên và điều chỉnh cao độ theo bán kính mới để vẫn chạm mặt đường |

Canary cục bộ dùng Blender4.3.2,360×640,8samples chỉ để tìm lỗi nhanh. Ảnh bàn giao phải là ảnh native Blender5.0.1,1080×1920,24samples của lượt GitHub mới; không thay PNG native bằng canary.

Scope root cần render lại: opening,baker,F0219,F0411,F0468,F0498,F0559,F0831,F0873,F0934,F0970,F1017,F2668. Các cảnh festival có baker (F3331,F3600,F3720,F3973,F4041,F4462,F4578) nằm trong scope festival dùng chung.

## Kiểm riêng cao trào

Root đã hỗ trợ mở VAL01,VAL02,VAL03,climax_contact_0106,climax_contact_0124. VAL03 và frame124 có dấu hiệu dải nền giữa cửa xả và đầu dòng nước, giao cho proof sửa mép upstream rồi xuất thay thế. Review ảnh gốc lưu riêng; chỉ thay trạng thái sau khi đã mở ảnh mới đúng hash.

## Giới hạn của lần bàn giao

Đây là ảnh preview để người dùng duyệt chất lượng. Không coi trạng thái runner thành công hoặc kiểm hash là phê duyệt thẩm mỹ. Không coi ảnh mẫu là bằng chứng toàn bộ chuyển động/TTS/phối âm đã đạt. Sau khi người dùng duyệt ảnh mới được chuyển sang video final, rồi mới đóng quy trình hoàn chỉnh.
