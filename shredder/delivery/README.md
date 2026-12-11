# GHÉP BẢN MASTER RGB KHÔNG MẤT CHẤT LƯỢNG

Bản video xem thông thường SHREDDER_BLENDER_FINAL_1080P60.mp4 không cần ghép.
Hướng dẫn này chỉ dành cho bản MASTER RGB lưu trữ và hậu kỳ.

## Windows — cách nhanh nhất

1. Tải đủ hai file SHREDDER_RGB_MASTER.part001 và SHREDDER_RGB_MASTER.part002.
2. Giải nén SHREDDER_RGB_MASTER_HUONG_DAN.zip vào cùng thư mục với hai file đó.
3. Chạy GHEP_MASTER_RGB.bat. Cần khoảng 1,1 GB dung lượng trống để tạo file master.
4. Chờ thông báo THÀNH CÔNG. File nhận được: SHREDDER_BLENDER_MASTER_RGB_LOSSLESS.mp4.

Hai part là hai đoạn byte của một file, không phải hai video độc lập.
Cần tải đủ cả hai. Tập tin BAT tự kiểm tra SHA-256 sau khi ghép.
Nếu đã có file master đúng, chương trình giữ nguyên. Nếu tên file đã tồn tại
nhưng hash khác, chương trình từ chối ghi đè.

## Cách dùng Python 3

Để các file trong cùng thư mục, chạy: python join_master_rgb.py
Script kiểm tra cả hash từng part và hash toàn file ghép.

## Ghép thủ công bằng Command Prompt

copy /b SHREDDER_RGB_MASTER.part001+SHREDDER_RGB_MASTER.part002 SHREDDER_BLENDER_MASTER_RGB_LOSSLESS.mp4
certutil -hashfile SHREDDER_BLENDER_MASTER_RGB_LOSSLESS.mp4 SHA256

Chỉ dùng lệnh thủ công nếu chưa có file master cùng tên trong thư mục.
SHA-256 chính xác phải là:
72300d2e3cab52e58857ad8fad1f819108e8a8e158adb30fc16e827b0bda7b67

## Chất lượng và âm thanh

Master: 1080 × 1920, 60 fps, 2.508 frame RGB; thời lượng hình 41,8 giây.
Âm thanh: nguyên vẹn 1.803 packet AAC của video tham chiếu, kết thúc 41,865578 giây.
Việc chia và ghép không nén lại, không đổi pixel, không đổi chuyển động, không đổi AAC.
Tổng kích thước: 1,024,307,262 byte. Hai part ghép lại giống chính xác file master đã kiểm tra.
Master RGB dùng H.264 4:4:4 lossless; một số trình phát mặc định không hỗ trợ.
Bản FINAL_1080P60 được cung cấp riêng để xem trực tiếp thuận tiện.
