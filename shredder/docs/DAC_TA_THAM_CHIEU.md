# SHREDDER — Phân tích tham chiếu độc lập

Nguồn duy nhất: video được người dùng cung cấp `YTSave.to_Shorts_Media_hFXSsazuXYw_Motivation-vs-Discipline-vs-Obsession-vs-Madness-The-Shredder-shorts_001_1080p.mp4`.
Phương pháp: giải mã 84 khung hình đúng mốc 0,0; 0,5; …; 41,5 giây, xem trực tiếp toàn bộ sáu contact sheet, xem phóng lớn khung đầu và chi tiết máy/cáp/nhân vật. Các mốc trong bảng dưới đây có độ chính xác quan sát ±0,25–0,5 giây; không được mô tả thành frame-exact khi chưa kiểm thêm ở 60 fps.

## 1. Định dạng và bố cục

- Hình: 1080 × 1920, 60 fps, 2508 frames, 41,800 giây. Âm thanh AAC stereo 44,1 kHz, dài 41,865578 giây. Quyết định xuất cuối: giữ đủ packet AAC gốc, gồm phần đuôi khoảng 0,066 giây sau hình; không cắt audio theo thời lượng video. Quyết định này thay thế đề xuất cắt đuôi trong phân tích ban đầu, sau khi kiểm tra tính toàn vẹn audio.
- Đây là **bốn đường chạy đồng thời**, không phải bốn cảnh nối tiếp. Bốn ô giữ thứ tự từ trên xuống: MADNESS (xanh chanh), OBSESSION (hồng đậm), DISCIPLINE (xanh lam), MOTIVATION (vàng).
- Camera nhìn ngang phẳng. Hình có vẻ vector/2D hoạt hình, không có phối cảnh của người thật hoặc nhân vật 3D tròn. Blender nên dựng theo 2.5D orthographic: polygon/curve nhiều lớp, chi tiết cơ khí có nét viền, nguồn sáng được điều khiển riêng; không thêm ánh sáng PBR hoặc volumetric làm mất độ tương đồng.
- Tại khung 0, các biên logic của bốn ô là y≈244/665/1084/1500/1920. Mỗi ô có nhãn trên nền đen ở đầu. Có dải đen phân cách, đường sàn và viền kim loại mảnh. Nội dung từng ô pan và zoom độc lập.
- Header y0–246: nền đen gần #0b090c. Chữ trắng to, đậm, có bóng `WHO ESCAPES`, bên dưới cam đậm `THE SHREDDER?`. Góc phải là chữ `VARKYN` với mascot người que trắng viền đen nhỏ, đôi mắt trắng nghiêng. Mascot đổi dáng theo thời gian. Header không thể bỏ qua hoặc thay bằng tiêu đề nhỏ.
- Nhãn ô dùng chấm tròn màu và uppercase đậm cùng màu: `• MADNESS`, `• OBSESSION`, `• DISCIPLINE`, `• MOTIVATION`. Cuối phim ô trên đổi thành `• INSANITY` dạng chữ nét viền xanh. Ba ô còn lại thêm `· 1ST`, `· 2ND`, `· 3RD` màu trắng sau nhãn khi nhân vật thoát.

## 2. Kích thước, màu sắc và nhân vật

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

## 3. Bối cảnh và đạo cụ bắt buộc

### Hành lang

- Mặt tường là các mảng thép xám xanh rất tối, khung/dầm đứng gần đen đều đặn. Tấm tường có viền trên/đáy mỏng tối hơn, đường gờ sáng nhẹ, chân tường một dải tối xanh lục. Khung đầu ở x≈300,665,1027.
- Dầm/trần có tấm kim loại treo nghiêng rơi xuống; máy nghiền phá vụn vật cản khi đi qua. Các mảnh rơi có outline tối, fill xám.
- Sàn phẳng, đường sáng 1–3px với gờ đậm dưới. Thỉnh thoảng có bụi nhỏ tại chân/tiếp đất.
- Các đoạn cuối có cửa thoát hình chữ nhật đứng: khung xám bạc, lõi cửa màu vàng kem nhạt phát sáng chuyển gradient sang đen; ánh sáng hình nêm hắt về trái. Có mảng tường đen trước cửa và đường gờ lưới tối.

### Máy nghiền

Không thể thay bằng hai hình tròn đơn giản. Mỗi ô có cùng thiết kế máy nhưng thời điểm/độ tiến khác nhau:

- Cụm dựng thẳng cao gần hết ô, nền là tấm thép tối hình chữ nhật với các thanh chữ X/tam giác và vít tròn nổi ở góc/cạnh.
- Hai rotor tròn xếp dọc. Mỗi rotor có các **lưỡi cong hình lưỡi liềm** xám bạc sắc nhọn, khoảng 6–8 răng, xoay liên tục. Các lưỡi có nét viền đen và cạnh trắng mảnh.
- Bên trong là bánh đĩa tối với các vòng đồng tâm, tâm màu xám sáng có viền kép và chấm vuông trắng phản xạ. Mặt trước có tấm bearing hình vuông bốn đinh vít tròn; hai thanh khung hình thang tỏa sang trái.
- Tại frame0 top rotor tâm≈(55,390), bottom≈(55,547), vòng răng ngoài bán kính≈85px; phần lớn máy bị crop ở mép trái. Các camera khác nhau nên các ô không có cùng pixel scale suốt phim.
- Sau máy có ánh đỏ diffuse mạnh, mép trái trên có đèn cam, phần đáy có các vạch nguy hiểm chéo vàng/đen. Có cụm bánh răng/khớp nối nhỏ phía sau chân máy.
- Sparks màu vàng/trắng/cam bắn ra khi đập/phá vật, có mảnh thép góc cạnh. Nhịp xoay, tia lửa và debris tiếp tục dù nhân vật dừng chạy.
- Cuối ô INSANITY, một rotor bị bẩy văng, khe trống tròn đen còn trên máy; khung gãy có cạnh răng cưa; sau đó bộ phận dưới cũng bị xé/đổ. Đây là yêu cầu hình học tháo rời thực sự, không chỉ hiệu ứng nổ.

