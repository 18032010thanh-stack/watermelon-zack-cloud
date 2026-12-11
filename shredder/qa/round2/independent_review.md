# Kiểm tra độc lập — Blender round 2

## Kết luận

**Đạt cổng kiểm tra hình ảnh tĩnh cho đúng ba khung hình đã cung cấp.** Bản render round 2 duy trì phong cách đồ họa phẳng của tham chiếu, bố cục bốn ô, chữ, nhân vật, chi tiết máy nghiền, màu sắc và ánh sáng ở mức rất sát. Lỗi dải màu/mảng màu thô nhìn thấy ở round 1 đã được khắc phục trong round 2.

Kết luận này **không phải** xác nhận toàn bộ 41,8 giây, chuyển động, âm thanh, độ phủ frame, hoặc video final. Chưa có bằng chứng toàn phim trong lượt kiểm tra này.

## Phạm vi bằng chứng trực tiếp

Đã mở và xem trực tiếp các ảnh PNG nguồn và ảnh render dưới đây ở kích thước đầy đủ; tiếp theo xem ba crop phóng 3× đặt nguồn/round1/round2 cạnh nhau.

| Frame index nguồn (từ 0) | Thời gian | Nguồn | Render round2 |
|---:|---:|---|---|
| 240 | 4,000s | `reference/f000240.png` | `shredder/qa/round2/000240.png` |
| 1500 | 25,000s | `reference/f001500.png` | `shredder/qa/round2/001500.png` |
| 1800 | 30,000s | `reference/f001800.png` | `shredder/qa/round2/001800.png` |

Ảnh round1 dùng đối chiếu sửa lỗi: `shredder/qa/round1/000240.png`.

Tất cả ảnh kiểm tra có kích thước1080×1920. Thời gian tính theo frame_index/60.

## Đối chiếu bằng mắt, theo nội dung

### Frame240 — 4 giây

- **Header:** hai dòng `WHO ESCAPES` / `THE SHREDDER?`, shadow đen, màu trắng/cam, nhãn VARKYN và mascot trắng giữ đúng hình, vị trí và độ lớn.
- **MADNESS:** đầu tròn xanh, tay co, chân gập, chi sau tối và vệt đỏ nhỏ trên chân đều trùng vị trí; cáp cam, hộp điện, pallet gỗ, tấm trần nghiêng được bảo toàn. Hai rotor có đúng răng cong, vòng hub, mặt bearing, vít và thanh đỡ.
- **OBSESSION:** scale nhỏ hơn các ô khác được giữ; đầu/tay/chân hồng đúng pose, cáp và mảnh pallet bị nghiền hiện đúng. Không đổi thành một camera chung cho các ô.
- **DISCIPLINE:** tay nối đúng đầu cáp cam; vòng dây cao và đoạn dây cong ra ngoài mép phải giữ hình; chữ `This might jam it.` đọc được và khớp; pallet, vụn kim loại và máy ở mép trái không bị lược bỏ.
- **MOTIVATION:** pose chạy vàng với chi sau tối khớp, pallet đang nghiêng và khung kim loại rơi giữ nguyên; các đường sàn và tấm tường tối bảo toàn.
- **Ánh sáng:** vùng đỏ sau máy và các chuyển sắc tối trên tường mượt hơn round1, gần như không phân biệt với nguồn khi xem thông thường. Không phát hiện khe sáng/đường hở mới giữa các phần dựng.

### Frame1500 — 25 giây

- **MADNESS:** chữ `An exit...?`, vệt thương ở đầu/chân, thanh thép chéo, ánh sáng nêm từ cửa và gradient vàng/đen trong cửa đều khớp. Không mất nét mảnh của bar hoặc viền cửa.
- **OBSESSION:** cận cảnh magenta lớn với cánh tay giơ lên và các vệt tối được giữ. Máy lớn ở mép trái và cửa lớn ở mép phải đúng tương quan; không có lỗi sai scale giữa các ô.
- **DISCIPLINE:** nhân vật nhỏ trước locker, khung giằng, thùng xám và cửa có các thanh ngang mảnh được bảo toàn.
- **MOTIVATION:** nhân vật vàng be, chân bị thương đỏ, tư thế khập khiễng, thanh dưới sàn và cửa đang chuyển trạng thái đều trùng nguồn. Viền trắng cửa bị đứt/gãy ở frame này **đã có trong nguồn**; không đánh dấu nhầm là lỗi render.
- **Header/mascot:** vị trí mascot thay đổi so với4s đã được giữ; không đóng băng mascot vào một ảnh tĩnh.

### Frame1800 — 30 giây

