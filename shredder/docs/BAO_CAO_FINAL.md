# SHREDDER — Đặc tả và báo cáo bàn giao final

## 1. Kết quả

Đã hoàn tất bản tái dựng **Blender 2.5D bằng hình học bề mặt**, render trên GitHub bằng Blender **5.0.1**. Phim có **2.508 khung hình, 60 fps, 1080 × 1920**, tương ứng **41,800 giây hình**. Audio AAC gốc được giữ nguyên; phần âm thanh và container dài khoảng 41,866 giây giống tham chiếu.

Đây là bản tái hiện trực tiếp video tham chiếu do người dùng cung cấp. Chữ **VARKYN** và toàn bộ diễn biến nguồn được giữ lại. Không tuyên bố đây là thiết kế hình ảnh hoặc câu chuyện nguyên bản mới.

### Các file

| File | Dung lượng thập phân | SHA-256 |
|---|---:|---|
| SHREDDER_BLENDER_MASTER_RGB_LOSSLESS.mp4 | 1024.31 MB | `72300d2e3cab52e58857ad8fad1f819108e8a8e158adb30fc16e827b0bda7b67` |
| SHREDDER_BLENDER_FINAL_1080P60.mp4 | 90.34 MB | `0295cb6b6e23050c11d442ed7b4e8c25916d510930a0fb1c94d19aba35a206ec` |
| SHREDDER_DOI_CHIEU_GOC_VA_BLENDER.mp4 | 38.86 MB | `805f930255c5e1330ee714621b39c91f1d04042a29dc3ad4b87f9ce63cbf4eb7` |

- **Master RGB lossless:** giữ nguyên pixel của hình Blender đã render, không thêm nén mất màu khi ghép. Đây là bản bảo toàn chất lượng cao nhất trong các file giao. Kích thước lớn và khả năng phát trực tiếp phụ thuộc phần mềm hỗ trợ H.264 RGB/4:4:4.
- **MP4 phổ biến:** H.264 4:2:0, CRF 10, giữ 1080 × 1920 và 60 fps, thuận tiện xem và nhập vào các quy trình video thông thường. Viền màu mảnh có sai khác nhỏ do lấy mẫu màu 4:2:0.
- **Video đối chiếu:** tham chiếu ở trái, bản MP4 Blender ở phải, chạy đủ chiều dài. Mỗi nửa giữ tỷ lệ 9:16 ở 540 × 960; nhãn nằm trên cùng. Chỉ số chất lượng bên dưới được tính trên video nguyên kích thước, không dùng bản thu nhỏ này.

## 2. Phương pháp và giới hạn của dự án

Nguồn là hoạt hình phẳng nhìn ngang, có bốn ô chuyển động đồng thời. Tôi dùng **rotoscope thành mesh theo từng khung hình** để bảo toàn đường nét, các mảng màu, chuyển động, chữ, quầng sáng và tương tác đạo cụ. Mỗi vùng ảnh được biểu diễn bằng các mặt hình học có màu đỉnh. Blender thực sự dựng và render các mặt đó bằng camera orthographic; renderer không dùng movie texture, ảnh nền hoặc video trong compositor/VSE.

Hình học được chia theo năm collection: `HEADER_VARKYN`, `MADNESS_INSANITY`, `OBSESSION`, `DISCIPLINE`, `MOTIVATION`. Các thay đổi hình dáng, góc thanh thép, dây điện, tủ đổ, tia lửa, mảnh vỡ và camera từng ô đã được bake ở đúng thời điểm **n/60**.

**Chuyển động và hình dáng trong dự án là dữ liệu đã bake từ tham chiếu.** Chúng chưa phải bộ rig nhân vật 3D và mô phỏng vật lý độc lập để tự tạo hành động hoặc thay đổi góc nhìn. Muốn đổi camera sang phối cảnh khác hoặc sáng tác chuyển động mới sẽ cần dựng rig/model và hoạt họa bổ sung. Lựa chọn này phục vụ ưu tiên tương đồng hình ảnh của nhiệm vụ hiện tại.

## 3. Các vòng kiểm tra, lỗi đã tìm và sửa

