# Kay V5 · Rig và chuyển động Blender

Bốn rig trong bốn scene Blender, với camera trực giao riêng. Workbench xuất hình 2.5D dạng capsule, đầu tròn, lớp chi gần và chi xa. Workflow trên nhánh bàn giao render các làn ở kích thước gốc, sau đó ghép nhãn Lato Black và header EP01 đã ghim SHA-256 trước khi FFmpeg mã hóa video dọc 1080 × 1920 ở 60 fps. Chọn `jump` để dựng 2,4 giây bật nhảy và tiếp đất hoặc `demo` để dựng 4,4 giây tiến, lùi và đẩy vật.

## Mở và sửa rig

1. Mở `Kay_V5_jump.blend` hoặc `Kay_V5_demo.blend`, chọn scene Madness, Obsession, Discipline hoặc Motivation. Chọn đối tượng `<nhân vật> Rig` rồi vào Pose Mode.
2. Dùng `CTRL_Root`, `CTRL_Pelvis`, `CTRL_Torso`, `CTRL_Head` và các xương `CTRL_leg_target.*` / `CTRL_arm_target.*`. Các đích tay chân nằm trong không gian scene để giữ điểm tiếp xúc khi đổi thân.
3. Với FK, hiện bộ xương `FK Chains`, đặt thuộc tính `IK_leg_near`, `IK_leg_far`, `IK_arm_near` hoặc `IK_arm_far` của armature về 0 và xoay xương tương ứng. Với IK, đặt thuộc tính về 1. Bộ xương `IK Poles` điều khiển hướng gập.
4. Trong Dope Sheet → Action Editor, chọn action `Idle`, `Advance`, `Retreat`, `Jump` hoặc `Demo` cùng tên nhân vật. Các action là các đường cong của xương điều khiển. Dùng `profiles.json` để đổi lịch bước, khoảng cách, độ nâng chân, nghiêng thân và nhịp tay theo nhân vật.

## Tạo và kiểm chứng

Blender 4.x, FFmpeg, Pillow và Lato. Mỗi file giữ năm action của từng nhân vật. Camera và cơ cấu cơ khí chạy theo lựa chọn lúc dựng. Dùng `--performance demo` để có ray đẩy của Discipline. Header và chữ được ghép khi xuất, các camera Blender hiển thị từng làn. GitHub Actions chạy render toàn bộ clip. Chế độ `none` chỉ dựng file Blender và kiểm tra pose đã evaluate, hữu ích khi thử tham số.

```sh
blender -b --factory-startup --python-exit-code 1 --python kay_rig/build.py -- \
  --out output/kay-jump-variant --performance jump --render none --speed 1.25 --stride 0.8 --amplitude 0.7
```

- `jump.py` lấy mốc bật, thời lượng bay ở 60 fps, độ co chân và thời gian hồi phục từ từng profile. Xương hông theo quỹ đạo đạn đạo trong pha bay. Đích tay và chân được điều khiển độc lập.
- `motion.py` dùng giây, mét và hướng mặt +X. Advance có root đi +X. Retreat giữ hướng mặt và đi −X với bộ bước, biên độ và pose tay riêng. Sửa tham số để tạo action mới. Profile mặc định dùng hệ số bằng 1.
- `verify.py` đọc pose đã evaluate của Blender cho từng frame, đo sai số mắt cá, độ trôi giữa hai frame chân trụ, khoảng cách tay tới mặt slider và thử điều khiển IK/FK. Ngưỡng đầu ra là mét trong scene.
- `compose.py` kiểm số PNG của từng làn, metadata đầu ra, timestamp từng frame và decode video. Artifact CI chứa file Blender, MP4, ảnh PNG, QA JSON, render log và manifest SHA-256.

## Giới hạn

Cấu trúc hình ảnh bám vào nguồn Kay V5 đã duyệt. Dữ liệu trích từ MP4 giúp tách chuyển động tương đối với nền, chọn độ nghiêng thân và biên độ hạ người. Tỷ lệ thế giới từ MP4 một góc có sai số. Mức tương đồng hình ảnh cần xem cùng PNG từ bản render mới.

Slider của Discipline chỉ dùng một tay trên ray với gia tốc và giảm tốc mô hình hóa. Các chuyển động tiếp xúc phức tạp, hai tay, va đập, cầu thang, xoay cả thân và thư viện hành động mở rộng còn cần kiểm chứng riêng. Kiểm tra sai số chân dưới mức mô hình trong các đoạn chân trụ, rồi xem riêng timing, tiếp đất và cảm giác lực trên clip. Bản tham chiếu V5, các ảnh gốc và video mẫu ngoài repo không đính kèm trong artifact này.
