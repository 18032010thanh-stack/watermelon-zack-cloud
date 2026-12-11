# Kiểm tra độc lập các frame có PSNR/SSIM thấp nhất

## Kết luận

**Không phát hiện lỗi hình ảnh cần render lại ở bảy frame được chọn.** Bản RGB master giữ toàn bộ bố cục, đường nét, màu, chữ và trạng thái chuyển động của nguồn; mọi kênh RGB tại mọi pixel của bảy frame chỉ lệch tối đa **1/255**. SSIM nhỏ nhất **0,852604** là giá trị đo tái lập được, nhưng giảm mạnh chủ yếu do phép SSIM của FFmpeg nhạy với chênh lệch 0↔1 trong vùng gần đen. Không nên diễn giải con số này thành “chỉ giống 85%”. Bản MP4 tương thích có khác biệt màu ở biên mảnh do mã hóa 4:2:0; RGB master vẫn là bản ưu tiên về độ trung thực.

## Phạm vi và cách chọn

Đọc hai báo cáo `deliverables/SHREDDER_MASTER_QA/final_quality.json` và `deliverables/SHREDDER_QA/final_quality.json`; lấy hai frame PSNR thấp nhất và hai frame SSIM thấp nhất của mỗi bản, bỏ trùng. Tổng cộng **7 frame mới**, tại index **227, 229, 1160, 1164, 1792, 1853, 1863**. Index tính từ 0; thời gian = index/60.

| Bản / tiêu chí chọn | Index | Thời gian (s) | PSNR trong báo cáo (dB) | SSIM trong báo cáo |
|---|---:|---:|---:|---:|
| Master / PSNR | 1160 | 19,3333 | 50,54 | 0,967891 |
| Master / PSNR | 1164 | 19,4000 | 50,54 | 0,967632 |
| Master / SSIM | 1863 | 31,0500 | 50,68 | 0,852604 |
| Master / SSIM | 1792 | 29,8667 | 50,85 | 0,861053 |
| Tương thích / PSNR | 227 | 3,7833 | 42,38 | 0,985538 |
| Tương thích / PSNR | 229 | 3,8167 | 42,38 | 0,985351 |
| Tương thích / SSIM | 1792 | 29,8667 | 43,87 | 0,836858 |
| Tương thích / SSIM | 1853 | 30,8833 | 43,98 | 0,844252 |

Trích đúng index bằng FFmpeg `select`; không đổi fps. Nguồn và bản tương thích giải mã BT.709 limited range sang RGB full range; master giải mã trực tiếp RGB. Đã xem trực tiếp cả bảy ảnh ba cột nguồn/master/tương thích, cùng crop 1080×365 pixel của làn trên ở frame1792 và1863. Kết hợp với kiểm tra trước đó, tổng số frame độc lập đã xem là **47 frame khác nhau**; không đồng nghĩa đã xem riêng từng frame của toàn bộ2508 frame.

## Kết quả xem hình

- **227/229:** dây cáp, vị trí bàn tay/chân, hai rotor, các dải màu và chữ nhãn giữ nguyên. Không thiếu chi, vật thể hoặc sai vị trí tương tác.
- **1160/1164:** cận cảnh nhân vật vàng buồn, câu “All that for nothing...”, nhân vật xanh lục bên thanh kim loại, nhân vật hồng tại tường và nhân vật xanh lam đang chạy đều khớp. Không có dải màu thô như lỗi ở vòng đầu.
- **1792:** nhân vật xanh lục dạng nét viền trên nền đen, nhãn INSANITY, vị trí hai chân và vệt sáng bên trái đúng nguồn. Nhân vật vàng đang bò qua cửa, câu chữ rất mờ cùng cửa và bộ máy vẫn hiện đúng.
- **1853/1863:** nét đỏ trên đầu nhân vật xanh lục, hình dáng bàn tay và đầu, phần chữ chuyển tiếp “TY”, chữ tiêu đề đang biến đổi và nhãn “3RD” của làn vàng khớp nguồn. Các mảnh chữ ở thời điểm chuyển tiếp đã có trong video gốc, không phải lỗi mất font.
- **Bản tương thích:** crop native cho thấy viền xanh lục và đỏ mềm hơn, có khác biệt chroma ở một số pixel sát biên. Đây là suy giảm mã hóa nhỏ thực tế, không phải sai mô hình, camera hay chuyển động. Với bảy frame, sai số tuyệt đối p99 của các kênh là4–6/255; tỷ lệ pixel có bất kỳ kênh nào lệch hơn10/255 là0,268–0,517%; sai số đỉnh cục bộ67–79/255.

