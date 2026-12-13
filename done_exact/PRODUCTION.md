# Done Is Better Than Perfect

## Chuẩn hình ảnh và âm thanh

Dùng đúng video AYezsLmT9Js đã cung cấp. Track hình dọc 1.440 × 2.560 ở 30 FPS, 1.104 frame, dài 36,800 giây. Track AAC stereo 44,1 kHz bắt đầu cùng hình và dài 36,873288 giây. Giữ phần đuôi audio khoảng 73 ms và giữ nguyên thứ tự packet. Frame trong tài liệu tính từ 0.

Mặt sàn tối phản xạ trăng, tên lửa, hai nhân vật và ánh sáng vàng của giàn phóng. Mép phản xạ dưới đường chân trời phải khớp với các vật đang di chuyển phía trên. Nền gồm skyline tím đen, đèn công nghiệp nhỏ, trăng sáng và vùng trời xanh đậm. Action Taker đứng bên trái cạnh cụm thiết bị thay đổi qua từng lần thử. Perfectionist ở bên phải, cạnh mẫu tên lửa lớn thân trắng, cánh đỏ và cửa tròn. Cả hai là nhân vật dạng que màu trắng, đọc được qua nhãn và tư thế. Giữ độ nét của nhãn, silhouette và thanh giàn kim loại trong các cảnh có khói.

| Frame kiểm tra | Thời điểm | Dấu hiệu cần đối chiếu với video gốc |
| --- | --- | --- |
| 0, 25, 105, 165 | 0–5,50 s | Bố cục hai nhân vật và hai vị trí phóng, các lần thử ngắn, phản ứng sau khói và cung bay thấp ở trái. |
| 233, 310, 386 | 7,77–12,87 s | Lửa đẩy hẹp và vệt khói kéo dài, máy quay nâng theo quỹ đạo rồi trở lại giàn, mây khói còn che một phần nền. |
| 451, 527 | 15,03–17,57 s | Nhân vật bám/đứng trên mẫu đang bay, thân nghiêng, khói tạo cung lúc quay đầu và ánh vàng cam khi va chạm. |
| 608, 687 | 20,27–22,90 s | Phóng lên, dù sọc đỏ trắng bung ở vùng trời bên phải, hình nhân tách khỏi thân và lóe sáng trên mặt sàn. |
| 754, 842 | 25,13–28,07 s | Số 6 đọc được trên thân, phân đoạn tách và vệt phụt, giữ nhịp chuyển từ cận giàn phóng sang góc cao hơn. |
| 930, 1020, 1070, 1103 | 31,00–36,77 s | Số 7, phóng thẳng, máy quay mở rộng, skyline nhỏ dần, cột khói nối đến căn cứ và đúng điểm cắt cuối. |

## Chuyển cảnh và nhịp dựng

Các mốc dưới đây đọc từ mẫu hình cách 0,5 giây. Dùng chuyển động và nhịp chính xác của frame nguồn khi render.

| Thời gian gần đúng | Diễn biến và chuyển động máy quay |
| --- | --- |
| 0–3,5 s | Tên lửa nhỏ lửa vàng dựng lên từ bệ trái, lượn ngang rồi rơi. Vụ nổ đầu nằm sát sàn. Máy quay giữ được cả nhân vật phải và phản chiếu của họ. |
| 3,5–7,5 s | Lần hai tăng độ cao cung bay. Vệt khói cong sáng và lóe trắng trước khi chuyển sang lửa cam. Action Taker lùi người, Perfectionist tiếp tục thao tác bên thân trắng. |
| 7,5–12,5 s | Lần ba bay vượt đỉnh giàn. Máy quay kéo lên và mở khung để thấy cung bay, rồi trở về sàn khi thân rơi và nổ. Giữ khoảng cách thị giác giữa vật bay, trăng và skyline. |
| 12,5–18,5 s | Số 4 xanh lam xuất hiện từ vùng khói. Action Taker leo lên, đứng trên đầu khi phóng và rời thân khi tên lửa ngoặt. Máy quay trở về bố cục hai người khi thân va chạm. |
| 18,5–24,5 s | Số 5 mang đầu đỏ. Máy quay theo pha leo cao. Dù mở ở khoảng 21,5 s trong khi thân rơi riêng, tiếp theo là vụ nổ phía xa và Action Taker hạ xuống bên giàn trái. |
| 24,5–29 s | Số 6 màu trắng thử tách tầng. Máy quay giữ đoạn thân quay trên không, rồi bám pha hạ khi chân đẩy sáng trở lại. Khung mở ra để thấy cụm số 7 được chuẩn bị. |
| 29–36,8 s | Tên lửa số 7 cao nhiều tầng, nhãn Action Taker ở đầu và nhân vật còn lại thu nhỏ ở mặt sàn. Khói trắng bung ngang từ chân bệ, rồi máy quay kéo rộng để giữ cột khói và skyline. Đầu vệt cong nhẹ về phía trăng trước khi hình tối dần. |

