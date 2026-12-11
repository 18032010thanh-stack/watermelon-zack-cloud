# R01 — Bàn giao sửa ba proof đến bước preview

**Trạng thái:** đã đóng mã và bake cho vòng preview native. Chưa phê duyệt video final. Không render clip đầy đủ, không dispatch GitHub từ agent này, không chỉnh core tác giả.

## 1. Tệp đã sửa

- `scene/r01_sets.py`: môi trường proof, phục trang hero dùng chung, reuse phòng ăn/nhà full-film và adapter trạng thái climax.
- `scene/build_proofs.py`: camera, vị trí và cast mapping opening/climax.
- `scene/baker_scene.py`: root path, phase ngã, timing/vị trí bánh, camera và hồi phục đầu.
- `scene/repair_climax.py`: module mới cho cửa đập xuyên thật, van rỗng, đường nước có thể tích, sóng, nhánh rửa sân khấu, chuyển khô sang ướt.
- Ba bake: `opening.json` 192 frame, `baker.json` 192 frame, `climax.json` 274 frame, đều 30 fps.
- `production/PROOF_PREVIEW_FRAMES.json`: 18 frame đại diện, tách rõ Blender 1-based và source 0-based.
- `production/PROOF_REPAIR_HASHES.json`: SHA-256 của bốn module và ba bake tại lúc đóng mã.

## 2. Opening: bối cảnh, camera và cast

Mặt phố cũ gồm những tường phẳng lặp lại đã được thay bằng nhà có sẵn trong catalogue tác giả: 9870718323, 8881398029 và 8990504731. Có mái, hồi nhà, ghế, đèn, cây và các lớp nhà theo chiều sâu. Báo của người nền nhỏ và thấp hơn để không che gần hết thân.

OP02 dùng camera phía x dương/y âm: az245→240, dist10.2→9.8. Báo nằm bên phải, backpack bên trái. Bản canary az110 đã bị loại; không dùng bản đó để giao preview.

OP03 gọi `full_interior_sets.home_room(..., origin=(100,0,0))`. Hai ghế dùng vị trí x±2.4; bàn asset rộng khoảng9 studs. Ghế, đồ ăn và tờ báo của vị trí hero đang vắng mặt được ẩn. Thức ăn/cốc là asset đã tải. Camera giảm sàn thừa. Canary cuối có mẹ tóc đỏ/áo xanh giống full-film; hết khe sàn xanh. Bố trí cửa sổ theo bản sửa cuối của agent nội thất.

OP04 gọi `full_sets.home_front` qua root transform yaw180 tại x201; không phủ một mặt tường giả khác lên nhà. Sau khi root so lại nguồn, camera được đổi sang cận nhóm ba người: dist18.5→18, az150→147, fov42, target(201,.5,3.5). Người ở mép trái/phải bị crop như hướng bố cục nguồn. Đã render và xem canary136 cuối; không còn nhóm người quá nhỏ như bản dist30. Nhà vẫn là asset dựng lại, không tuyên bố trùng khớp kiến trúc nguồn.

`cast_roles` gọi cùng `E.style_mom` cho mẹ trong opening/climax. Hero dùng cổ V navy hẹp, khăn đỏ với nút và đuôi ngắn; không còn mảng yếm navy kín ngực. Giữ stripe và phụ kiện được quy định theo từng cảnh.

## 3. Bakery: sửa lỗi chuyển động có nguyên nhân xác định

Lỗi gốc được tìm qua bake và canary: `FALL.set_pivot` chèn hold-key root.x/y tại vị trí cũ ở cửa trước khi đường đi xuống cầu thang được ghi. Baker vì thế giật ngược về y≈−4.77 tại frame72. Adapter đã loại hold-key của pivot vì cảnh dùng world path riêng. Core `fall.py`/`anim.py` không sửa. Cùng thời điểm sau sửa, root.y≈+0.775.

Thời điểm topple được đưa sớm hơn để frame72 có thân đổ về trước. Thời điểm tiếp đất thật được ghi ở frame77. Các thay đổi theo pha:

- Frame43: mắt khép, tay thấp hơn, bánh còn thấp trước khi nhấc.
- Frame72: hai tầng lớn tách về hai bên; camera đủ rộng để thấy đầu, thân và chân trong cú ngã.
- Frame102: giữ đầu thấp; tầng bánh trên nghiêng tương đối12/−9/13 độ và bám Head bằng world-space transform. Hồi phục đầu bắt đầu tại3.62s thay vì3.12s.
- Frame143/182: đã kiểm tra two-shot và phản ứng hero với phục trang mới.

