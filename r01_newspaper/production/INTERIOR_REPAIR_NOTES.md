# R01 — nội thất: bản sửa sau QA native

Ngày: 2026-12-11. Phạm vi đang chốt: **ảnh preview**, không phải phim final. Bản ghi này thay thế các tọa độ và hướng dẫn canary trước lượt native đầu tiên. Cần kiểm lại các ảnh native ở revision mới trước khi đưa cho người dùng duyệt.

## Vì sao phải sửa thêm

Đối chiếu khớp frame của commit `bb4825d8f69c59e91e868e3958c7032cf89ba4e0` cho thấy canary vài ảnh trước đó chưa đủ: cảnh máy in bị đảo trọng tâm, thiếu lưng/ba lô hero; cảnh editor cốc che mặt và giữ theo tay trong mọi cut; cảnh quỳ cắt mất đầu gối; lớp học sai cast/cỡ cảnh; bàn cô giáo không đi cùng tay. Các báo cáo initial tại `audit_20261211/native_review_v2/qa/interior_batch04..08.json` giữ nguyên chứng cứ cũ. Không thay chúng bằng ảnh sửa.

## Phân công và tính nguyên gốc

- Tôi sửa hai hàm `make_newsroom` và `make_school` trong `scene/full_story.py`, cùng các builder liên quan trong `scene/full_interior_sets.py`.
- Parent sở hữu `make_home` và những thay đổi mới của `home_room` (bố trí cha mẹ, cửa sổ, vườn), cùng việc tái tạo bake/config/manifest production. Không phục hồi `home_room` từ bản backup cũ.
- Exterior agent sở hữu `full_sets.py` và `repair_exterior_sets.py`: tóc/ria/editor, cô giáo, trang phục học sinh, ánh sáng global và mapping prop cốc/thuyền giấy.
- Renderer, rig, importer và motion core gốc tác giả không sửa. Mỗi lần render local chạy qua kiểm SHA-256 của `author_source_lock.json` trong `render_r01.py` trước khi dựng cảnh.
- Các bake thử nằm riêng dưới `interior_repair_native_v2/bakes_a..f`. Không ghi đè production bakes, config hoặc manifest; parent sẽ tái tạo đồng bộ.

## Nội thất newsroom và máy in

Phòng dùng hệ tọa độ mới: máy tại **(3.5,-2,0)**, editor tại **(-3,0,.2)**, hero đối thoại tại **(-1,6.5,.123)**. Đặt máy bên trái hình establishing, editor bên phải, hero ở giữa. Vỏ phòng kín bằng gỗ ngang rộng, vì một lưới gạch dày khiến bố cục nhỏ và rối. Tường sau/trước cao18.4 phủ đỉnh mái17.8; đóng khe trời nhỏ đã thấy ở C. Đèn treo dùng cấu tạo panel kiến trúc trong mã gốc của hành lang trường, với thanh treo nối lên mặt mái thực.

Máy vẫn là đạo cụ đặc thù đã được cho phép trong đặc tả. Ba xi lanh kim loại, đinh tán, trục, bánh răng và hộp điều khiển trắng tạo khối cơ học thay cho các vách phẳng. Bánh răng là vành rỗng có sáu nan, không dùng đĩa đặc có chấm đen giả lỗ. Cuộn giấy lớn chuyển về sau xi lanh; tấm giấy cấp ở sau thay vì che cả chủ thể trong shot hero nhìn máy. Bánh răng và con lăn giữ action channel của mã animation.

Ghế là asset rocking-chair thật đã tải; bàn trà là asset có sẵn. Ghế đặt tại **(-3,-.35,.123)**, cao4.977, rộng3.5, sâu4.7; bàn trà tại **(-6.1,1.45,.123)**, mặt cao2.3. Cốc và đĩa là hai asset thật, không dựng lại bằng primitive. Chồng báo phía editor ở **(-.7,2.8,.123)** và chồng phụ ở **(8.5,3.2,.123)**. Bảng kỷ lục lùi về tường sau ở **(-4.6,-9.20,6.6)**, 2.95×4.15; không treo bảng lớn sát đầu editor.

### Cốc và hành động editor

Cốc theo tay trong `newsroom_wide`, `editor_sips` và `editor_front`. F2310 cầm cốc cao ở đầu cut rồi hạ sát đùi; năm frame nguồn 2310/2316/2333/2343/2357 xác nhận cốc còn theo tay. Những cut nói chuyện khác dùng cốc tĩnh đặt trên bàn, base **(-6.1,1.45,2.46)**, chiều cao .49. Khi có cốc động, cốc tĩnh được ẩn để không nhân đôi.

