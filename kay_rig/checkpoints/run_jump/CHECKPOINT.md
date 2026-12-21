# Kay V5 · Chạy, lấy đà, bật nhảy, tiếp đất và chạy tiếp

Mẫu Madness dùng chung các pha. Ba rig còn lại nội suy thời điểm bật và điều chỉnh theo tỉ lệ xương, sải, nhịp tay chân, độ co và thời gian phục hồi trong profiles.json. Mỗi rig có 6 action. Chọn Run_Jump trong Blender. Lệnh dựng dùng --performance run_jump. Nguồn render 3f84ccd5968ce1061b10b661094c91aedd8c2dae.

- Hình ảnh. Kiểm 7 PNG với header đã duyệt, màu chấm nhãn, lề, đáy và khoảng cách 4 làn. Đã xem bố cục ở frame 89.
- Chuyển động. Đã xem 28 pose trích từ MP4. Madness, Obsession, Discipline, Motivation lần lượt tiếp đất ở frame 108, 112, 113, 133. Chênh vận tốc ngang của root giữa hai bước thời gian tại hai điểm nối tối đa 0,0365 m/s. Trôi chân trụ giữa hai frame dưới 0,002 mm trong scene. Bản thử tốc độ 1,25, sải 0,8, biên độ 0,7 đã kiểm bằng Blender.
- Tích hợp. Đã mở lại file từ Actions với 24 action và 4 camera. Video 1080 × 1920, 60 fps, 204 frame liên tục. Header, nhãn và ánh hắt được ghép sau khi render từng làn. Cơ cấu và ánh sáng là phục dựng. Chưa nghiệm thu ngang V5 cho toàn cảnh.
- [GitHub Actions 50824385116](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/50824385116) · Artifact 17448590577 · SHA-256 ZIP fba84185054bfb4f5440a585477bae2a373d2b2925671b507afd49830eb506a7. Kiểm lại bằng `python kay_rig/qa/review.py kay_rig/checkpoints/run_jump`.

## Tiếp theo

Dựng một action nâng, giữ, thả vật có hai điểm nắm trên Madness. Nội suy cho ba rig còn lại. Đo sai số hai tay, thời điểm nhả, vận tốc vật và phản lực khi chạm sàn. Giữ nguyên V5 và gom QA vào một job. Hai video tham khảo bổ sung vẫn chưa được cung cấp.