- **INSANITY:** nền đen trong ô trên, nhân vật đen viền lime và vệt đỏ đầu/chân được giữ; các nét viền mảnh không mất. Chữ lớn chỉ đang hiện `INSANIT` cùng phần chuyển tiếp màu xanh ở mép phải **đúng như nguồn ở frame này**; không coi chữ Y chưa xuất hiện là lỗi.
- **OBSESSION/DISCIPLINE:** nhãn kết quả `· 1ST` / `· 2ND` giữ nguyên và đọc được; máy, cửa, panel, vạch vàng/đen và mức tối các ô khớp nguồn.
- **MOTIVATION:** nhân vật đang bò với chân kéo dài, vệt thương đỏ, thùng xanh và chữ `Just a little further...` đều khớp. Mức sáng của cửa và các nét mảnh khung giữ nguyên.

## Round1 → Round2: lỗi đã sửa có bằng chứng

Trong crop phóng3× của vùng ánh đỏ sau máy và tường tối tại4s, round1 có các dải ngang rõ và các mảng cạnh bậc lớn. Những dải này làm vùng glow trông như các hình đa giác phẳng ghép lại. Cùng lỗi xuất hiện trên beam tối và tường phía sau nhân vật xanh.

Round2 đã bỏ sự phân mảng thô có thể nhìn thấy này: vùng glow, bóng tối và biên tường gần nguồn hơn rõ. Nhân vật, cáp và máy vẫn giữ sắc nét, nên không phải sửa bằng cách blur toàn ảnh.

Bằng chứng crop:

- `crop_compare_0.png`: răng máy + ánh đỏ + tường, nguồn / round1 / round2.
- `crop_compare_1.png`: hộp điện/cáp + mảng tường tối, cùng thứ tự.
- `crop_compare_2.png`: đầu/thân/chân MADNESS + beam, cùng thứ tự.

## Số đo pixel bổ trợ

Sau khi xem bằng mắt, đã so sánh toàn bộ pixel RGB8 của từng ảnh render với đúng ảnh nguồn, không resize và không căn chỉnh lại. Các số đo không được dùng thay cho kiểm tra nội dung; chúng giúp xác nhận không có sai lệch vị trí lớn, chi tiết bị xóa hoặc vùng nhỏ lỗi nặng bị che bởi số trung bình.

| Frame | MAE trên mỗi kênh (0–255) | Sai số tuyệt đối lớn nhất trên mọi kênh/pixel | Pixel có bất kỳ kênh nào sai số >1 | PSNR RGB bổ trợ |
|---:|---:|---:|---:|---:|
| 240 | 0,52406 | 1 | 0% | 50,937dB |
| 1500 | 0,52605 | 1 | 0% | 50,921dB |
| 1800 | 0,51654 | 1 | 0% | 51,000dB |

Ở frame240 round1: MAE1,64473; sai số cực đại4; khoảng43,09% pixel có ít nhất một kênh lệch hơn2. Round2 giảm sai số và khắc phục dải màu như quan sát trực tiếp.

Lưu ý: khoảng67–69% pixel round2 vẫn có ít nhất một kênh khác nguồn1 đơn vị. Vì vậy **không được gọi ba ảnh là pixel-identical hoặc bit-identical**. Đây là sai khác lượng tử rất nhỏ và bị chặn tối đa1/255 trên ba ảnh kiểm tra. Mỗi vùng header và mỗi ô đều có sai số cực đại bằng1; không có ô bị bỏ qua bởi phép đo toàn cục.

Số liệu đầy đủ và phân vùng ở `independent_pixel_metrics.json`. Các ảnh `error64x_*.png` là sai số RGB được khuếch đại64 lần để soi; không thể dùng chúng mô tả độ lỗi nhìn thấy ở ảnh thực.

## Phần cần kiểm tiếp trên video hoàn chỉnh

1. Độ phủ và thứ tự đủ2508 frame; không mất frame, lặp nhầm hoặc dùng dữ liệu của frame khác.
2. Sự liên tục theo thời gian: mesh cập nhật mỗi frame không tạo nhấp nháy mới ở vùng tối, nét mảnh hoặc viền chữ. Ba ảnh tĩnh không kiểm được điều này.
3. Các đoạn rủi ro chưa render trong phạm vi bằng chứng này: giật cáp/ngã8–9s, tủ đổ13s, chuyển outline23–25s trọn đoạn, bò qua cửa31s và rotor rời/phá máy37–40s.
4. Chất lượng sau encode video: giữ đúng1080×1920/60fps, mức đen và màu; không thêm banding/blurring từ nén quá mạnh.
5. Âm thanh: thời điểm bắt đầu, độ dài41,8s, đồng bộ tiếng động/nhạc; chưa nghe hoặc đo audio trong vòng này.

## Giới hạn phương pháp kiểm

Đây là kiểm tra hình ảnh đầu ra Blender. Việc không sử dụng texture/video làm vật liệu cần kiểm trong code/.blend/receipt nếu muốn xác nhận kiến trúc; không thể suy ra chỉ bằng xem ảnh. Báo cáo này không đưa ra tuyên bố về giấy phép hay quyền sở hữu nguồn.