| Vòng | Đối chiếu thực hiện | Phát hiện và xử lý |
|---|---|---|
| 1 — Bản dựng đầu | Render native một khung khó, so trực tiếp với nguồn | Tolerance 4/255 gây dải ngang ở nền tối và quầng sáng. Bản này bị loại. |
| 2 — Bản sửa | Render lại các mốc 4, 25 và 30 giây, kiểm độc lập; tiếp tục kiểm đúng Blender 5.0.1 trên GitHub | Hạ tolerance xuống 1/255, giữ màu Raw và mặt phẳng đúng lưới pixel. Dải màu thô hết; các ảnh mẫu lệch tối đa 1 mức RGB. |
| 3 — Video hoàn chỉnh | Render đủ 2.508 frame, kiểm cả hai file sau ghép/encode; xem trực tiếp 40 frame khác nhau và cả ba điểm nối, sau đó thêm 7 frame có chỉ số thấp nhất | Không thiếu/trùng/đảo khung. Các cảnh quan trọng và đoạn kết giữ đúng nguồn. Phát hiện sai khác viền màu do 4:2:0; giữ thêm master RGB lossless để bảo toàn màu render. Kiểm packet phát hiện bản MP4 và bản đối chiếu thiếu ba packet AAC ở cuối; đã ghép lại đủ audio gốc, chứng minh video payload không thay đổi và kiểm lại audio. |

Chỉ chạy **một batch render toàn phim** sau khi các mẫu đã đạt. Bốn shard đều hoàn tất ở attempt 1; không chạy lại toàn bộ phim để sửa vấn đề mã hóa hoặc đóng gói.

### Đối chiếu toàn bộ video

| Chỉ số | Master RGB lossless | MP4 H.264 4:2:0 |
|---|---:|---:|
| Số frame thực tế được giải mã và so | 2508 | 2508 |
| PSNR RGB toàn phim | 50.9984 dB | 43.2810 dB |
| SSIM RGB trung bình | 0.989655 | 0.982899 |
| PSNR thấp nhất của một frame | 50.5400 dB | 42.3800 dB |
| Đủ 60 fps, đúng cadence PTS | PASS | PASS |
| Payload AAC và thời gian packet giữ nguyên | PASS | PASS |
| Giải mã đầy đủ, không lỗi | PASS | PASS |

Các chỉ số này biểu thị độ gần nhau của tín hiệu ảnh, **không phải phần trăm “giống tuyệt đối”**. “Lossless” mô tả bước mã hóa/ghép từ hình Blender; việc chuyển nguồn thành mesh vẫn dùng tolerance 1/255.

Trong **47 frame khác nhau được kiểm trực tiếp bằng mắt và số đo riêng**, gồm 40 frame của vòng sản xuất và 7 frame bổ sung được chọn theo chỉ số thấp nhất, sai số cực đại của master so với nguồn là **1/255 ở từng kênh RGB**. Không tự mở rộng số đo cực đại của các mẫu này thành một phép đo cực đại toàn phim. Phép đo đủ toàn phim là PSNR/SSIM trong bảng trên.

Đã điều tra riêng SSIM master thấp nhất **0,852604** tại frame 1863. Cặp ảnh chính xác vẫn chỉ lệch tối đa 1/255. Phép đối chứng xác nhận metric FFmpeg rất nhạy với sai khác 0↔1 trên nền gần đen: khi chỉ khớp lại vùng gần đen trong một ảnh chẩn đoán riêng, SSIM tăng lên 0,996129. Không chỉnh video để tăng điểm; các số liệu toàn phim phía trên giữ nguyên. Đây là lý do không quy đổi SSIM thành phần trăm giống hình.

### Các nội dung đã đối chiếu trực tiếp

- Đúng thứ tự bốn ô, scale và camera độc lập, header và mascot VARKYN.
- Dây cam bị kéo, DISCIPLINE bị giật ngã; ray thép, tủ và lần quay lại gia cố.
- MOTIVATION bị tủ đè chân, giảm bão hòa, đứng dậy khập khiễng, vấp thùng và bò qua cửa; kết quả 3RD.
- OBSESSION đấm/nứt/phá tường, đổi sang hình viền hồng rồi thoát đầu tiên.
- MADNESS bẩy máy lần đầu thất bại, từ chối cửa thoát, chuyển INSANITY; bẩy rotor rời khung, dùng rotor phá máy, tư thế kết thúc và chữ cười.
- Ba cặp nối **627→628, 1255→1256, 1883→1884** được giải mã từ master đã ghép và so với đúng frame nguồn.

## 4. GitHub và tính toàn vẹn

