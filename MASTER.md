# KAY SERIES — BÀN GIAO EP01 KAY V5
**Ngày bàn giao: 21/12/2026 (UTC+7). Trạng thái: nghiên cứu nền tảng, chưa sản xuất tập mới.**

Mở `01_BASELINE/KAY_EP01_V5_SILENT.mp4` trước tiên. Đây là V5 đã duyệt, không phải ảnh render geometry nguyên thủy. Đọc tiếp `CHECKPOINT.md`, `PRODUCTION_KNOWLEDGE_MASTER.txt`, `TECHNIQUE_REGISTRY.json` và `KAY_START_NEXT_CHAT.txt`.

## Tài liệu và quyền truy cập
- Repository: https://github.com/18032010thanh-stack/watermelon-zack-cloud
- EP01 geometry: https://github.com/18032010thanh-stack/watermelon-zack-cloud/tree/6df3c353c2d5517db0642f2de7d1e82e516aacc5
- V5 chính thức: https://github.com/18032010thanh-stack/watermelon-zack-cloud/tree/6d008807fc4de4b1bc48672c05f0726e315e67a4
- Render gốc: https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48823917685
- V5: https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48963333215
- Mascot: https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48957247690
- Nhánh smoke-test đã tạo trong cuộc trò chuyện: https://github.com/18032010thanh-stack/watermelon-zack-cloud/tree/kay-ep01-runtime-check-20261213
- Run smoke-test: https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/49086282553

## Nội dung gói
Các đường dẫn thư mục dưới đây thuộc ZIP bàn giao riêng (không phải cấu trúc thư mục của nhánh GitHub). Bốn tài liệu và prompt được mirror tại root của nhánh này; source EP01 nằm tại hai commit đã pin.

- 01_BASELINE: bản MP4 chính thức, 1080×1920, 60fps, 2.508 frame, 41,8s, không audio.
- 02_EVIDENCE: ảnh V5 thật, ảnh render gốc để đối chiếu, 7 contact sheet/84 mốc hình 0,5s, ảnh đo đầu, kết quả thử nghiệm phục hồi geometry.
- 03_SOURCE: snapshot giới hạn theo đúng commit, đường dẫn nguyên bản; có checksum Git blob. Không phải clone toàn bộ repo; không chứa EP02.
- 04_GITHUB_ARTIFACTS: các thành phần artifact còn truy xuất được, receipt, ảnh QA, mascot Blender; xem inventory thực tế.
- 00_HANDOFF: manifest nguồn, tình trạng artifact, xác minh dữ liệu.
- 05_TOOLS: tiện ích kiểm tính toàn vẹn gói bàn giao, không phải pipeline animation mới.

## Ranh giới
Không đọc EP02 THE DRILL hoặc các phương án R1–R7, không mở nội dung vendor của dự án khác, không lấy nguồn ngoài EP01 nếu chưa được phép. Khi đọc GitHub, luôn pin commit/path, không quét toàn repo. Tiếp tục trên một nhánh độc lập; bảo toàn commit V5. Nguồn tham chiếu có thể thuộc bên thứ ba: đây là bàn giao riêng cho chủ dự án, không cấp lại quyền phân phối công khai, không tự công bố asset dẫn xuất.

## Cách tiếp quản nhanh
1. Xem V5 và contact sheets; dùng V5 để duyệt chất lượng đầu ra; EP01 gốc để học kỹ thuật.
2. Không lập lại các bước kiểm tra môi trường đã chạy thành công. Dùng pipeline sẵn có; chỉ xử lý lỗi phát sinh thực tế.
3. Khai thác chuyển động, phân lớp đồ họa và tương tác độc lập từ nguồn/dữ liệu sẵn có. Phục hồi cái có, nghiên cứu cái thiếu.
4. Chỉ render microclip kiểm chứng kỹ thuật chưa có khi được giao triển khai; render Blender/GitHub, gửi ảnh sớm, QA 3 vòng. Chưa tự triển khai nội dung tập mới.
