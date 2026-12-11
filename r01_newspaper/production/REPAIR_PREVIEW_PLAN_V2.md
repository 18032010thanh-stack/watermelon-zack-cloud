# R01 — kế hoạch thực hiện bản sửa tới mốc ảnh preview

Ngày 11/12/2026. Người dùng đã duyệt đặc tả sửa đầy đủ và yêu cầu làm đến khi có ảnh preview để xem. **Chưa được làm video final trước khi người dùng xác nhận chất lượng ảnh.**

## Quyết định có hiệu lực

- Cảnh bể phải làm lại theo nguồn: bể nhỏ viền gỗ, cậu bé ngoài mép, sân/cây/nhà/đồi; bỏ hồ làn dài và chuyển động nhảy xuống nước. Một nhận xét trước đó rằng phần nước ổn không cho phép giữ chi tiết sai nguồn.
- Sửa toàn bộ phạm vi đặc tả V1, bao gồm các lỗi dùng chung lan sang những shot khác. Giữ tài nguyên có ích, sửa lựa chọn và cách dùng; không tự mở truyện mới.
- Dùng code tác giả và V10 hiện có, sửa adapter dự án. Chọn/tái dùng asset nhà/nội thất/đồ nhỏ phù hợp; tạo/chỉnh các phần đặc biệt của truyện theo ngoại lệ đã duyệt.
- Preview là ảnh render thực. Không dùng ảnh nguồn hoặc ảnh tạo khác thay cho bằng chứng scene đã sửa.

## Thực hiện

1. Ngoại cảnh: thay lớp mặt tiền phẳng bằng khối asset, sửa sân/hàng rào và hướng máy08; cửa hàng có hàng hóa nằm trên kệ; dựng lại bể và hậu cảnh; thời tiết mưa/đường/bus/tòa thị chính.
2. Nội thất: giữ phần lớp học dùng được; sửa cast, chất liệu, ánh sáng và framing; đúng bàn/ghế/cốc, máy in và hướng giấy.
3. Proof: phố mở đầu, pha bánh ngã, van/cửa xả và tuyến nước; loại giao cắt với sân khấu, đổi trạng thái khô→ướt.
4. Tích hợp camera/pose/prop trong timeline và bake; kiểm các ảnh rủi ro trước.
5. Xuất preview bao phủ118 đơn vị dựng hiện có (100 scene story và18 góc trong ba proof). Một số góc có thêm frame sự kiện cần kiểm. Số118 là cách chia của production, không chứng nhận số shot vật lý của video nguồn.
6. Kiểm ảnh thật ở kích thước đủ xem; sửa lỗi còn thấy. Bàn giao ảnh riêng, bảng theo truyện và đối chiếu các lỗi cũ.

## Render

- Dùng workflow riêng `r01-preview-repair.yml`, chỉ bị kích hoạt bởi `preview_review_config.json`.
- Mọi job dùng `frame_list`, `assemble=false`, `final_video_authorized=false`; không encode/ghép phim.
- Nhóm nhiều scene vào một runner để dùng lại cài đặt/runtime V10; mỗi scene vẫn dùng render_job.py và receipt riêng.
- Renderer gốc Blender5.0.1, author pin và identity giữ nguyên. Native resolution dự kiến1080×1920, preview24; điều chỉnh chỉ khi số đo/canary thực tế cho thấy cần, ghi đúng settings đầu ra.
- Không gọi ảnh đạt chất lượng chỉ vì render/encode/hash thành công. Gate người dùng áp dụng cho video final.

## Kết quả cần bàn giao

Ảnh preview bản sửa, contact sheets, ảnh đối chiếu nguồn–mới, danh mục shot/phiên bản và vấn đề còn lại. Tiếp tục dừng trước video final để người dùng đánh giá hình.
