# R01 — Đồ họa báo và biển

Đã tạo **12 mẫu in** từ chữ và hình vector bằng code. Không chứa pixel ảnh cắt từ video đối thủ. Các ảnh nguồn trong `evidence/` chỉ dùng đối chiếu và không được copy vào phần asset của dự án.

## Ba texture báo chính

| Texture | Nội dung | Ảnh cần điền từ render mới |
|---|---|---|
| `news_opening.png` | BÁO NGÀY MAI / TIN CỦA NGÀY MAI | Phố/cảnh thị trấn |
| `news_baker.png` | ÔNG THỢ LÀM BÁNH RÔ / LÀM RƠI BÁNH CƯỚI | Chân dung thợ bánh Rô |
| `news_hero_headline.png` | BÉ TRAI 11 TUỔI NHẤN CHÌM CẢ / THỊ TRẤN TRONG BIỂN NƯỚC | Chân dung cậu áo thủy thủ |

PNG chính là giấy trắng ngà, chữ và khung ảnh trống. Các file `_ink.png` chứa riêng phần in với nền trong; `_photo_mask.png` chứa mask ô ảnh. `graphics_manifest.json` ghi tọa độ pixel và UV cho từng slot. `paper_base.png` dùng làm lớp giấy nền khi compositing.

Để ghép render mới vào ô hình, chạy:

```bash
python graphics/compose_paper_photo.py news_baker path/to/new_baker_portrait.png path/to/news_baker_complete.png
```

Hàm fit ảnh theo tâm và cắt phần thừa. Chọn framing chân dung trước khi ghép để không cắt mặt hoặc áo cần nhận diện. Đây là ô hình in trên báo, không phải quy định rà phụ đề theo frame.

## Các biến thể và biển còn lại

Có thêm bản tin mưa với biểu tượng mây/mưa vẽ bằng vector mới, bản tin kẹt xe có ô ảnh phố; bảng cấm xổ số, tòa soạn, lời khẳng định 50 năm (hai cách xuống dòng như trong/ngoài nhà), biển rời thị trấn, biển lễ hội ngày mai và decal chữ đỏ trên cửa. Với biển gỗ, có thể dùng lớp mực trên vật liệu gỗ của asset thay vì dùng nền màu phẳng trong PNG. Chữ trên cửa là alpha decal, không bao gồm mô hình cửa.

## Font, độ phân giải và dạng vector

- Báo: 2048 × 2048 px. Biển: 1600–2048 px chiều rộng tùy hình dạng.
- Liberation Serif và Liberation Sans đã có sẵn; giấy phép SIL OFL 1.1, kèm font nguyên bản và license trong `fonts/`.
- Mọi ký tự tiếng Việt đã kiểm tra có glyph trong đúng font được dùng.
- `.svg` chính đã chuyển chữ thành path; `.svg` hậu tố `_editable` giữ text để chỉnh sửa. PNG dùng trực tiếp trong Blender.
- Script `build_graphics.py` tái tạo asset bằng Pillow và fontTools, không truy cập mạng.

## Những gì chưa phải kết quả cuối

Canvas giấy vuông là bố cục làm việc suy từ hình giấy nghiêng trong nguồn; chưa đo được kích thước thật của giấy. Cần đặt lên mesh/camera tương ứng rồi chỉnh tỷ lệ/UV, khoảng chữ và kích thước ảnh cho khớp hình. Font là font thay thế có giấy phép, không tuyên bố đã xác định font gốc. Ô ảnh đang trống phải điền bằng render mới trước khi coi trang báo hoàn tất.

Không có ảnh đầu ra này nào là bằng chứng đã hoàn tất cảnh 3D, giọng hoặc phim. `GRAPHICS_REVIEW.png` là sheet rà asset in, không phải preview video.
