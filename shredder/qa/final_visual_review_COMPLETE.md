# Kiểm tra hình ảnh độc lập — hoàn tất đối chiếu các đoạn phim

## Kết luận

**Đạt kiểm tra hình ảnh lấy mẫu trên đủ bốn shard và bản RGB master đã ghép. Không phát hiện sai lệch hình ảnh cần render lại.** Các cảnh quan trọng từ mở đầu đến frame cuối được bảo toàn: bốn chiến lược khác nhau, ngã do cáp, tủ đổ/chấn thương, đấm thủng tường, thứ tự thoát1ST/2ND/3RD, chuyển INSANITY, bẩy rời rotor, dùng rotor phá máy và pose kết.

Báo cáo này xác nhận **40 frame khác nhau đã được đối chiếu trực tiếp bằng hình ảnh và pixel**, phân bố từ0 đến41,783333s. Nó không tuyên bố đã xem thủ công từng frame trong2508frame hoặc đã nghe toàn bộ audio. Kiểm đủ số frame, khả năng decode, thời lượng/fps, số đo toàn phim và audio là phần kiểm tổng thể của tiến trình điều phối, cần giữ tách biệt với bằng chứng thị giác lấy mẫu này.

## Phạm vi và các vòng kiểm

1. **Vòng mẫu ban đầu:** xem frame240 của round1; phát hiện banding/mảng màu thô ở glow đỏ và tường tối. Không chấp nhận chỉ vì renderer chạy thành công.
2. **Vòng sửa:** xem nguồn/render round2 tại240/1500/1800 cùng crop3×; xác nhận banding đã được khắc phục, pose/chữ/nét mảnh giữ nguyên. Sai số RGB tối đa1/255 trên cả ba ảnh.
3. **Vòng sản xuất hoàn chỉnh:** đối chiếu23frame từ ba shard đầu, sau đó17frame mới giải mã **từ RGB master đã ghép**, gồm các ranh giới shard và phần kết. Tổng40frame duy nhất.

Ngoài ra đã kiểm định dạng H.2644:2:0 trên ba frame: giữ nguyên bố cục/nội dung nhưng rìa màu hơi mềm hơn RGB. Kết quả codec được ghi riêng tại `shredder/qa/encode_gate/independent_review.md`; không áp số sai số RGB cho bản4:2:0.

## Tệp đầu vào thực tế

Bốn thư mục artifact GitHub:

- `16544487506`: frame0–627.
- `16545141445`: frame628–1255.
- `16543734592`: frame1256–1883.
- `16544753571`: frame1884–2507.

Bản master dùng để giải mã17frame ở vòng cuối:

`deliverables/SHREDDER_BLENDER_MASTER_RGB_LOSSLESS.mp4`

Frame nguồn được trích trực tiếp từ video người dùng cung cấp với đúng index, không dùng JPEG contact sheet làm nguồn đo. Không chỉnh alignment, resize hoặc bù màu trước phép đo.

## Phần kết: quan sát trực tiếp và crop pixel gốc

### 31,0–31,4s: kết thúc đường MOTIVATION, trở lại hành lang

- Frame1860(31,0s): phần chân vàng còn ở cửa, nhãn3RD đã xuất hiện như nguồn; ô trên còn gần nền đen của đoạn INSANITY.
- Frame1872(31,2s): MOTIVATION đã khuất, cửa sáng và nhãn `MOTIVATION · 3RD` giữ nguyên. Ô INSANITY trở lại hành lang và thanh thép. Crop riêng xác nhận gradient cửa, khung trắng, thùng xanh, nhãn kết quả và các chi tiết máy ở mép trái khớp.
- Frame1883/1884(31,3833/31,4s): nhân vật viền lime chuẩn bị cầm thanh; background, scale và tư thế chuyển tiếp đúng nguồn ở cả hai bên ranh giới shard. Không có reset cảnh, black frame mới hoặc ảnh cũ chen vào.

### 32–36s: lần bẩy thứ hai

-32s: INSANITY mang thanh trong hành lang, ba ô dưới tiếp tục giữ kết quả và mức tối.
-34s: thanh chéo tì vào rotor trên, hai chân nhân vật ở tư thế chịu lực; máy vẫn đủ rotor, đinh vít, tay đỡ và ánh đỏ.
-36s: nhân vật hạ trọng tâm bẩy, caption `COME ON!` đúng vị trí/màu. Không mất chi viền mảnh hoặc biến thanh thành đạo cụ không tiếp xúc máy.

### 37–39s: rotor rời và tấn công máy

