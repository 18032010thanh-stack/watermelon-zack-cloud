# Chiếc đồng hồ quay ngược

Nhánh [roblox-master-v2-rewind-clock-8min](https://github.com/18032010thanh-stack/watermelon-zack-cloud/tree/roblox-master-v2-rewind-clock-8min). Phim đang sản xuất. FINAL 0/1. MASTER PARTIAL. Chưa duyệt phát hành.

- Đã khôi phục hai cây đúng mốc learning và 55 tệp mã engine. Hai gói R01 16611947275, 16610854338 dùng để đối chiếu. Không chạy lại R01. Không đọc được các gói Library cũ dưới dạng file đính kèm, đã dùng repo pin thay thế.
- [Audio](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/50824484336) đã khóa. Gói 17447043708, 23.040.000 mẫu ở 48 kHz. Giữ lại WAV/FLAC theo hash nếu cần cứu artifact hết hạn. Một giọng TTS chỉnh theo vai.
- [Chuyển động](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/50826361207) 91 shot, 14.400 frame, trước chỉnh góc cuối. Xem PREFLIGHT.json. 22 khung native thử của ba phiên bản có receipt riêng. Ảnh ở các phiên bản khác nhau không tính vào production. [Mẫu sửa](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/50826361441) cho thấy cần đổi RC079. Đã sửa trong mã sản xuất, kiểm tra lại khi xem phim.
- Lô phim chạy theo rewind/dispatch.json. 146 phần ghép tự động, tối đa 18 máy. Tải kết quả review và audit khi có. Chỉ kiểm QA toàn bộ một lần, giữ lỗi kỹ thuật và kết quả nghiệm thu hình ảnh riêng.

## Mốc sản xuất 21/12/2026, UTC+7

[Lượt chạy 50827485259](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/50827485259) khởi động 21:54:51 tại commit c311308b4e01216613b9f5d1ace710a5c7aaa4fa. Đã xác minh kế hoạch và tải báo cáo bake thực tế của commit đó, 18 phần đang chạy song song tại mốc 21:56. Bảng tiến độ nhận media chỉ cập nhật khi có biên nhận, không tính phần đang chạy. Khôi phục trong worktree sạch c311308 đã kiểm đủ 55 tệp nguồn, 95 đầu vào, 91 shot và 146 phần. Không chạy lại lô đang hoạt động.