## Triển khai

- `production.py` khóa đúng SHA-256 của bản tải lên, kiểm đủ kích thước, FPS và số frame đã giải mã. Mọi đoạn chạy full phải khớp hash packet hình với lượt kiểm tra trước render.
- `shredder/tools/region_bake.cpp` chuyển từng frame RGB thành mặt phẳng nhiều đa giác thích ứng QMS2. `blender_adapter.py` điều chỉnh FPS và tái sử dụng renderer Blender Workbench của EP01. Giữ chuyển động máy quay gốc trong dữ liệu mặt phẳng, phối màu Raw và nội suy theo màu đỉnh. Chuyển động, phối cảnh, ánh sáng, vật liệu, phản xạ và hiệu ứng được giữ bằng bề mặt tái tạo theo frame. Kết quả dùng góc máy cố định theo khung tham chiếu. Nó có giới hạn khi cần đổi góc máy hay chỉnh từng cử động bằng rig 3D độc lập.
- GitHub Actions kiểm trước các frame rủi ro, sau đó chia bốn đoạn 0–275, 276–551, 552–827 và 828–1103. Mỗi đoạn xuất gói được mã hóa cùng receipt và số đo theo frame. Giữ lại đoạn đã đạt khi phục hồi lỗi ở đoạn khác.
- `assemble.py` kiểm nhận gói theo ID lượt chạy, hash, phạm vi và ba nhóm số đo của từng đoạn. Ghép hình theo thứ tự, chép trực tiếp AAC gốc, kiểm PTS từng frame và đối chiếu hash từng packet hình và tiếng sau khi ghép.

## Ba vòng QA

1. **Ảnh đối chiếu.** Xem từng cặp frame rủi ro cùng timestamp ở kích thước gốc. Kiểm nhân vật và nhãn nhỏ, phản xạ nước/sàn, chi tiết khói tối, dù, chữ số trên thân và độ sáng vùng lửa. Dò toàn bộ PNG theo từng frame, với sai lệch RGB tuyệt đối tối đa 4 và MAE tối đa 1,5 trước encode.
2. **Phát tốc độ gốc.** Đối chiếu đoạn chuyển động tại mốc va chạm, bám trên thân, bung dù và tách bộ phận. Xem hai đầu video và các điểm nối frame 275/276, 551/552, 827/828. Kiểm tra đủ frame 30 FPS và so PSNR của từng frame sau encode.
3. **Xem và nghe bản ghép.** Giải mã cả MP4, kiểm đủ 1.104 frame, từng PTS, định dạng AAC và đuôi âm thanh. Đối chiếu tiếng chạm/nổ/phóng với hình, xem lại những frame encode có điểm thấp nhất và xem bản ghép liền một lượt trước khi bàn giao.

## Trạng thái tiếp quản

Lượt 49099320027 không lấy được media qua YouTube. Lượt 49100144241 đủ bốn public key nhưng cả bốn job hết thời gian chờ manifest vận chuyển, nên chưa có frame render. Đã kiểm trực tiếp lại video tham chiếu và tái hiện lỗi chuỗi dấu vân tay thừa 12 byte. Bước xác minh hiện kiểm SHA-256 toàn file, định dạng sau giải mã và hash packet của track hình. Các vòng QA của sản phẩm vẫn chờ sản phẩm từ GitHub.