- Frame2220(37s): rotor trên rời khỏi khung, lộ trục/lỗ đen phía sau; các tay đỡ gãy có mép răng cưa, tia lửa và mảnh kim loại nhỏ vẫn đủ. Thanh thép và tư thế nhân vật đúng góc nguồn.
- Frame2250(37,5s): rotor đã xuống thấp phía trước nhân vật, tay/đầu gối/đường viền lime khớp; thanh thép đổi góc và phần trục trống trên máy được giữ. Crop nguồn/master ở pixel gốc không phát hiện mất răng hoặc hub.
-38s: nhân vật giữ/ôm rotor rời; thanh thép nằm/văng sang phải; máy có chỗ hỏng đúng như nguồn.
- Frame2340(39s): rotor rời va vào cụm dưới, tia lửa trắng/vàng ở điểm tiếp xúc, tay nhân vật, chân chống và thanh thép trên sàn khớp. Đây là hành động phá máy thực sự có đủ các phần hình ảnh, không bị rút gọn thành một khung nổ.

### 40s và frame2507: máy hỏng và kết thúc

-40s: thân máy rách gãy, hai rotor nằm lệch giữa mảnh vỡ, cụm bánh/khớp nhỏ phía trái và caption cười lime đều còn. Nhân vật viền đứng phía phải, vết thương đầu/chân đúng nguồn.
- Frame2507(41,783333s): caption cười đã biến mất như nguồn; máy vẫn hỏng và nhân vật giữ pose cuối. Ba ô kết quả còn đúng1ST/2ND/3RD, header và mascot VARKYN vẫn nguyên. Không thấy kết thúc bị thay bằng frame tĩnh khác, đen thêm hoặc thiếu chi tiết cuối.

## Ranh giới ghép shard

Đã giải mã và xem trực tiếp từng frame dưới đây từ **master đã ghép**, so với nguồn cùng index:

| Điểm nối | Thời gian hai frame | Kết quả ảnh/pixel |
|---|---|---|
| 627→628 | 10,4500→10,4667s | Cả hai đúng source index, không reset pose/camera; maxRGB error1 |
| 1255→1256 | 20,9167→20,9333s | Cả hai đúng source index, mascot/camera từng ô liên tục theo nguồn; maxRGB error1 |
| 1883→1884 | 31,3833→31,4000s | Cả hai đúng source index, đoạn trở lại hành lang không bị nhảy shard; maxRGB error1 |

Đây là bằng chứng đúng hai phía mỗi điểm nối, không thay phép đếm toàn bộ frame của bộ kiểm kỹ thuật.

## Tóm tắt số đo trên mẫu

- **40frame duy nhất** qua hai phần kiểm sản xuất.
- Mọi frame được đo có **sai số tuyệt đối RGB cực đại1/255** so với nguồn cùng index.
- Mọi frame có **0pixel vượt sai số1 trên bất kỳ kênh nào**.
- MAE toàn tập mẫu nằm trong khoảng **0,452254–0,546140** đơn vị trên thang0–255.
- Riêng17frame giải mã từ master cuối: MAE0,452254–0,545668; max1 ở mọi frame, gồm sáu frame ranh giới và frame cuối.

Các chỉ số này hỗ trợ kết quả xem hình: không có vùng nhỏ bị lỗi nặng, nét/đạo cụ bị mất hoặc dịch khung trong các mẫu. Vẫn tồn tại khác biệt lượng tử1đơn vị nên không gọi kết quả bit-identical/pixel-identical nguồn. “RGB lossless” mô tả việc bảo toàn ảnh render trong mã hóa master.

## Danh sách đủ40frame đã kiểm

`0,120,240,300,360,480,510,600,627,628,720,750,780,840,900,990,1020,1140,1200,1255,1256,1320,1440,1500,1560,1680,1800,1860,1872,1883,1884,1920,2040,2160,2220,2250,2280,2340,2400,2507`.

## Bằng chứng và phạm vi còn tách riêng

- Phần0–30s: `final_visual_review_PART1.md`; dữ liệu/ảnh ghép tại `independent_part1/`.
- Phần kết/master: `independent_complete/metrics.json`, ba `pair_sheet_*.jpg`, các crop `critical_rotor_release.png`, `critical_rotor_ground.png`, `critical_attack.png`, `critical_wreck.png`, `critical_last_frame.png`, `critical_motivation_exit.png`.
- Chất lượng PNG mẫu đã được xem bằng mắt; hình crop phóng không được dùng thay ảnh gốc khi nhận xét độ lỗi nhìn thấy thông thường.
- Báo cáo không xác nhận bằng mắt mọi2508frame, không xác nhận nghe audio thời gian thực và không xác nhận riêng MP44:2:0final hiện còn đang encode lúc kiểm.
- Không phát hiện vấn đề cụ thể yêu cầu render lại. Sau khi bộ kiểm kỹ thuật toàn phim của điều phối hoàn tất, kết quả thị giác này hỗ trợ chốt bản RGB master và bản xem tiện dụng, với chất lượng hai định dạng được mô tả riêng.

Không đưa ra tuyên bố về giấy phép hoặc quyền sở hữu video nguồn.
