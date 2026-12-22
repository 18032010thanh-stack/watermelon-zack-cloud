# Sổ lỗi render Roblox Shorts

Ghi sự cố ở đây ngay khi có log xác nhận. Mỗi mục cần có tập và job liên quan, triệu chứng, nguyên nhân đã xác minh, cách khôi phục giữ lại dải tốt và một bước kiểm trước lần chạy sau. Cập nhật trạng thái theo kết quả thật của run khôi phục.

## RENDER-001 · Ghép sai thứ tự dải

- **Triệu chứng**. EP01 render thành công 16/16 dải, rồi job ghép dừng ở `Shards out of order`. [Log gốc](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/50921294935/job/157251603721)
- **Nguyên nhân**. Phiên bản cũ sắp xếp theo cả đường dẫn tải artifact. Tên thư mục `shorts-part-10` đứng trước `shorts-part-2` khi sắp theo chữ, dù số thứ tự trong biên bản dải là đúng.
- **Khôi phục**. Dùng thứ tự dải đã được đệm số trong tên biên bản, sau đó đối chiếu số thứ tự, các khoảng frame và FPS. Chế độ `assemble_only` yêu cầu đủ 16 dải khớp bake gốc rồi bỏ qua toàn bộ job render. [Run ghép EP01](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/51054360551)
- **Ngăn tái diễn**. Test ghép sử dụng 12 thư mục mang đúng tên artifact, có dải 2 và dải 10. Workflow chạy test này trước khi cấp job render. Phải giữ bước kiểm đủ frame sau khi ghép.

## RENDER-002 · Runner hết giờ khi cài Blender

- **Triệu chứng**. EP02 dải 8 và EP03 dải 11 dừng trong bước `Install pinned Blender 5.0.1`. Cả hai tập còn 15 dải đã render thành công. [Log EP02](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/50921593484/job/157197854182) · [Log EP03](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/50921906005/job/157201851840)
- **Nguyên nhân**. Runner lạnh phải tải và cài các gói phụ thuộc hệ thống. Log kết thúc bởi giới hạn 8 phút khi bước cài đặt còn chạy.
- **Khôi phục**. Tăng giới hạn của bước cài từ 8 lên 20 phút, giữ cache và checksum của Blender 5.0.1. `repair_ranges` chỉ chọn dải lỗi của từng tập. 15 dải còn lại của mỗi tập phải khớp bake gốc trước khi ghép. [Run sửa EP02](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/51053728953) · [Run sửa EP03](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/51053731822)
- **Ngăn tái diễn**. Đọc riêng thời gian chờ runner, cài môi trường và render. Kiểm tra cache có được dùng và archive đúng checksum. Khi có lỗi setup, đối chiếu bước thất bại rồi yêu cầu lại dải bị ảnh hưởng trong cùng lô.

## RENDER-003 · Cloud không tải được artifact qua Azure

- **Triệu chứng**. GitHub liệt kê artifact, nhưng yêu cầu tải từ Cloud nhận 403 tại endpoint Azure mà GitHub chuyển hướng sang.
- **Khôi phục**. Workflow `roblox-shorts-review-export.yml` tải artifact trên GitHub Actions rồi lưu bản review và biên bản vào nhánh review riêng để Cloud lấy bằng Git. Track nhạc người dùng vẫn được ghép riêng trong workspace. [Workflow lấy bản review](../.github/workflows/roblox-shorts-review-export.yml)
- **Ngăn tái diễn**. Kiểm được cả hai việc riêng biệt khi bàn giao. GitHub có artifact và môi trường kiểm hình thực sự tải được file.

## RENDER-004 · Push nhiều commit làm thiếu SHA gốc

- **Triệu chứng**. Lượt khôi phục đầu của EP01 dừng ở bước lập kế hoạch với `fatal: bad object`, trước khi tải các dải cũ. [Log khôi phục EP01](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/51053725449/job/157632071110)
- **Nguyên nhân**. Push chứa hai commit mới. Checkout sâu hai commit chứa đầu nhánh và cha trực tiếp, còn `github.event.before` nằm sâu hơn nên `git diff` thiếu đối tượng.
- **Khôi phục và ngăn tái diễn**. Workflow xác nhận SHA gốc tồn tại, chỉ fetch thêm đúng SHA đó khi thiếu, rồi chạy `git diff` và yêu cầu đúng một tệp tập đã đổi. Lượt ghép lại EP01 vẫn dùng 16 dải gốc.

## RENDER-005 · Runner ghép thiếu FFmpeg

- **Triệu chứng**. Lượt ghép EP01 đã tải được 16 dải và qua kiểm thứ tự, rồi dừng tại `FileNotFoundError` khi gọi `ffmpeg`. [Log bước ghép](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/51054100055/job/157633479367)
- **Nguyên nhân**. Job ghép chạy trên runner riêng. Bước thiết lập Blender và FFmpeg của job render chạy ở môi trường khác.
- **Khôi phục và ngăn tái diễn**. Job ghép tự kiểm tra `ffmpeg` và `ffprobe`, cài gói nếu cần và in phiên bản trước khi tải các dải. Dùng lại 16 artifact cũ trong lần ghép EP01.