## Vì sao SSIM master giảm tới0,852604?

### 1. Không phải sai frame hoặc lỗi đọc thống kê

Đưa riêng PNG nguồn và master đã trích vào cùng phép `format=gbrp` + `ssim` của FFmpeg tái hiện chính xác **1863 =0,852604**, **1792 =0,861053**. Cả hai frame vẫn có sai số RGB cực đại1/255. Như vậy điểm thấp không phát sinh do đồng bộ PTS, lệch index hoặc bộ phân tích log.

### 2. Đối chứng vùng màu đồng nhất

Dùng cùng FFmpeg trên ảnh RGB đồng nhất256×256:

| Cặp ảnh RGB | Sai số mỗi kênh | FFmpeg SSIM |
|---|---:|---:|
| 0 so với0 | 0 | 1,000000 |
| 0 so với1 | 1/255 | **0,092199** |
| 128 so với129 | 1/255 | **0,999970** |

Sai số tuyệt đối bằng nhau tạo điểm SSIM rất khác nhau gần đen. Đây là hành vi đã đo của công cụ/định nghĩa metric đang dùng; kiểm tra này không khẳng định có lỗi trong mã nguồn FFmpeg.

### 3. Đối chứng trực tiếp trên hai frame

Định nghĩa gần đen là `max(source R,G,B) ≤2`. Vùng này chiếm19,810% frame1863 và20,595% frame1792. Mức sáng master tăng trung bình tương ứng0,801 và0,659 trên thang255; sai số lớn nhất vẫn chỉ1.

Tạo **ảnh chẩn đoán riêng**, chỉ đưa những pixel gần đen về đúng giá trị nguồn và giữ mọi pixel khác của master. Kết quả:

| Index | SSIM master thực tế | SSIM ảnh chẩn đoán chỉ khớp lại vùng gần đen |
|---|---:|---:|
| 1863 | 0,852604 | **0,996129** |
| 1792 | 0,861053 | **0,996052** |

Đối chứng này xác nhận phần lớn mức giảm SSIM đến từ chênh lệch lượng tử hóa rất nhỏ trên nền gần đen. **Ảnh chẩn đoán không được đưa vào video hay deliverable.**

Một phép tính float64 độc lập dùng cửa sổ trung bình8×8, C1=(0,01×255)² và C2=(0,03×255)² cho0,976294 và0,980621. Đây là **định nghĩa/thực thi khác**, chỉ hỗ trợ chẩn đoán độ nhạy metric; không thay thế, sửa hoặc che số liệu SSIM ban đầu.

## Quyết định và giới hạn

Giữ video, giữ nguyên báo cáo PSNR/SSIM gốc và thêm giải thích trên. Không phát hiện căn cứ thị giác để render lại bảy frame này. Không điều chỉnh hình chỉ để tăng điểm SSIM.

Kiểm tra này chỉ đánh giá hình ảnh; không đánh giá lại âm thanh hoặc hash container. Agent đóng gói xác nhận không thay đổi file master và chia file theo byte để bàn giao khi cần; agent âm thanh xác nhận remux bản tương thích giữ nguyên encoded video byte-for-byte (bằng chứng riêng: `shredder/qa/final_audio_tail_fix.json`). Vì hình ảnh không đổi, kết quả kiểm tra ở đây tiếp tục áp dụng. Không chạy lại phép đo toàn phim.

## Bằng chứng

- Báo cáo máy đọc: `shredder/qa/final_worst_frame_review.json`.
- 21 PNG chính xác (7 index ×3 bản), bảy ảnh đối chiếu và hai crop native: `shredder/qa/worst_frame_review/`.
- Số liệu pixel/đối chứng: `evidence.json`, `ssim_constant_controls.json`, `single_frame_ssim_reproduction.json`, `nearblack_causal_control.json` trong thư mục trên.
