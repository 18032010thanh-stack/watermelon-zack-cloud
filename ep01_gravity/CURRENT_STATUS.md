# EP01 — video và workflow đã hoàn tất

EP01 — Ngôi làng có trọng lực đảo ngược đã được render, ghép TTS/âm thanh/phụ đề, kiểm tra theo phạm vi ghi nhận và bàn giao. Workflow được chốt sau final review; EP02 chưa bắt đầu.

## Tệp đã bàn giao

- [EP01_Gravity_Village_VI.mp4](https://chatgpt.com/library?file_id=libfile_2db6c0df642081919ace636de181bdd8&account_id=e3409c54-81bb-463b-a5a1-440d487e3a3a) — bản có phụ đề, 95 giây, 1920×1080, 24 fps.
- [EP01_clean.mp4](https://chatgpt.com/library?file_id=libfile_e239bfb453e48191a26a64e83aaba74f&account_id=e3409c54-81bb-463b-a5a1-440d487e3a3a) — cùng hình và âm thanh, chưa burn phụ đề.
- [EP01_WORKFLOW.zip](https://chatgpt.com/library?file_id=libfile_ca73edd690788191a091f534c87da40d&account_id=e3409c54-81bb-463b-a5a1-440d487e3a3a) — 39 tệp gồm hướng dẫn, QA/bằng chứng, manifest, SRT và credit.
- [EP01_WORKFLOW.md](https://chatgpt.com/library?file_id=libfile_5a9f1b27cf30819197fa455d99c13fe4&account_id=e3409c54-81bb-463b-a5a1-440d487e3a3a) — hướng dẫn có nguồn GitHub được pin và cách tái sử dụng.
- [EP01_QA_REPORT.md](https://chatgpt.com/library?file_id=libfile_7f916933be108191bfe1dc6b6d1c2c7e&account_id=e3409c54-81bb-463b-a5a1-440d487e3a3a) — kết quả kiểm và giới hạn thực tế.

Release receipt: release_receipt.json. Hoàn tất bàn giao lúc 07:34:56 ngày 11/12/2026, giờ Việt Nam.

## Bằng chứng sản xuất

Run G2: https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48631770348 — attempt 2 success. Render HEAD 8dfdfe8e545475cb00c528cf160d9d9ea5b83c19; bake 7ce30512c4fcf0e902b2ac494649bc885ae180a0d154fa1a45e39f6e91e6e9d3. Assembly job 149631668677 success lúc 00:25:04 UTC ngày 11/12/2026. Final artifact 16472153686, ep01-final-2.

Đủ 40/40 clip nguồn đã được kiểm receipt/head/bake/source, checksum/CRC và giải mã đầy đủ. 38 artifact attempt 1 giữ nguyên; chỉ bổ sung hai đoạn 02/24 từ attempt 2 sau lỗi cài runtime vượt timeout 8 phút trước Blender. Cả hai recovery và bốn điểm nối 57→58, 114→115, 1311→1312, 1368→1369 đã PASS. Không dùng lại bản G1 có lỗi đã bị thay thế.

Hai MP4 cuối đúng 95 giây / 2.280 frame / 1080p24, audio AAC 48 kHz; full decode mỗi tệp thành công. Root đã xem 14 ảnh từ MP4 có phụ đề, cùng các ảnh/chuỗi frame nguồn đã ghi nhận; không thấy vấn đề hình ảnh mới có tính chất chặn trong phạm vi đó. Phụ đề 31 cue hiển thị tiếng Việt rõ trong mẫu đã xem. AAC đo −18,39 LUFS / true peak −1,60 dBTP.

Không phát xem liên tục toàn phim hoặc nghe audio trực tiếp. ASR nguồn nhận đủ 14 phần, một khác biệt S10 chưa xác nhận là lỗi TTS. Đây là giới hạn đã nêu trong báo cáo; không có tuyên bố không lỗi tuyệt đối. Không kiểm che mặt bằng phụ đề theo từng frame.

## Phạm vi đã chốt để tiếp nhận lại

Thực hiện trực tiếp trong ChatGPT Chat; code tác giả và V10 giữ nguyên. Mặc định dùng asset nhà có sẵn, chỉ tự dựng nhà khi truyện đòi hỏi đặc biệt. Nội thất/bàn ghế/đạo cụ dùng asset nguồn. Không Modern City mặc định, không lặp nghiên cứu hoặc làm lại tài nguyên đã duyệt. Giọng TTS; phụ đề thêm sau hình và âm thanh.

EP01 đã đóng. Khi tiếp nhận, đọc bộ Master V3 theo thứ tự người dùng đã chỉ định rồi dùng workflow/release receipt hiện hành; các trạng thái pending trong receipt lịch sử thuộc thời điểm trước final review. Không render lại phim đã hoàn tất chỉ vì đọc thấy checkpoint cũ. Tài nguyên, cache TTS và code được dẫn về đúng commit trong workflow. Câu chuyện tiếp theo chưa được triển khai.