Bakery cũng bỏ hai shopfront phẳng ở nền, thay bằng bốn nhà asset có sẵn, thêm cây/nền đủ xa để không có tường đứng giữa khoảng trời trống. Canary15 cuối đã xem, mái và hồi nhà đọc rõ.

## 4. Climax: geometry và contract tích hợp

### Tọa độ giữ nguyên hoặc đã đồng bộ với root

| Hạng mục | Contract cuối |
|---|---|
| Đập | Quanh y3, cao18 |
| Van | Tâm(0,4.7,21.2), radius3.2 |
| Hero trên đập | (1.4,2.2,z18) |
| Sân khấu | Tâm(−19,−27), footprint17×12, mặt sànz2 |
| Cầu thang đập | Full adapter chuyển từ x−12 sang x+12; root sửa actor/camera+24x |
| Quầy bánh | Bàn tại(20,−33), mặtz3.1; baker tại(20,−30.5,z0), canopyz8.5 |
| Gate | Base(0,−1.42,8.0), lift7.45; guide kéo đủ cao |

Bỏ đĩa lưng van radius3.1; chỉ còn rim, spokes và bearing nhỏ. Camera thấy mặt van, hồ và núi. Cửa đập tạo bởi hai trụ bên, sill và header, rỗng qua toàn bộ bề dày7 studs. Gate nằm trước lớp đá ốp để không giao cắt khi nâng. Các block jamb ăn vào thành, không có đá rời lơ lửng trước miệng cửa.

Dòng nước bắt đầu ở(0,−1), sill cao khoảng5.5, đi49 studs xuống quảng trường. Mesh có top, sidewalls và floor. `flow_u` điều khiển front bằng deform vertices theo tọa độ vật lý; không scaleY toàn bộ mặt dốc, vì cách đó làm nước chìm dưới máng lúc mới chảy.

Nước chỉ nở quạt lớn sau y≈−33, khi đã qua mặt trước sân khấu. Kiểm tra245 mẫu dọc cạnh sân khấu y∈[−33,−21] cho mép nước gần nhất x≈−7.773, cạnh sân khấu x−10.5, khoảng hở≈2.727 studs. Tạiu.8, half-width dòng nước≈23.018 studs. Không còn đường nước xuyên phông/nóc sân khấu.

Nhánh waterwash liên tục nối từ(−7.6,−31.4,.6), vượt mép sân khấu ởz≈2.9, rồi xuống(−14.1,−30.85,2.1). Nhánh này xuất hiện khi đầu nước đã tới sân khấu và tan theo flood_u. Các stage_post cũ là vách dài10 studs được thay bằng bốn cột góc thật, nên wash đi qua cạnh mở và không xuyên nóc/phông. Nhánh cung cấp nguyên nhân nhìn thấy cho việc dập lửa trên sànz2.

Foam là streak thấp và continuous surge mesh, không còn dãy sphere đều như hạt bóng. Foam được đặt tại surface+.025. Sóng đầu tan hoàn toàn khi flood kết thúc, tránh bức tường nước đứng yên trước nhóm dân. Quảng trường và quần áo dân chuyển khô sang ướt theo flood_u: màu tối hơn, roughness giảm, coat tăng. Hero trên đập giữ khô.

Canary209 phát hiện dây cờ foregroundz9 che trọn một đầu người. Đã nâng hai dây lên13.2 và dùng bốn asset đèn cao khoảng13.7 làm điểm đỡ. Canary209 cuối xác nhận đầu các nhân vật trong khung đều nhìn thấy. 250 xác nhận không còn sóng đứng trước nhóm.

### API dùng chung

```python
R.update_climax_state(scene, t,
    gate_open, flow_u, flood_u, fire, smoke, stage_fire=0)
```

Full adapter giữ wheel_deg riêng rồi gọi API này. Không tự đặt gate z, scale flow_root hoặc cập nhật foam bằng công thức cũ bên ngoài.

Giữ các STATE key tương thích: `wheel`, `gate`, `flow_root`, `flow`, `foam`, `flood`, `fires`, `smoke`, `steam`. Thêm `flow_grid`, `wave_front`, `stage_wash`, `stage_wash_grid`, `stage_wash_material`, `wet_controls`, `wet_actor_controls`, `stage_center`.

## 5. Kiểm tra đã làm và giới hạn

Đã compile bốn module và bake đủ192/192/274 frame. Đã render still thật bằng Blender4.3.2, 360×640, 8samples; không dùng ảnh AI làm bằng chứng render. Một run openingv3 exit137 sau frame76; run cuối opening_final_local đã xuất đủ năm ảnh và run OP04 riêng cũng hoàn tất. Không coi run thiếu ảnh là đạt.