### Chuỗi đạo cụ trong từng hành lang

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

## 4. Timeline theo bốn ô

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

## 5. Text exact nhìn thấy

- Header: `WHO ESCAPES` / `THE SHREDDER?`; creator logo `VARKYN`.
- Blue: `This might jam it.`; `It's stronger than I thought.`; `That should hold.`; `It's about to break.`
- Yellow: `Too easy!`; `All that for nothing...`; `Come on... get up.`; `Just a little further...`
- Magenta: `Where's the exit?!`; `I HAVE to get through.`
- Lime: `That all you've got?`; `An exit...?`; `I'm not done yet.`; `INSANITY`; `COME ON!`; laughter rendered with repeated H/A letters and changing length/case, e.g. `HAHAHAHA`, `HAHAHA!`.

Captions appear inside the appropriate lane with color matching subject and a strong black shadow/outline. Each caption follows the scene framing but is usually placed above the action. Do not show all captions at once.

## 6. Camera and animation requirements

- Independent side-scroll in each lane; subject can reach screen right before camera tracks and brings new props into view. No global panning of the final canvas.
- Character scale differs in initial OBSESSION lane, which is about0.78 the height of the other characters; later close-ups magnify only OBSESSION (~23–25s), MOTIVATION (~19–20.5s), MADNESS (~25.5–27s) and INSANITY title transition (~29.7–31.2s).
- In the later finished lanes, camera settles near exit and darkens; do not erase the lane or retain bright active runner.
- The free limb dark shading is important to read poses and should be consistent. Feet need planted intervals on floor; jump arcs include knees folding and arms rising; falls include sequential hand/hip/leg contact.
- Props interact: hands touch cáp/rod, rod tip contacts rotor, locker rotates around bottom pivot before falling, cable changes from slack to taut and breaks, blue crate has falling/landing impulse, rotor detaches from hub.
- Every machine blade rotates continuously except appropriate failure moment. Sparks should coincide with collision/contact, while ambient red glow remains until destruction.

## 7. Audio

Technical stream inspected: stereo AAC, 44,1kHz,128kbps. This agent has **not listened to or transcribed** the soundtrack; visual text must not be assumed spoken narration. For maximum sync, root can reuse the user-provided audio during reconstruction and mux with the exact frame length. If designing replacement sound, first listen: machine grind, collision, spring/cable snap, footstep, laugh/voice and music timing cannot be inferred accurately from still images. Do not claim an audio quality audit based only on the metadata.

## 8. Highest-risk mismatches, in order

1. Missing story mechanics (four different strategies, yellow injury/crawl, pink wall breach, green refusal of exit/transformation/destruction) would make a visually similar running loop fundamentally wrong.
2. Replacing detailed twin rotor machinery with a simple serrated disc or generic cube loses the most prominent repeating asset.
3. Adding smooth 3D/PBR/shadows/perspective changes the source art style. A controlled orthographic vector treatment is necessary.
4. Incorrect lane heights/camera scales and simultaneous timing make direct comparison visibly fail.
5. Bar/hand/machine and cable interaction errors break the core action immediately; use constraints or computed joints/anchors rather than independently approximating motion.
6. Flat static gray background without panel bevel lines, red light field, sparks, debris and obstacles looks empty.
7. Omitting the outlined INSANITY phase, title interlude, disassembly and rankings removes the ending payoff.

## 9. Evidence files

- `exact_001.jpg`–`exact_084.jpg`: source frames at exact n=0,30,…,2490.
- `exact_contact_1.jpg`–`exact_contact_6.jpg`: labelled0,0..41,5s sheets; each sheet14 images with exact sample timing.
- `shredder_detail.jpg`: enlarged damaged machine with blade, hub, arm, support, sparks and fragments.
- `wire_scene.jpg`: orange cable/blue figure and caption.
- `obsession_change.jpg`: outline magenta character and cracking wall.
- `locker_fall.jpg`: yellow fall/tipping locker evidence.

## 10. Three meaningful QA rounds

1. **Layout/style gate:** compare source frame0 and representative cable/locker/rod/outline frames at native size. Verify title/lane borders, relative scale, machine silhouette, character strokes/colors and dark factory palette. Correct before full batch.
2. **Motion/story gate:** render short segments for cable snap (~4–9s), locker fall (~12–14s), wall breach (~23–27s), outline transition(~28–32s), machine destruction(~34–40s). Compare side by side at matched frame timestamps, checking pose/prop contact and event order. Correct dynamics/timing.
3. **Final complete media gate:** decode all2508 frames; verify1080×1920,60fps,41.8s; inspect all four lanes throughout, transition and ending, source audio sync. Compare full contact sheets and risky clips again. A successful renderer exit code only satisfies technical processing and cannot substitute for this gate.