## RENDER-006 · Dải thay thế nằm ở run khác

- **Triệu chứng**. Dải 8 của EP02 và dải 11 của EP03 đã render thành công ở run bù. Hai run bù vẫn dùng phiên bản job ghép trước khi thêm FFmpeg.
- **Khôi phục**. `assemble_only` lấy 15 dải gốc và đúng một dải thay thế. Kế hoạch so sánh bake của shot theo từng byte và bước ghép từ chối biên bản dải trùng số. Cả ba bản đầu đều ghép đủ 16 dải. [EP01](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/51054360551) · [EP02](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/51057217383) · [EP03](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/51059992560)
- **Ngăn tái diễn**. Dùng ID run của bản ghép đã qua kiểm làm nguồn cho lô sửa sau. Biên bản ghép phải ghi đủ 16 dải và tổng frame theo manifest.

## RENDER-007 · Đồ họa Subscribe dừng vì biến tỷ lệ ngoài phạm vi

- **Triệu chứng**. Bước render dải `loading` dừng với `NameError` khi dịch thanh thời gian và tay bấm. [Run lô sửa EP01](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/51061431784)
- **Khôi phục**. Truyền kích thước màn hình vào dữ liệu điều khiển CTA và render một khung nhỏ ở nhịp tay bấm để xác nhận trước khi gửi hai dải `loading` lên GitHub. Lấy lại dải đạt từ bản đầu và các cảnh đã chỉnh từ lượt lô sửa. [Dải tải EP01](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/51061868782) · [Dải tải EP02](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/51061874280) · [Dải tải EP03](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/51061879238)
- **Ngăn tái diễn**. Kiểm một frame có đồ họa đang chuyển động qua Blender. Khi ghép từ nhiều run, kiểm bake và dùng cặp ID run và số dải để đọc đúng biên bản. Test hồi quy có ba run cùng mang số dải giống nhau.

## QA-001 · Máy và đạo cụ che mất điểm hành động

| Tập và thời gian | Quan sát ở bản ghép đầu | Sửa trong cùng lô |
| --- | --- | --- |
| EP01, 4,2–12,8s và 18,5–25,5s | GAX bị cắt mặt khi nhìn robot. Tay robot rơi ở phía xa GAX, khó thấy nhịp nhặt và gắn. Đoạn song vũ ít đổi trọng tâm. | Cho tay rơi phía gần GAX, cho máy đi xuống theo tay rồi nhấc lên theo cú gắn. Thêm đổi trọng tâm, bước và góc tiến máy theo nhịp song vũ. |
| EP02, 4,27–13,87s và 19,6–25,6s | Bánh rời dừng bên cạnh xe. Thân GAX che xe ở cuối shot trượt. Hai xe và vạch đích khó phân biệt. | Đưa bánh vào trục, bám xe từ bên đối diện và nâng góc ở đích. Đổi màu thân xe đối thủ và sửa hướng đầu xe theo đường chạy. |
| EP03, 4,6–25,57s | Bánh che mặt trong nhiều góc, mốc suýt đổ và nhịp đổi cách giữ còn nhỏ. Các tiếng bước đặt tay chưa khớp lần chân tiếp đất. | Đổi sang góc chéo cho khoảng trống giữa bánh và mặt. Tăng độ nghiêng ở cú suýt đổ, tạo một nhịp đổi lực tay, lấy tiếng bước theo event tiếp đất của rig. |
| Cả ba, 2,7 giây tải trước công bố | Thẻ nền tối chỉ hiện phần trăm. Thiếu vòng tải và tay bấm ở nhịp Subscribe. | Dùng bố cục màn hình dọc sáng màu theo khung mẫu ở 29,90s, 30,73s và 31,57s với đồ họa GAX. Giữ 99% trước khi nút đỏ, thanh thời gian và tay bấm hiện ra. |

Kiểm ở kích thước điện thoại qua các frame ngay trước và sau khoảnh khắc hành động. Xác nhận mặt, đạo cụ và điểm chạm vẫn đọc được. Đối chiếu âm thanh với event trong bake hoặc biên bản cue trước khi ghép.

## Trình tự QA

1. Chạy kiểm thử `python3 -m unittest discover -s roblox_shorts -p 'test_pipeline.py'` và xác nhận danh sách dải render so với kế hoạch.
2. Giữ dải đã xác minh. Gom lỗi của từng tập và theo dõi theo `run`, `job`, `shot` và khoảng frame.
3. Sau khi có cả ba bản ghép, xem hình và nghe tiếng trọn tập. Chỉ chốt lô sửa nội dung sau khi đã xem đủ. Kiểm lại chỗ ghép và lưu run khôi phục ở mục tương ứng.