Local importer có warning font legacy Windows/Montserrat, nhưng các run hoàn chỉnh vẫn xuất ảnh. Có thể dùng font fallback trong adapter/project để dọn warning; không sửa core tác giả. Native Blender5.0.1/1080 của root cần được kiểm tra lại toàn bộ ảnh, vì local canary không thay thế kiểm tra trên môi trường được pin.

Các camera/world parameters là ước lượng dựng lại từ nguồn. Không tuyên bố “y hệt”, không tự phê duyệt chất lượng final. Chỉ bàn giao vào vòng preview để user xem và quyết định.

## 6. Canary nội bộ nên dùng

- `repair_canary/opening_final_local/0031.png`, `0076.png`, `0103.png`, `0175.png`.
- `repair_canary/opening_op04_final/0136.png`: bản OP04 mới nhất, đã xem.
- `repair_canary/baker_final_local/`: đủ15/43/72/102/143/182.
- `repair_canary/climax_v5/0119.png`: camera oblique, cửa rỗng và jamb bám thành.
- `repair_canary/climax_final_local/0160.png`: wavefan và wash nối đến stage; ảnh này trước khi nâng dây cờ, native preview cuối phải xem trạng thái mới.
- `repair_canary/climax_qafix/0209.png`, `0250.png`: aftermath sau sửa cờ và foam.

Các run canary cũ được giữ để truy vết nhưng không phải mọi ảnh trong repair_canary đều là phiên bản cuối. Bộ ảnh giao user phải cùng một commit/native render, không trộn phiên bản.

## 7. Danh sách18 frame preview

| Proof | Blender frame 1-based |
|---|---|
| opening | 31,76,103,136,175 |
| baker | 15,43,72,102,143,182 |
| climax | 31,83,119,137,160,209,250 |

## 8. Hash bake cuối

- `opening.json`: `0aec2c82c62510eb647bf812e824efe62bb2770fb5a3069b6328e2e05517ebd7`
- `baker.json`: `fc97140da0b11316f8f94ce81b081e7734ff4c370eeed0ce04e1553312d6d8d2`
- `climax.json`: `2ce09d0392e1b9fda26f6bd52cd9362e33ecd99d791e5eb9381912f46f045621`


## 9. Native QA và sửa festival/climax sau commit bb4825d8

Đã mở và đối chiếu 34 ảnh native ở batch 11–13 với đúng frame nguồn. Có 24 ảnh bị chặn trong vòng đầu (22 edit unit chính và 2 ảnh kiểm tiếp xúc), không coi các ảnh này là đạt. Báo cáo gốc được giữ tại `audit_20261211/native_review_v2/qa/proof_batch11.json`, `proof_batch12.json`, `proof_batch13.json`.

Phần sửa gồm cao độ bước đi trên đập; camera theo chân người leo; clown và ba đuốc có mặt xuyên qua nhịp cháy rèm; vị trí rider/voi; pie asset thật; nhóm người bị lửa bao quanh; tiếp xúc tay với van; góc nước chảy chéo; chuyển vật liệu khô–ướt; mặt người ngẩng lên; tờ báo trôi nằm đúng mặt nước và cảnh kết biểu cảm vui. Stage có nếp rèm, ván sàn và bậc; nhánh wash kết thúc tại điểm cháy rèm `(−13.7,−27.6,2.1)`. Dây cờ hiện ở z15.8 và z18.0. Các số cũ ở mục 4 là lịch sử trước lượt native này.

Canary F3567 v3 bị loại vì cộng cao độ hai lần. Bản v9 khởi tạo gait ở z0, cộng 18.05 đúng một lần và đã mở ảnh kiểm. F3507 có toàn 60 frame trong z18.050–18.175; F3567 có toàn 33 frame trong z17.975–18.168. Mã nguồn tác giả không thay đổi.

Đã freeze phần sở hữu để root rebake/rerender 23 job festival và toàn bộ `review_climax`. Registry, SHA256, ảnh canary được chọn và khác biệt bố cục ở `audit_20261211/native_review_v2/qa/festival_native_repair_status.json`. Local Blender4.3.2/360×640/8 samples chỉ là bằng chứng sửa lỗi, không thay kiểm native Blender5.0.1/1080×1920. Các production bake/config/manifest chưa bị agent này ghi lại; hash mục 8 vẫn là phiên bản trước vòng native, không phải hash bake sắp phát hành.