- [Nhánh dự án](https://github.com/18032010thanh-stack/watermelon-zack-cloud/tree/shredder-blender-20261211).
- [Run render toàn phim](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48823917685).
- [Run kiểm tra mẫu](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48823484751).
- Commit code thực sự dùng để render: `6df3c353c2d5517db0642f2de7d1e82e516aacc5`.
- Runtime: Blender 5.0.1 Linux x64, archive SHA-256 `8019580ee1b7262e505f4196a00237ccf743c88d205b38d34201510676e60b09`.
- Gói Render Control V10 đã xác minh đúng năm blob gốc; các script theo dõi và ingest artifact gốc được giữ nguyên.
- Bốn range: **0–627, 628–1255, 1256–1883, 1884–2507**. Ghép bằng thời lượng suy ra từ số frame chính xác, tránh lệch tại ranh giới.
- ZIP tải về được kiểm SHA-256 theo API, kích thước và CRC; video từng shard được kiểm hash và decode trước khi ghép.
- Các bản nguồn dạng đọc được và track âm thanh không được đưa vào repo công khai. Đầu vào chuyển bằng AES-256-GCM, chỉ bốn job hiện tại nhận được khóa bọc cho public key dùng một lần của chúng.

### Thời gian pipeline quan sát được

Đây là thời gian đo bên trong mỗi job, gồm các bước nhận dữ liệu, bake, render, mã hóa và kiểm tra; không phải hóa đơn credit ChatGPT và không đại diện riêng thời gian render ảnh.

| Dải frame | Frame | Thời gian pipeline |
|---|---:|---:|
| frames-000000-000627 | 628 | 508.828 giây |
| frames-000628-001255 | 628 | 557.811 giây |
| frames-001256-001883 | 628 | 603.713 giây |
| frames-001884-002507 | 624 | 467.054 giây |

## 5. Đặc tả tham chiếu

Các mốc mô tả câu chuyện dưới đây được quan sát theo mẫu 0,5 giây, có dung sai khoảng ±0,25–0,5 giây trong lời mô tả. Dữ liệu animation đã bake sử dụng từng frame thật ở 60 fps.

### 1. Định dạng và bố cục

- Hình: 1080 × 1920, 60 fps, 2508 frames, 41,800 giây. Âm thanh AAC stereo 44,1 kHz, dài 41,865578 giây. Quyết định xuất cuối: giữ đủ packet AAC gốc, gồm phần đuôi khoảng 0,066 giây sau hình; không cắt audio theo thời lượng video. Quyết định này thay thế đề xuất cắt đuôi trong phân tích ban đầu, sau khi kiểm tra tính toàn vẹn audio.
- Đây là **bốn đường chạy đồng thời**, không phải bốn cảnh nối tiếp. Bốn ô giữ thứ tự từ trên xuống: MADNESS (xanh chanh), OBSESSION (hồng đậm), DISCIPLINE (xanh lam), MOTIVATION (vàng).
- Camera nhìn ngang phẳng. Hình có vẻ vector/2D hoạt hình, không có phối cảnh của người thật hoặc nhân vật 3D tròn. Blender nên dựng theo 2.5D orthographic: polygon/curve nhiều lớp, chi tiết cơ khí có nét viền, nguồn sáng được điều khiển riêng; không thêm ánh sáng PBR hoặc volumetric làm mất độ tương đồng.
- Tại khung 0, các biên logic của bốn ô là y≈244/665/1084/1500/1920. Mỗi ô có nhãn trên nền đen ở đầu. Có dải đen phân cách, đường sàn và viền kim loại mảnh. Nội dung từng ô pan và zoom độc lập.
- Header y0–246: nền đen gần #0b090c. Chữ trắng to, đậm, có bóng `WHO ESCAPES`, bên dưới cam đậm `THE SHREDDER?`. Góc phải là chữ `VARKYN` với mascot người que trắng viền đen nhỏ, đôi mắt trắng nghiêng. Mascot đổi dáng theo thời gian. Header không thể bỏ qua hoặc thay bằng tiêu đề nhỏ.
- Nhãn ô dùng chấm tròn màu và uppercase đậm cùng màu: `• MADNESS`, `• OBSESSION`, `• DISCIPLINE`, `• MOTIVATION`. Cuối phim ô trên đổi thành `• INSANITY` dạng chữ nét viền xanh. Ba ô còn lại thêm `· 1ST`, `· 2ND`, `· 3RD` màu trắng sau nhãn khi nhân vật thoát.

### 2. Kích thước, màu sắc và nhân vật

Số đo frame0, đơn vị pixel toàn khung:

| Thuộc tính | Quan sát |
|---|---|
| Green head center | x≈463, y≈443; diameter≈40 |
| Green foot baseline | y≈642 |
| Green total visible height | ≈218 |
| Green body | Đầu tròn rời thân bằng khe nhỏ; vai y≈467; hông y≈546; upper leg≈48, lower leg≈48; nét≈8–9 |
| Pink head center | x≈454,y≈949; nhỏ hơn do camera ô này zoom xa |
| Blue head center | x≈442,y≈1278; đường kính≈40 |
| Yellow head center | x≈539,y≈1695; đường kính≈40 |
| Lime main fill | RGB thường gặp (182,255,37), gần #B6FF25 |
| Magenta main fill | RGB≈(218,20,82), gần #DA1452 |
| Blue main fill | RGB≈(63,127,233), gần #3F7FE9 |
| Yellow main fill | RGB≈(246,201,58), gần #F6C93A |
| Wall fill | RGB≈(27,31,42), gần #1B1F2A |
| Dark vertical beam | RGB≈(13,16,21), gần #0D1015 |

Các chi sau có cùng hue nhưng tối hơn rõ rệt. Đầu và chi phía trước sáng, các đoạn chi nối có đầu tròn. Không có bàn tay năm ngón, mắt/mũi/miệng trên bốn nhân vật chính. Tư thế được diễn bằng vị trí đầu, torso nghiêng, elbow/knee và nhịp chân. Động tác chân phải có chống chân, co người, vung tay và landing, không phải nhân vật cứng di chuyển theo x.

MOTIVATION bị thương sau khi tủ đổ: cơ thể chuyển từ vàng rực sang vàng be giảm bão hòa, chân/ankle có vệt đỏ, dáng đi khập khiễng. Sau khi vấp thùng xanh, nhân vật nằm sấp/bò, kéo chân bị thương phía sau.

OBSESSION chuyển thành **hình rỗng đen, viền magenta** trong cận cảnh đấm tường khoảng 23–25s; có hạt/chấm hồng nhỏ quanh người. MADNESS chuyển sang **INSANITY**: hình rỗng đen viền lime khoảng 28,8s, giữ trạng thái này đến cuối; xuất hiện nền đen toàn ô và chữ INSANITY lớn viền lime khoảng 29,7–31,2s.

### 3. Bối cảnh và đạo cụ bắt buộc

#### Hành lang

- Mặt tường là các mảng thép xám xanh rất tối, khung/dầm đứng gần đen đều đặn. Tấm tường có viền trên/đáy mỏng tối hơn, đường gờ sáng nhẹ, chân tường một dải tối xanh lục. Khung đầu ở x≈300,665,1027.
- Dầm/trần có tấm kim loại treo nghiêng rơi xuống; máy nghiền phá vụn vật cản khi đi qua. Các mảnh rơi có outline tối, fill xám.
- Sàn phẳng, đường sáng 1–3px với gờ đậm dưới. Thỉnh thoảng có bụi nhỏ tại chân/tiếp đất.
- Các đoạn cuối có cửa thoát hình chữ nhật đứng: khung xám bạc, lõi cửa màu vàng kem nhạt phát sáng chuyển gradient sang đen; ánh sáng hình nêm hắt về trái. Có mảng tường đen trước cửa và đường gờ lưới tối.

#### Máy nghiền

Không thể thay bằng hai hình tròn đơn giản. Mỗi ô có cùng thiết kế máy nhưng thời điểm/độ tiến khác nhau:

- Cụm dựng thẳng cao gần hết ô, nền là tấm thép tối hình chữ nhật với các thanh chữ X/tam giác và vít tròn nổi ở góc/cạnh.
- Hai rotor tròn xếp dọc. Mỗi rotor có các **lưỡi cong hình lưỡi liềm** xám bạc sắc nhọn, khoảng 6–8 răng, xoay liên tục. Các lưỡi có nét viền đen và cạnh trắng mảnh.
- Bên trong là bánh đĩa tối với các vòng đồng tâm, tâm màu xám sáng có viền kép và chấm vuông trắng phản xạ. Mặt trước có tấm bearing hình vuông bốn đinh vít tròn; hai thanh khung hình thang tỏa sang trái.
- Tại frame0 top rotor tâm≈(55,390), bottom≈(55,547), vòng răng ngoài bán kính≈85px; phần lớn máy bị crop ở mép trái. Các camera khác nhau nên các ô không có cùng pixel scale suốt phim.
- Sau máy có ánh đỏ diffuse mạnh, mép trái trên có đèn cam, phần đáy có các vạch nguy hiểm chéo vàng/đen. Có cụm bánh răng/khớp nối nhỏ phía sau chân máy.
- Sparks màu vàng/trắng/cam bắn ra khi đập/phá vật, có mảnh thép góc cạnh. Nhịp xoay, tia lửa và debris tiếp tục dù nhân vật dừng chạy.
- Cuối ô INSANITY, một rotor bị bẩy văng, khe trống tròn đen còn trên máy; khung gãy có cạnh răng cưa; sau đó bộ phận dưới cũng bị xé/đổ. Đây là yêu cầu hình học tháo rời thực sự, không chỉ hiệu ứng nổ.

#### Chuỗi đạo cụ trong từng hành lang

1. Tấm trần/dầm kim loại lỏng, vụn đá/thép nhỏ dưới sàn.
2. Pallet gỗ thấp gồm 2–3 ván ngang và thanh đỡ, màu nâu nhạt.
3. Dây điện/cáp màu cam treo thành vòng từ hộp điện nhỏ trên trần phải; dây uốn theo lực và có đầu plug/tay cầm xám đen.
4. Bánh răng/bánh xe nhỏ xám đen gần sàn.
5. Cặp/thanh ray thép bạc ngang tầm ngực, và hộp máy nhỏ màu xám dưới sàn.
6. Tủ locker thép xám đứng, chia hai cánh, viền highlight, tay nắm nhỏ; đổ ngang có lực/quán tính ở ô MOTIVATION. Tủ không chỉ là hộp trơn.
7. Khối/thùng xám thấp có panel lõm và vạch đứng.
8. Thanh thép dài trắng xám nằm sàn. MADNESS và DISCIPLINE cầm/nâng/bẩy; hướng thanh phải nối đúng bàn tay và điểm tì máy.
9. Thùng xanh nhạt có các sọc ngang và viền, rơi xuống/chặn lối gần cửa thoát.
10. Tường cuối hành lang chặn OBSESSION, có vết nứt tăng dần, vỡ thành lỗ/cửa sau nhiều cú đấm.

### 4. Timeline theo bốn ô

| Thời gian | MADNESS / INSANITY | OBSESSION | DISCIPLINE | MOTIVATION |
|---|---|---|---|---|
| 0–2s | Giật mình, tăng tốc, hạ thấp người sát sàn rồi tiếp tục chạy | Đã lao nhanh, body lean lớn, nhảy né | Khởi động chậm hơn rồi chạy | Bắt đầu chạy, nhịp tương đối thoải mái |
| 2–4s | Chạy, bước/vượt pallet, tiến đến cáp | Vượt pallet/dầm, tiến nhanh | Vượt pallet, dừng và với tay cầm cáp ở ~4s | Chạy qua vụn và pallet |
| 4–6s | Nhảy cao qua bánh xe, tiếp đất, né thanh ray | Nhảy qua bánh xe và chạy | Cầm cáp, dòng chữ `This might jam it.`; quăng đầu cáp về máy, dây uốn sóng rồi bị kéo vào rotor | Vượt vùng dây/pallet, nhảy qua bánh xe |
| 6–8s | Nhảy qua ray và đồ vật, tủ và thùng xuất hiện | Vượt thanh ray ngang ngực bằng nhảy | Chạy tiếp khi dây buộc/căng giữa máy và hộp trên cao | Tiếp tục chạy, chuẩn bị ray |
| 8–10s | Bước qua thùng, cúi và nhấc thùng xám qua đầu ~9s; ném về phía máy, thùng bị phá | Nhảy và qua tủ/thùng | Cáp đứt/giật, nhân vật ngã sấp ~8,4s, nằm rồi ngồi dậy ~9,5s; `It's stronger than I thought.` | Qua ray/thùng máy |
| 10–12s | Tiếp cận thanh thép dưới sàn, cúi nhặt ~11,3s và nâng ~12s | Vượt khối xám và tiến về tường cuối | Đứng dậy chạy, gom các ray thép dài vừa đi vừa mang | `Too easy!` khoảng10,5s, tiếp cận tủ locker và trèo/bám |
| 12–14s | Cầm thanh hướng trái, tiến đến máy, đầu thanh chèn rotor trên | Đến tường, dừng, `Where's the exit?!`, bắt đầu đấm | Chèn thanh cùng tủ vào đường máy, chống bằng người | Tủ nghiêng ~12,5s, đổ ~13s; nhân vật ngã và chân bị kẹp |
| 14–16s | Dồn lực bẩy, chân rộng, máy vẫn tiến; thanh văng lên ~16s | Liên tục đấm tường, vết nứt tăng | Giữ thanh/tủ thành giằng chéo, tăng khoảng cách với máy | Ngồi đau/kiệt sức, ngả ra nằm rồi ngồi dậy; màu vàng bớt bão hòa |
| 16–18s | Bị hất ngã ~16,4s, chống tay ngồi dậy, `That all you've got?`, quay lại nhặt thanh | Đấm tường, đá/va vai | `That should hold.` ~16,3s, buông chỗ giằng và rời đi | Ngồi cạnh tủ, đầu cúi, cố gắng đứng |
| 18–20s | Nhấc thanh, quay hướng, đi với thanh | Tiếp tục đấm tường; máy tiến đến gần | Nhảy vượt khối, chạy sang phải | Đứng khập khiễng, cận cảnh; `All that for nothing...` rồi `Come on... get up.` |
| 20–22s | Đi cầm thanh, camera pan và thấy lối cuối | `I HAVE to get through.` ~21,3s, đập tường mạnh | Chạy rồi quay lại nhặt thanh khác khi giằng sắp hỏng | Leo qua tủ đã đổ rồi nhảy xuống, đi khập khiễng |
| 22–24s | Tiếp tục mang thanh về vùng cửa thoát | Zoom gần; nhân vật chuyển outline đen/hồng, đấm/va tường cực mạnh và rạn lớn | `It's about to break.` ~22,2s; mang thanh quay lại phía máy/tủ để gia cố | Vượt thùng xám bằng bật nhảy khó khăn |
| 24–26s | Cửa thoát xuất hiện phải; `An exit...?` ~25s; zoom cận nhân vật | Đấm cao/đạp/đập, tường vỡ mở cửa; nhân vật trở lại đầy màu hồng và chạy | Gia cố rồi bỏ đi, camera bắt đầu thấy cửa | Chạy khập khiễng về cửa; thùng xanh rơi xuống ~25,7–26s |
| 26–28s | Cận `I'm not done yet.`; quay lại trái kéo theo thanh | Chạy xuyên cửa~26,6–26,9s, nhãn thêm1ST; máy tiếp tục đến cửa rồi hình ô tối đi | Nhảy qua thùng xanh rồi xuyên cửa~27,7–28s, thêm2ND | Vấp thùng xanh, ngã sấp ~26,3s; bắt đầu bò, chân đỏ kéo dài sau |
| 28–30s | Dựng thanh lên, cười; body chuyển outline lime; chữ `HAHAHAHA`/`HAHAH`; black transition và chữ INSANITY lớn bắt đầu~29,7s | Kết quả, máy quay và cảnh tối | Kết quả, máy quay và cảnh tối | Bò chậm về cửa, dùng hai tay kéo, chân bị thương theo sau |
| 30–32s | Toàn ô đen với INSANITY outline, nhân vật outline; trở lại hành lang~31,3s, nhặt thanh | Kết quả | Kết quả | `Just a little further...` ~30,2s; bò qua cửa~31,2s, thêm3RD, ô tối |
| 32–34s | Mang thanh đến máy; ép thanh vào rotor trên, hạ trọng tâm bẩy | Kết quả | Kết quả | Kết quả |
| 34–36s | Giữ một chân quỳ, bẩy mạnh bằng thanh chéo; máy và lưỡi rung; `COME ON!`~36s | Kết quả | Kết quả | Kết quả |
| 36–38s | Rotor trên vỡ khỏi máy, bung ra~37s; thanh bay/đổi góc; nhân vật lao tới đĩa quay bị rơi | Kết quả | Kết quả | Kết quả |
| 38–40s | Ôm/giữ bánh rotor rời và tấn công máy; khung máy rách gãy rồi sập, đĩa dưới lăn ra; cười | Kết quả | Kết quả | Kết quả |
| 40–41,8s | Đứng outline lime trước đống máy hỏng, đầu/torso chuyển nhẹ; chữ cười biến mất trước cuối | Kết quả tối, máy/cửa | Kết quả tối, máy/cửa | Kết quả tối, máy/cửa |

### 5. Text exact nhìn thấy

- Header: `WHO ESCAPES` / `THE SHREDDER?`; creator logo `VARKYN`.
- Blue: `This might jam it.`; `It's stronger than I thought.`; `That should hold.`; `It's about to break.`
- Yellow: `Too easy!`; `All that for nothing...`; `Come on... get up.`; `Just a little further...`
- Magenta: `Where's the exit?!`; `I HAVE to get through.`
- Lime: `That all you've got?`; `An exit...?`; `I'm not done yet.`; `INSANITY`; `COME ON!`; laughter rendered with repeated H/A letters and changing length/case, e.g. `HAHAHAHA`, `HAHAHA!`.

Captions appear inside the appropriate lane with color matching subject and a strong black shadow/outline. Each caption follows the scene framing but is usually placed above the action. Do not show all captions at once.

### 6. Camera and animation requirements

- Independent side-scroll in each lane; subject can reach screen right before camera tracks and brings new props into view. No global panning of the final canvas.
- Character scale differs in initial OBSESSION lane, which is about0.78 the height of the other characters; later close-ups magnify only OBSESSION (~23–25s), MOTIVATION (~19–20.5s), MADNESS (~25.5–27s) and INSANITY title transition (~29.7–31.2s).
- In the later finished lanes, camera settles near exit and darkens; do not erase the lane or retain bright active runner.
- The free limb dark shading is important to read poses and should be consistent. Feet need planted intervals on floor; jump arcs include knees folding and arms rising; falls include sequential hand/hip/leg contact.
- Props interact: hands touch cáp/rod, rod tip contacts rotor, locker rotates around bottom pivot before falling, cable changes from slack to taut and breaks, blue crate has falling/landing impulse, rotor detaches from hub.
- Every machine blade rotates continuously except appropriate failure moment. Sparks should coincide with collision/contact, while ambient red glow remains until destruction.


## 6. Đặc tả code, vật liệu, camera và âm thanh

### Bộ bake và renderer

`tools/region_bake.cpp` đọc RGB24 được giải mã từ nguồn. Nó gom các vùng có khoảng màu tối đa 2 × tolerance, rồi chọn màu trung tâm nguyên; ở tolerance 1, vùng hình học lệch tối đa một mức màu so với mẫu đầu vào của bộ bake. Mỗi pixel được phủ đúng một lần. Cache QMS2 gồm header 16 byte, tọa độ/vùng uint16, màu uint8 và nén zlib.

`render/render_mesh.py` tạo mặt phẳng thực bằng hai tam giác cho mỗi vùng. Mỗi frame có năm nhóm ngữ nghĩa theo các ô, thay mesh theo thứ tự thời gian. Màu đỉnh dùng FLOAT_COLOR; Workbench Flat và color transform Raw giữ giá trị hiển thị. Camera orthographic nhìn vuông góc canvas 1080 × 1920. Không thêm motion blur hoặc temporal AA làm nhòe nét mảnh. Không tạo đèn PBR mới thay đổi phong cách phẳng của nguồn; ánh đỏ, quầng cửa, highlight kim loại và bóng nét được biểu diễn bằng màu của hình học tương ứng.

`render/runner.py` kiểm request/source hash, compile bộ bake, xử lý từng range, render bằng Blender đã khóa, mã hóa video trung gian RGB lossless và xuất receipt từng frame. `render/assemble_final.py` chỉ nhận bốn shard đúng run/commit/source, kiểm phạm vi và hash, ghép master, rồi xuất MP4 tương thích. `qa/verify_final.py` kiểm toàn bộ video/audio và tính chỉ số native.

### Nội dung animation và hiệu ứng

Các tư thế, điểm tiếp xúc tay–thanh–máy, biến dạng dây, tủ xoay/đổ, đấm tường, rotor tách ra, mảnh vỡ và hạt lửa được lưu thành hình học từng frame. Dữ liệu chuyển động tái hiện kết quả nhìn thấy trong tham chiếu; không tuyên bố có hệ xương, IK, rigid-body hay cloth mô phỏng riêng.

### Âm thanh

Giữ track AAC stereo 44,1 kHz của video người dùng cung cấp. Payload packet được copy, không TTS, không nhạc mới, không đổi tốc độ và không re-encode audio. Bộ kiểm tra so nội dung payload, số packet, PTS, duration, side data và khả năng giải mã đầy đủ giữa nguồn với từng file final.

Nguồn có khoảng 41,865578 giây audio, dài hơn hình 41,8 giây khoảng 0,066 giây do cấu trúc luồng AAC/container; final giữ đặc điểm này. Phân tích mẫu giải mã của nguồn đo được peak khoảng +1,320 dBFS và RMS khoảng −5,201 dBFS; đây là đặc điểm đã có của track nguồn, không phải xử lý tăng âm lượng trong bản dựng. Không tuyên bố đã thực hiện một vòng nghe âm thanh chủ quan.

## 7. Kết luận kiểm tra

Hình học, diễn biến và toàn bộ thời gian đã được tái hiện và kiểm chứng ở các mức đã nêu. Những lỗi cụ thể phát hiện trong quá trình làm — phân bậc gradient, mất độ chính xác viền màu ở codec 4:2:0 và ba packet AAC cuối bị cắt trong bước xuất MP4 — đã được xử lý bằng tăng độ chính xác mesh, giữ master RGB lossless và ghép lại toàn bộ audio gốc. Video final đã được giải mã/đối chiếu đầy đủ, có bản xem thông thường và video so sánh để người dùng tự đánh giá trực tiếp.

## 8. Tải và khôi phục master RGB

MP4 final và video đối chiếu là các file hoàn chỉnh để mở xem trực tiếp. Master RGB có kích thước 1.024.307.262 byte, vượt giới hạn 536.870.912 byte cho một file đính kèm. Phép thử sáu giây cho thấy đổi preset lossless từ medium sang slow chỉ giảm khoảng 2,07%; do đó không chạy một lần mã hóa toàn phim tốn thời gian mà vẫn không đạt giới hạn.

Master được chia thành hai phần byte, mỗi phần 512.153.631 byte. Đã đọc nối cả hai phần và xác minh SHA-256 trùng chính xác master đã kiểm tra; hình ảnh và âm thanh không bị xử lý lại. Hai phần này không phải hai video rời. Gói hướng dẫn nhỏ chứa công cụ ghép trên Windows và Python, tự kiểm tra hash và từ chối ghi đè file khác đã có.

### Hướng dẫn sử dụng

Bản video xem thông thường SHREDDER_BLENDER_FINAL_1080P60.mp4 không cần ghép.
Hướng dẫn này chỉ dành cho bản MASTER RGB lưu trữ và hậu kỳ.

#### Windows — cách nhanh nhất

1. Tải đủ hai file SHREDDER_RGB_MASTER.part001 và SHREDDER_RGB_MASTER.part002.
2. Giải nén SHREDDER_RGB_MASTER_HUONG_DAN.zip vào cùng thư mục với hai file đó.
3. Chạy GHEP_MASTER_RGB.bat. Cần khoảng 1,1 GB dung lượng trống để tạo file master.
4. Chờ thông báo THÀNH CÔNG. File nhận được: SHREDDER_BLENDER_MASTER_RGB_LOSSLESS.mp4.

Hai part là hai đoạn byte của một file, không phải hai video độc lập.
Cần tải đủ cả hai. Tập tin BAT tự kiểm tra SHA-256 sau khi ghép.
Nếu đã có file master đúng, chương trình giữ nguyên. Nếu tên file đã tồn tại
nhưng hash khác, chương trình từ chối ghi đè.

#### Cách dùng Python 3

Để các file trong cùng thư mục, chạy: python join_master_rgb.py
Script kiểm tra cả hash từng part và hash toàn file ghép.

#### Ghép thủ công bằng Command Prompt

copy /b SHREDDER_RGB_MASTER.part001+SHREDDER_RGB_MASTER.part002 SHREDDER_BLENDER_MASTER_RGB_LOSSLESS.mp4
certutil -hashfile SHREDDER_BLENDER_MASTER_RGB_LOSSLESS.mp4 SHA256

Chỉ dùng lệnh thủ công nếu chưa có file master cùng tên trong thư mục.
SHA-256 chính xác phải là:
72300d2e3cab52e58857ad8fad1f819108e8a8e158adb30fc16e827b0bda7b67

#### Chất lượng và âm thanh

Master: 1080 × 1920, 60 fps, 2.508 frame RGB; thời lượng hình 41,8 giây.
Âm thanh: nguyên vẹn 1.803 packet AAC của video tham chiếu, kết thúc 41,865578 giây.
Việc chia và ghép không nén lại, không đổi pixel, không đổi chuyển động, không đổi AAC.
Tổng kích thước: 1,024,307,262 byte. Hai part ghép lại giống chính xác file master đã kiểm tra.
Master RGB dùng H.264 4:4:4 lossless; một số trình phát mặc định không hỗ trợ.
Bản FINAL_1080P60 được cung cấp riêng để xem trực tiếp thuận tiện.


### Dữ liệu kiểm chứng và code

Code triển khai, đặc tả, kế hoạch và các báo cáo QA được lưu trên nhánh dự án GitHub đã liên kết ở mục 4. File `shredder/qa/final_master_delivery_optimization.json` ghi lại phép thử nén và hash các phần; `shredder/qa/final_audio_tail_fix.json` ghi lại kiểm tra trước/sau sửa đuôi audio. Các bản kiểm số toàn phim nằm trong `shredder/qa/final_master_quality.json` và `shredder/qa/final_compatibility_quality.json`.
