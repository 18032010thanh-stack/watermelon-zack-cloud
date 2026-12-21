# CHECKPOINT — trạng thái bàn giao
## Đã làm trong cuộc trò chuyện
- Đọc mã nguồn cụ thể EP01 geometry, Kay V5 restyle/assemble, mascot, workflow, timeline và QA tại các ref đã khóa. Bản bàn giao bổ sung snapshot trực tiếp và Git blob SHA.
- Tải/xác thực 4 shard RGB lossless gốc (tổng 2.508 frame), V5 và mascot trong phiên nghiên cứu trước. Toàn bộ timestamp V5 đã kiểm đúng 60fps; bốn shard gốc từng được kiểm SHA/receipt/PNG; thử giải mã độc lập toàn bộ vượt timeout, không tuyên bố PASS toàn bộ decode.
- V5 đã trích 84 mẫu 0,5 giây (7 contact sheet); phân tích bố cục, nhịp kể, four lanes. Đo silhouette/đầu trên frame 0 bằng threshold, không phải rig hoặc đo đầy đủ toàn phim.
- Biên dịch region_bake.cpp gốc (Git blob 53d491da1383426d92fbea56289a1ab958f55d85) và chạy trên 4 PNG RGB gốc: frame 0,900,1560,2400, tolerance 0/1; coverage PASS; sai số max 0/1. Kết quả gốc lưu tại 02_EVIDENCE/recovery_test.json. Các cache khôi phục thực nghiệm và 4 PNG nguồn không còn trong workspace hiện tại; không đánh đồng với 3 cache gate nguyên bản còn trong Git.
- Smoke-test Blender GitHub run 49086282553: frame 240 gốc (1080×1920, 241045 vùng, 1,809s render, ~1m42s workflow theo báo cáo trước). Đây KHÔNG phải V5; ảnh chỉ để đối chiếu, không phải nghệ thuật mới. Lần chạy này là kiểm tra thừa; không lặp.
- V5 MP4 đã bảo toàn từ Library, không audio. Kiểm tra media hiện tại ở 00_HANDOFF.

## Chưa làm / không được hiểu nhầm
- Chưa phục hồi chuỗi pose, rig độc lập của bốn nhân vật, thư viện motion, camera độc lập, rig máy móc, vật lý, FX và sound design.
- Chưa có microclip animation độc lập mới, chưa dựng tập mới. Không có kết quả nghệ thuật mới được duyệt.
- Không có toàn bộ cache 2,01 GB QMS2 ban đầu (từng tạo tạm). Bốn shard gốc đã hết hạn/không còn trong listing Actions ở ngày bàn giao; cần bản sao đã lưu của chủ dự án nếu muốn full lossless. Không lấy EP02, không lấy nguồn tham chiếu bên ngoài.
- Bản cuối V5 không chứa âm thanh; tài liệu assembly gốc ghi nhận AAC 1.803 packet stereo 44,1kHz nhưng track âm thanh không được cung cấp trong bản hiện có.
- Không được coi source snapshot là runnable hoàn toàn: workflow gốc cần request/secure payload/render-control dependencies và đầu vào đã hết hạn; V5 workflow phụ thuộc 4 shard đó. Repo chính vẫn là nơi authoritative, không nhân bản toàn bộ repo.
- Quyền tái phân phối tài nguyên tham chiếu chưa xác minh; phải kiểm trước khi công bố hoặc sử dụng lại.
- Không tự suy ra đề bài cầu thang/nhân vật đen là chính nội dung THE SHREDDER Kay V5. Người dùng yêu cầu hai rig tiến/lùi khác nhau và cầu thang ở hướng phát triển; cần làm rõ khi giao tập mới. Không mở dự án ngoài phạm vi để giải quyết nhầm lẫn.

## Bước tiếp theo khi được giao thực thi
Ưu tiên trích chuyển động/camera từ V5 và dữ liệu EP01 có sẵn. Bắt đầu trực tiếp công việc, không kiểm tra môi trường định kỳ, không viết thêm đặc tả tổng thể. Nghiên cứu silhouette, khớp, tiếp xúc, vận tốc tương đối sàn, cadence, trọng tâm, trạng thái; đánh dấu occlusion/độ tin cậy. Tạo rig/motion điều khiển được bằng phương pháp phù hợp, sau đó kiểm chứng ngắn tại GitHub, so với V5. Đồ họa và tương tác nghiên cứu đồng thời. Không dùng AI tạo ảnh, không Kaggle, không tự tạo âm thanh bằng code. Chưa làm tập mới nếu chưa được giao.

## Chỉ tiêu QA
V1 hình: silhouette, tỷ lệ, nét, color, vật liệu, chiều sâu, bố cục V5.
V2 motion: nhịp độ thay đổi theo tình huống; chân không trượt, điểm tiếp xúc chính xác, trọng lượng, phản lực, quán tính, pose chuyển tiếp.
V3 tích hợp: logic nguyên nhân–hậu quả, camera từng làn, cảm xúc, cao trào, đồng bộ sound khi có nguồn hợp lệ. Không dùng chỉ số kỹ thuật thay cho đánh giá nghệ thuật.