Khác biệt phải kê khai: F4462 dùng reverse eyeline để thấy mặt ngẩng; VAL06 dùng góc chéo và rèm che một phần biển hậu cảnh; F3567 dùng crest có lan can phía trước thay khoảng chân đá mở của nguồn. Không tuyên bố pixel-identical. Chưa chứng nhận motion/final và chưa được phép xuất video final.


## 10. Native V3: kiểm đủ 35 ảnh và freeze sửa lần 4

Đã mở đủ 35 ảnh festival/climax của commit `01ca45efb388a6d559f8a0edce2c05eb4cc56a6e`; kết quả ghi ở `native_review_v3/qa/proof_final.json` và `.md`. Có 20 ảnh không có blocker mới, 15 ảnh BLOCKER. Tất cả trạng thái BLOCKER vẫn mô tả PNG native cũ, không được đổi thành đạt từ canary local. Root hỗ trợ 9 ảnh, interior hỗ trợ 7 ảnh; khi hợp nhất đã đối chiếu hash ảnh và đường dẫn nguồn.

Sửa bối cảnh/lễ hội: camera F3331/F3973 đưa footprint sân khấu và khu cháy vào khung; F3600 hạ vai trò foreground của bé để thấy lễ hội phía dưới. Các wide có người đi cà kheo, clown/đuốc, voi và quầy pie ở đúng vị trí chung. Dùng asset ghế gỗ đã có cho khán giả/nhiên liệu cùng đồ họa báo đã duyệt ở hai cụm cháy; chân ghế đặt sát nền sau khi xoay. Flame bắt đầu ở mặt bàn/quầy, không lơ lửng trên nền. Các vật liệu nhiên liệu chuyển cháy sẫm và ướt theo state chung. Canary F3801 không thấy ghế/paper giao cắt chân voi.

F3676 và F4084 dùng cùng ledge hỗ trợ pelvis z18, root z16 và chân thả ở phía trước đập; chấm dứt trạng thái đứng thay ngồi ở hai beat này. Ledge mới có footprint5×2.8 studs, topz18. Tờ báo F4492 được đặt hoàn toàn dưới nước: các panel trải từz.08 đến.18, thấp hơn mặt nước.29, nên không còn dải xanh cắt ngang panel tại mặt nước. Vị trí backpack ở các shot quan sát được giữ cùng tọa độ.

F3720 dùng asset Kenney pie giữ nguyên hình học; scale(2,2,2.2) thay việc ép mỏng. Camera nhìn thấy cả mép đĩa và mặt lattice. Baker đứngx16.35,y−31.3, piecenterx21.2,y−33; đã tính toàn49frame để mép tay trái không vượtx18.826, trong khi mép pie bắt đầux18.978, hở khoảng.15stud. Canary cuối `fix_v6/F3720/0025.png` thấy mặt baker, bàn, pie và khoảng hở tay; crop rìa pie/khách là khác biệt bố cục đã khai báo.

F3832/F3927 dùng chung quỹ đạo torch: đầu cháy đi qua vùng giữa phía trên mũ, không xuyên mũ/đầu trước tai nạn. Điểm bắt đầu cảnh chạm rèm dùng cùng helper để không đổi chỗ đuốc qua cut. Cloth rod có hai hanger nối trực tiếp mặt dưới mái; không còn thanh/rèm treo rời.

Nước có thêm mesh inlet kín dùng cùng cross section và material với dòng ngoài cửa, kéo từworldy−1 đến9.3. Vì thế miệng cống không còn khoảng sàn đá khô giữa lòng cửa và đầu dòng. Mesh dùng chung flow_root nên cửa đóng vẫn không có outflow. Canary106/119/124 đã mở thực tế để kiểm trạng thái đóng→mở.

VAL07 kéo hai người cạnh leader vào cùng cỡ khung và giảm cúi đầu; cả ba mặt đọc được. Proof climax gọi cùng `E.style_leader_details` như story để thống nhất tóc/tuxedo, chỉ trong nhánh proofclimax; các sửa baker/opening do root giữ nguyên. Canary209/250 thấy hanger và nhóm phản ứng mới.

Freeze để root rebake và render lại toàn23festival jobs cùng12ảnh của review_climax. Danh sách job, codehash, functionhash và canary ở `native_review_v3/qa/proof_revision4_freeze.json`. Các canary là kiểm lỗi cục bộ Blender4.3.2/360×640/8samples, có canary trước các thay đổi không liên quan về vị trí baker/giá rèm; không phải một bộ preview native đồng nhất. Chưa sửa productionbake/config/manifest và chưa xuất final video. Native replacement phải được mở lại trước khi có thể kết luận chất lượng.