Cốc động bám transform thật của Right Arm qua `part_anchor`: local **(0,.28,-.72)**, world offset **(0,0,.17)**, scale **(.62,.62,.75)**. Pha hạ cốc dùng right swing68/twist6/raise2; pha uống swing91. Mặt trung tính, head turn−58 ở cut uống. Ria trắng và cổ áo nhỏ đã được exterior sửa riêng role editor; không sửa avatar dùng chung. Khung uống đã thấy cốc/đĩa được tay đỡ, thấp dưới mặt.

### Hero nói và quỳ

Pose nài nỉ dùng hai tay trước ngực (swing79→86, twist47, raise2), thay cho động tác dang tay. Góc quỳ được chuyển sang phía trước chéo sau khi canary E cho thấy ba lô chiếm khung dù đầu gối đã không bị che.

Khi quỳ, legs swing−92, raise3 và rootZ **−1.3518214235664938**. Góc spread3° tránh hai mặt bên Torso/Leg trùng nhau; rootZ được tính theo joint matrix gốc để điểm thấp nhất của đầu gối nằm trên mặt sàn **.123**. Cut hạ gối chuyển từ rootZ.123 trong .04–.21s. Không kết luận motion đầy đủ chỉ từ ảnh mẫu.

| Cut | Target | Camera start | FOV |
|---|---|---|---:|
| F2061 establishing | (.25,-.3,6.5) | (.25,23.8,13.8) | 50 |
| F2097 nhìn máy | (3.5,-.3,5.2) | (3.5,14.1,6) | 50 |
| F2125 uống trà | (-2.8,0,3.2) | (-3.4,10.4,5.2) | 50 |
| F2193 nài nỉ đứng | (-1,6.5,4.1) | (-7.5,.5,6.7) | 48 |
| F2239 qua vai editor | (-1,6.5,2.7) | (-3,-3.5,8.5) | 50 |
| F2271 quỳ | (-1,6.5,1.8) | (-10.5,.5,6.2) | 42 |
| F2479 quỳ góc ngược | (-1,6.5,1.8) | (8.5,.5,8) | 42 |
| F2358 cơ cấu | (6.3,0,5.2) | (9.5,9.8,6.8) | 44 |
| F2419 tờ báo ra | (3.5,5.4,1.2) | (4.5,12.1,13.3) | 48 |
| F2448 kỷ lục | (-3.4,-.2,3.7) | (.4,11.3,5.7) | 50 |

Các giá trị trên là dựng lại có so ảnh, không phải camera metadata lấy từ video nguồn. Hàm camera chung, gồm cách nội suy góc qua ±180°, do parent sở hữu và không bị sửa ở lượt này.

### Báo ra khỏi máy

Tờ in giữ size **3×3.8**, rotation **(-90,0,180)**. Với u tiến trình0..1, vị trí là **(3.5, 3.2+3.5u, 2.60−1.08 smooth((u−.55)/.45))**. Khay đỡ nằm ở máy; chồng giấy cuối tại **(3.5,6.7,.123)**, 16lớp. Điểm cuối z1.52 nằm trên mặt chồng giấy, không xuyên khay hoặc treo cao. Ba mẫu local1/15/29 đã được xem; chữ hướng đúng. Đây là kiểm mẫu tiếp xúc, chưa là xác nhận toàn chu kỳ animation.

## Lớp học và hành lang

Lớp giữ bàn ghế native của tác giả. Sàn parquet và vách gỗ được làm ấm; trần phủ qua mặt tường để hết khe xanh. Cửa sổ là lỗ mở thật có khung/rèm; phía ngoài là đất, cây gốc dùng lại và ba đồi cảnh quan. Đất kéo đủ xa, mép ngoài cùng vẫn không lấn qua tường lớp học. Nhờ vậy góc F1674 không còn nhìn xuyên xuống nền trời dưới cây.

Cast học sinh dùng đúng role riêng: denim tóc đen, redcap áo đỏ/mũ đen, blond áo nâu và greencap áo đỏ/mũ xanh. Ở F1620 bully dẫn đứng trước bàn, chiếm cỡ cận như nguồn; không còn ba người tí hon cuối lớp. F1674 bạn quay đi dùng nét không tin và hero ở sau, thay cho nụ cười mặc định. Thuyền giấy gấp có hull nông; mapping prop động/tĩnh dùng cùng helper, không còn hình chóp cao.

Hành lang tái dùng toàn bộ native hall đã đổi hướng để chạy sâu về Y−108. Có cả hai hướng grid trần, panel đèn, cửa, locker và bảng thông báo. Màu sàn/tường ấm, locker xanh, độ sáng đèn đã giảm. Cô giáo có tóc búi nâu và tay áo/da riêng qua helper exterior.

F1720: cô từ(0,-6) đến(0,0) với native carry walk; bàn lấy **chính teacher.world(t).locY** làm action channel, không dùng một đường tuyến tính khác. Hai tay swing68/twist3 khóa từ t=0 để frame đầu cũng áp bàn. Hero đi bên cạnh từ(-3.8,-8) đến(-3.8,-2). Đã xem đầu, giữa và cuối trước khi chốt.

