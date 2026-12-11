# R07 — kiểm bản Blender đã ghép chung

## Trạng thái chính xác

Đây là lượt kiểm nội bộ, chưa phải video final và chưa đạt độ giống mẫu.
Nguồn có 26.754 khung hình, 30 fps, 891,8 giây. Bản mã này có 7.640 khung
hình trong các khoảng đã viết chuyển động bằng mã (254,67 giây). Chỉ 911
khung hình liên tục đã được render và xác minh trên GitHub qua R06 trở về
trước. Không cộng ảnh kiểm riêng lẻ vào thời lượng phim đã render.

Không có ảnh AI, ảnh nền sinh bằng AI, video nguồn đặt lên mặt phẳng, hoặc
khung video mẫu dùng để lấp đoạn thiếu. Các cảnh cận bàn tay và khán đài cố
định dùng mesh/curve có chiều sâu nông, vẽ theo quan sát nguồn, không phải
texture từ MP4. Các cảnh có camera di chuyển dùng nhân vật và bối cảnh 3D.

## Phạm vi render

R07 có16 task,229 khung:143 khung chuyển động thực và86 ảnh kiểm tại điểm
cắt/nguy cơ. Các đoạn liên tục là510–526,782–811,18995–19090. Ảnh và chuyển
động đều960×540,30fps,Cycles CPU16samples; đây là độ phân giải kiểm, không
phải bản1080p cuối. Request không trùng khung giữa các task.

Runtime production là Blender5.0.1 theo archive đã khóa. Source lock V10
vẫn là b5d3ff6b1523d6359217b9a5a182f50ab5b4d3aa;5file core được kiểm nguyên
vẹn. Các pin workflow không đổi. Không giả định runner có GPU.

## Những bản mã được ghép

- Opening R10: đĩa lao về trái/tiền cảnh rồi ra ngoài234; pose mắt nhìn
  xuống262/282 và mở272 bằng mesh native,6ảnh local/fresh khớp từng pixel.
- Shared anatomy R03: áo cổ U cong, mắt/viền tím theo camera, đường cơ bám
  bề mặt tay; còn sai hình học/giải phẫu ở một số tư thế.
- Q03 R06: phần đối thủ mở rộng tới2393, có camera tiến gần và các nhân vật
  quay lưng/bước đi. 2370 không phải điểm cắt.
- Cuff R07: sửa tay nắm, các ngón mở lần lượt, phác họa tan thành hạt; còn
  sai độ dày vòng, bản lề, góc và chuyển động rơi.
- C05 R10: bắt đầu3326; nối4khung cùng chuyển động bậc đá, sửa sách/lò,
  tiếp đất, camera cận thầy và tư thế đứng cuối cảnh.
- C06 R09: nối tiếp tư thế đứng4530–4595, giữ mắt trong đường bao đầu;
  các góc khác kế thừa bản cảnh tập luyện đã kiểm cục bộ.
- Train: khán giả bằng hình học có đầu/tay/áo, thêm chi tiết toa tàu,
  sửa đường ray và góc xuất hiện đầu đoạn, tương thích màu da camera.
- Results: reset đầy đủ visibility và thông số camera theo từng frame;
  lỗi dải kim loại tự hiện sau chuyển màu đã được sửa.
- School: sân trường, cửa mở, nhóm học viên và các pha mưa/tuyết bằng
  hình học; thời điểm pha nội bộ vẫn cần đối chiếu chuyển động.
- Awards: sửa nền trường dài, màu áo/da, chớp mắt18925–18931, chuyển động
  tiến phải, khán đài trái và tay trọng tài chỉ về bục.
- Award inserts: bàn tay/miếng kim loại có mesh biến dạng, cạnh thẳng,
  bóng và hoa văn procedural theo Object coordinates. Generated coordinates
  trước đó làm hoa văn lệch khi mở shape keys; raw failure vẫn được giữ.
- Award crowd: cờ có biến dạng và camera chuyển xuống; hình người/cờ vẫn
  đơn giản hơn mẫu, chưa duyệt hình ảnh.

