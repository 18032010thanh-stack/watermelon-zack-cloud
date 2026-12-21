# KAY SERIES · Hệ thống sản xuất và thư viện dùng chung

Mỗi tập được giao đi qua sáu giai đoạn. AI giữ một bản nháp trong lúc làm và chốt hồ sơ vào Git sau khi kiểm chứng. Các phiên sau tra trực tiếp hồ sơ theo từ khóa. Mỗi lần chốt thành công, nội dung mới xuất hiện ngay trong kết quả tra cứu.

| Giai đoạn | AI thực hiện | Đầu ra cần ghi |
|---|---|---|
| 1 · brief | Đọc đề bài, giới hạn, nguồn được phép, chuẩn hình ảnh Kay V5 | Mục tiêu và tiêu chí duyệt |
| 2 · reuse | Tra thư viện theo hành động, nhân vật, đạo cụ, camera và lỗi đã gặp | Chọn mục dùng lại, mục cần điều chỉnh, phần phải làm mới |
| 3 · animation | Chia nhịp cảnh, dựng mẫu Madness, nội suy ba rig theo tính cách và tình huống | Action, thông số, trạng thái và tiếp xúc riêng |
| 4 · qa | Kiểm số, render theo nhóm trên GitHub, xem ảnh và clip | Nhận xét hình ảnh, chuyển động, tích hợp và giới hạn |
| 5 · delivery | Mở lại Blender, kiểm video, hash và nguồn | File, run, manifest, checkpoint và quyết định duyệt |
| 6 · archive | Rút kinh nghiệm, phân loại tài sản, chốt hồ sơ và cập nhật AGENTS.md | Phiên bản mới trong records và việc tiếp theo |

## Đã có thể tận dụng

- [Chuẩn EP01](records/EP01-kay_v5-v1.json) giữ bố cục, màu sắc và nhận diện. Tiêu đề, timeline, đạo cụ và thứ hạng thuộc bối cảnh từng tập.
- [Rig và bước chân](records/EP01-p1-v1.json) gồm IK/FK, tiến, lùi, điều tốc và đẩy vật một tay. Dùng bố cục đã sửa ở bản sau.
- [Nhảy và tiếp đất](records/EP01-jump-v1.json) gồm điều khiển độ co, quỹ đạo bay, phục hồi và cách tránh lật khớp.
- [Chạy nối nhảy](records/EP01-run_jump-v1.json) gồm vận tốc tại điểm nối, chia bước theo tầm với và QA bằng ảnh tổng hợp.

## Chốt một lần, tra cứu ở các phiên sau

Chạy từ thư mục gốc bằng Python 3.11+. Ví dụ dưới dùng manifest kỹ thuật có sẵn để minh họa khởi tạo bản nháp.

```sh
python kay_series/library.py find "Gait"
python kay_series/library.py template kay_rig/checkpoints/run_jump/manifest.json > review.local.json
```

AI điền bản nháp theo bằng chứng. Dùng ID dạng EP01-run_jump-v1. Chọn study cho thử nghiệm, episode cho tập đã duyệt. baseline dành riêng cho V5 đã ghim. Khi chốt episode phải ghi nguồn phê duyệt ở approval và xác nhận đã xem ba vòng ở qa.reviewed. Lệnh kiểm dữ liệu và hàm băm. Việc đánh giá nghệ thuật và xác nhận phê duyệt do người thực hiện ghi nhận.

Mỗi tài sản có tên, cách sử dụng và mức áp dụng. reuse là dùng lại trong phạm vi đã kiểm, adapt cần điều chỉnh và QA lại, reference chỉ dùng đối chiếu. Mỗi bài học ghi vấn đề, cách xử lý và phạm vi. Chỉ đưa thành luật toàn series khi chủ dự án xác nhận. Không tự đưa tài sản tham khảo bên thứ ba vào Git.

```sh
python kay_series/library.py close review.local.json
python kay_series/library.py check
```

Chốt lại cùng nội dung an toàn. Nếu cần sửa hồ sơ đã chốt, tăng phiên bản và giữ bản cũ. Lưu manifest trong kay_rig/checkpoints cùng CHECKPOINT.md, video, Blender, PNG, rig-qa.json và các file có trong manifest. Commit hồ sơ đã chốt cùng bằng chứng. CI kiểm thư viện khi push. Lệnh find đọc trực tiếp records, bỏ trống từ khóa để xem toàn bộ. Các bản nháp để ngoài Git.

## Mốc hiện tại

Đã nhập 1 bản chuẩn EP01 và 3 thử nghiệm. Đã kiểm hàm băm bằng chứng cục bộ, đối chiếu mã nhận diện V5 với receipt. Bản chuẩn V5 gốc chỉ lưu định danh. Chưa có tập mới được giao. Việc kỹ thuật tiếp theo là nâng, giữ, thả vật hai tay theo [checkpoint](../kay_rig/checkpoints/run_jump/CHECKPOINT.md).