Trong F1788/F1888, hero đứng trước tại(0,2.1,0), ba bạn phía sau; greencap lệch x1.6 để mặt không bị hero che. Bàn tách sang(-5.5,.8,0). F1818 giữ tay trước ngực, dưới mặt và nét tự tin, không còn động tác giật mình/hai tay cạnh đầu. Foot roots theo mặt sàn: corridor0, classroom .004.

## Asset thật và credit

| File | Tác giả | Giấy phép | Công dụng |
|---|---|---|---|
| `rocking_chair_creativetrio.glb` | CreativeTrio | CC0-1.0 | Ghế rocker editor |
| `wooden_chair_voxeldev.glb` | Voxel_dev | CC0-1.0 | Ghế phòng ăn |
| `teacup_google.glb` | Poly by Google | CC BY3.0 | Cốc trà |
| `plate_isalousberg.glb` | Isa Lousberg | CC BY3.0 | Đĩa đỡ cốc |
| `breakfast_jarlanperez.glb` | Jarlan Perez | CC BY3.0 | Bộ bữa sáng hoàn chỉnh |

URL, license và SHA-256 nằm ở `assets/INTERIOR_REPAIR_ASSETS.json` cùng `assets/INTERIOR_REPAIR_ASSET_CREDITS.md`. Không dựng primitive thay sofa/bàn/ghế/cốc/đồ ăn. Thay đổi vật liệu/scale/chuẩn hóa mesh được ghi rõ. Cốc gốc tải về nằm nghiêng, helper xoay child−90°X trước khi chuẩn hóa. `teacup_asset()` trả root có base ở mặt dưới đĩa; `home_room(..., origin=...)` vẫn giữ API dịch cả cutaway planes. Các vị trí proof mới do parent đặt riêng, không giả định origin100 nữa.

## Kiểm chứng và giới hạn

Bộ canary sau QA native nằm tại `interior_repair_native_v2/scene_c`, `scene_d`, `scene_e`, `scene_f`. Render local dùng Blender4.3.2, 540×960, preview12samples; native dùng cấu hình của parent. Kết quả chi tiết, source frame, image/bake hash và ảnh so sánh được ghi riêng ở `audit_20261211/native_review_v2/qa/interior_repair_final_canaries.json` khi xem xong.

Phạm vi cần render/QA native lại: **F1546, F1620, F1674, F1720, F1758, F1788, F1818, F1888** và **F2061, F2097, F2125, F2193, F2239, F2271, F2290, F2310, F2358, F2419, F2448, F2479, F2512, F2535**. F2419 phải có cả mẫu đầu/giữa/cuối. Sửa bảng ngoài mặt tiền cũng ảnh hưởng F0370/F2011; exterior agent phụ trách hai góc đó.

Các khác biệt còn lại cần nói rõ: tóc editor vẫn gai hơn tóc chải ngược nguồn dù đã dùng asset tóc liền; kiểu ghế, tỷ lệ phòng, vân bề mặt và một số góc camera là dựng lại, không trùng từng pixel. Góc sip hiện gần chính diện thân hơn nguồn góc thấp bên cạnh. Chữ nhỏ trên tờ báo in có thể cần đánh giá ở native1080 vì preview540 làm mất nét. Không có tuyên bố toàn132ảnh đã đạt khi chưa xem revision native mới; chưa kiểm đầy đủ motion, dựng nhịp, TTS hay âm thanh. Chỉ được làm phim final sau khi người dùng duyệt bộ ảnh preview.


## Đợt targeted sau native v3

Đã mở đủ 24 ảnh interior của commit `01ca45efb388a6d559f8a0edce2c05eb4cc56a6e`. Cần thay sáu job: **F2097, F2193, F2239, F2271, F2310, F2479**. F2097 đưa hero khỏi thể tích chồng báo, mark y3.6 thay y4.8. F2310 giữ cốc theo tay đúng chuỗi nguồn, tuck vào trong trước khi hạ để tránh trụ rocker. Bốn cảnh plea dùng semantic `sad` qua mapping của root để mày nâng giữa, thay `worried` có mày thấp giữa. Chỉ hàm `make_newsroom` đổi; 8/14 bake newsroom khác giữ nguyên theo hash.

Bảy canary cuối đã mở trực tiếp: F2310 ở 1/12/24/48, F2097 ở 14, F2271 ở 10 và F2193 ở 23. Chứng cứ, hash và phạm vi nằm tại `audit_20261211/native_review_v3/qa/interior_targeted_repair.json`. `interior_final.json` giữ 18 READY và 6 BLOCKER cho ảnh native cũ cho đến khi xem ảnh thay thế; không lấy canary local làm native-pass.