## Quy tắc mã và file Blender

Mỗi module cung cấp build_scene, evaluate(ctx,source_frame),
bake(ctx,source_frame+1),finalize(ctx). evaluate phải cho cùng hình ở cùng
frame bất kể frame trước. Camera, visibility, hình học biến dạng, màu
material có thay đổi và quỹ đạo đạo cụ đều phải có dữ liệu native trong
file .blend; không cần chạy lại generator để xem animation đã lưu.

Results và awards ghi visibility tại bước finalize thay vì chèn key lên
hàng nghìn object ngay mỗi lần lấy mẫu. Mọi dữ liệu visibility vẫn được
capture. Bản kiểm native cũ dùng cách ghi trực tiếp được giữ với đúng hash
cũ; GitHub phải kiểm mở lại chính bản mới, không kế thừa một chữ PASS chung.

## Ba vòng kiểm và giới hạn bằng chứng

1. Hình ảnh: so cùng frame với MP4, kiểm vị trí/kích thước đầu, silhouette,
   môi/mắt/ngón tay, đạo cụ, bảng chữ, nền, ánh sáng và bố cục. Không tự đặt
   phần trăm giống. Tất cả scene hiện vẫn có lỗi hình ảnh chưa khắc phục.
2. Chuyển động: kiểm thứ tự frame bất kỳ, mở lại .blend trong process mới,
   so geometry/visibility/camera/material và ảnh native. Sau đó xem clip ở
   tốc độ thật/chậm để kiểm tiếp xúc, trượt chân, các nhịp biểu cảm và camera.
   Native đúng kỹ thuật không chứng minh chuyển động giống nguồn.
3. Bản ghép toàn phim: chỉ thực hiện sau khi đủ mọi khoảng timeline; kiểm
   gaps/duplicates,30fps/1080p,giải mã toàn bộ,tiếng Anh đồng bộ và189khung
   đen cuối. Vòng3 cho toàn bộ891,8giây chưa hoàn thành.

## Lỗi hình ảnh ưu tiên còn mở

| Phần | Lỗi quan sát | Bước sửa |
| --- | --- | --- |
| Opening | Đã sửa quỹ đạo/mắt; còn sai ribbon, chalk, silhouette và nền | Kiểm R10 trên GitHub rồi sửa đúng phần còn lệch |
| Cuff | Mây tròn rời, tay/vòng và hạt chưa khớp | Sửa cloud curve, ngón, độ dày và release orientation |
| Training | Cận tay677, tan xe1196, camera/tư thế1326 sai | Đo lại khung nguồn rồi sửa đúng shot |
| Q03 | Cờ1714 rời tay; sprinter1649 chưa profile; hanging chân/tay sai | Khóa tay vào cán, chỉnh góc và tỷ lệ khớp |
| C05 | Canopy3455, shadow/contact3778, profile mặt4195 | Sửa hình học/camera và bóng dựa trên khối thật |
| C06 | Màu/nền/giải phẫu còn khác, chuỗi dài chưa render liên tục | Gate hình trước fullmotion |
| Train | Tỷ lệ/ánh sáng/camera và mật độ khán giả còn khác | So từng cut và nhịp kéo |
| Awards | Mặt trọng tài, chi tiết áo/ngón, hoa văn/bóng còn gần đúng | Source-matched refinement sau actualGH |

## Phần còn thiếu

Các khoảng chưa có bản dựng ổn định trong release này là[2393,3326),
[6984,7980),[8190,17712),[19091,26754). Cảnh rời học viện đầu tiên đang
được dựng trong nhánh làm việc nội bộ. Tuyệt đối không đặt nhãn final,
không lấy video mẫu hoặc giữ hình để giả đủ thời lượng.

Âm thanh tiếng Anh gốc chỉ được ghép riêng sau khi tải và kiểm các artifact.
MP4 nguồn và audio gốc không được đẩy lên repository công khai.
