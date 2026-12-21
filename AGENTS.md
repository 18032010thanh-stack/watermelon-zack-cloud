# KAY SERIES · EP01 Kay V5

Áp dụng cho công việc Kay trên nhánh kay-v5-rig-motion-codex-handoff-20261221.

- Hệ thống sản xuất nằm ở kay_series/README.md. Trước khi làm, tra đúng hạng mục bằng `python kay_series/library.py find "từ khóa"`. Ưu tiên dùng lại, điều chỉnh theo phạm vi đã kiểm. Khi hoàn tất mỗi tập hoặc microclip, tự lập hồ sơ 6 giai đoạn, ghi tài sản, lỗi, cách sửa, phạm vi áp dụng, bằng chứng và việc kế tiếp. Chạy `close` rồi `check` theo README và commit hồ sơ cùng checkpoint. Chỉ ghi tập hoàn thành khi có phê duyệt thực tế. Giữ luật bắt buộc tách biệt với kinh nghiệm theo cảnh.
- Tiếp quản từ kay_rig/checkpoints/run_jump/CHECKPOINT.md và mục việc tiếp theo. Cập nhật đường dẫn này mỗi lần có checkpoint mới. Chỉ đọc phần nguồn liên quan. Dùng KAY_CODEX_RIG_MOTION_HANDOFF.md cho phạm vi và nguồn đã ghim. Không quét repo, nghiên cứu EP02, R1–R7, lặp smoke-test hay render lại EP01. Bảo toàn baseline, tài sản đã duyệt và nhánh mặc định.
- Giữ nguyên phong cách Kay V5, header 05, Lato, bảng màu, tỉ lệ và bố cục. Không AI tạo ảnh, không tự sản xuất tập mới.
- Làm một mẫu chuyển động trên Madness. Nội suy sang ba rig độc lập theo tỉ lệ, tính cách, nhịp, trạng thái và điểm tiếp xúc riêng. Kiểm từng nhân vật, tiến và lùi riêng. Tránh vận tốc đều.
- Tiết kiệm token bằng cách tự động hóa, gom các phép kiểm tương thích và chỉ đưa tóm tắt hoặc lỗi vào hội thoại. Lưu log đầy đủ ra file. QA số trước khi render. Mọi tác vụ nặng và render video chạy trên GitHub Actions. Chờ workflow hoàn tất, tránh polling dày. Xem contact sheet trước, chỉ mở rộng ảnh khi có lỗi.
- QA ba vòng hình ảnh, chuyển động và tích hợp. Kiểm artifact, hash, thời gian khung và file Blender có thể chỉnh. Chỉ ghi kết quả có bằng chứng. Tự sửa lỗi trong phạm vi. Báo cáo ngắn kèm sản phẩm, checkpoint, giới hạn, việc kế tiếp hoặc lý do bị chặn.
