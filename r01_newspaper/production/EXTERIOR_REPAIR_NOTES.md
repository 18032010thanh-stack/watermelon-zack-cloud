# R01 — đặc tả và biên bản sửa ngoại cảnh (preview only)

## Phạm vi

Đã phê duyệt sửa theo ảnh/video tham chiếu; chỉ sản xuất ảnh preview. Chưa có phê duyệt video final. Giữ nguyên mã nguồn tác giả; thay đổi nằm trong `full_sets.py` và `repair_exterior_sets.py`.

## Các quyết định triển khai

| Cảnh | Lỗi xác định | Sửa thực hiện |
|---|---|---|
| 12 — bể | Bể thi đấu lớn, lane floats, người nhảy vào nước, nền đất hết khung, nhà/cây quá ít | Bể gỗ nhỏ từ asset Wooden Tub có thật; nước nằm trong thành; vịt cao su asset có thật; nhân vật trên cỏ ngoài bể; vườn, hàng rào, đường phố, nhà nhiều tầng và đồi phủ cây thành nhiều lớp |
| 08 — bao cát | Tấm mặt tiền phẳng che nhà thật; cảnh nhìn sai hướng; thiếu hàng rào và đường phố | Xóa tấm mặt tiền; giữ SmallHouse thật, bổ sung bậc vào cửa tại đúng vị trí cửa asset. Shot bao cát quay từ sân nhà ra đường; hàng rào liên tục ở y−1.1; nhà chính lùi y−29 để camera không nằm trong nhà. Nhà phố thật và cây phía bên kia đường |
| 09 — cửa hàng | Sách/hàng hóa nổi giữa các kệ, chủ quầy sai nhận dạng, thiếu bề mặt đỡ | Trích đúng các bộ phận khung của asset Bookshelf15077805709; bỏ sách tích hợp. Hàng nhập/tái sử dụng có đáy đặt trực tiếp tại z mặt kệ .8/2.8/4.8/6.8 theo hệ tọa độ kệ. Quầy bàn thật và chai đặt trên mặt bàn. Chủ quầy đầu trọc, áo xanh, ria mép |
| 04 — mưa | Nắng trời xanh, ô giống dù đứng, nhân vật trên nền lát thay vì đường | Profile mây xám, mặt đường ướt, giảm nắng cứng. Asset ô thực tế có cán chữ J; root animation cho cán bám tay và giữ thẳng đứng. Camera/nhân vật nằm trên đường y0 |
| Đường xe | Mặt đất kết thúc sớm, cây lặp một hàng, thiếu cộng đồng | Mở rộng nền, hai dãy nhà thật, vỉa hè, đèn, bụi và các lớp đồi hai hướng |
| Tòa thị chính | Tấm tường giả khổng lồ bọc nhà nhỏ | Thay bằng nhà phố nhiều tầng có đủ chiều sâu, mái/ngói/gờ/cửa sổ; bảng tên đặt theo mặt tiền thật, giữ bục/cầu thang phục vụ tình tiết |
| Đập | Cầu thang giao sân khấu, logic nước riêng biệt | Cầu thang chuyển x+12. `full_sets.update` dùng chung `R.update_climax_state`; không còn tự cập nhật nước/khói/lửa bằng logic cũ |
| Màu nhân vật | Mẹ và giáo viên thiếu phân biệt cổ tay/áo | Tóc búi thật của mom nhuộm đỏ; áo xanh, tay có phần cổ tay da. Teacher dùng áo navy với cổ tay da. Không thay tóc bằng khối tự tạo |

## Contract tọa độ

- **Pool:** tâm bể `(0,-1.8,0)`, kích thước ngang13, dọc8.6, toàn bộ asset cao2.2. Nhân vật `(0,-7.2,0)`. Vịt `(-2.3,-.3,waterline-.18)` để hiện bên phải khung camera nhìn từ +Y. Camera root `(0,10.8,6.3)` → `(0,-4,3.5)`, chuyển động nhẹ. Vật liệu nước chỉ dùng mesh nước có sẵn trong asset; không đặt mặt nước cao hơn bờ.
- **Home/sandbags:** nhà chính `(0,-29,0)`; hàng rào `y−1.1`; bao cát `y.5`; người `y3.8/3.5`, hướng−Y. Đường `y15`, công viên phía đối diện với ghế, đèn và hàng rào; nhà bên hông ở `y53..76`, đồi xa `y175` tránh xuyên nhà. Các cảnh home khác giữ nhà ở `y−15`.
- **Grocery:** quầy `(3.9,1.7)`, mặt trên `z3.15`; chai đứng `(3.9,1.5,3.15)`; keeper `(3.9,-.2,0)`; hero `(-1,4.3,0)`. Kệ scale.97, tâm x−7/0/7, y−7.25.
- **Dam:** bậc/cầu thang x+12, y−25→−7; root animation đổi tương ứng. Dòng nước và sân khấu theo contract của `repair_climax.py`.

## Asset thực tế đã kiểm tra và nguồn

| Tệp | Tác giả, nguồn | Quyền | Sử dụng |
|---|---|---|---|
| `wooden_tub_assetquest.glb` | AssetQuest — https://poly.pizza/m/G3cLaHcOq8 | CC0 | Asset bể gỗ. Giữ topology, đổi tỷ lệ ngang/dọc và vật liệu gỗ/băng trang trí |
| `rubber_duck_creativetrio.glb` | CreativeTrio — https://poly.pizza/m/oH3dEdlDpB | CC0 | Vịt cao su thật, xoay cho mặt hướng camera |
| `town_house_quaternius.glb` | Quaternius — https://poly.pizza/m/imVkxz7oZD | CC0 | Nhà nhiều tầng, giữ mái/ngói/gờ/cửa thật; thay màu tường theo nhóm nhà |
| Native models8881398029/8990504731 | Source pack của tác giả | Theo nguồn gốc dự án đã có | Nhà nhỏ và nhà lớn, không xây mới nhà |
| Native shelf15077805709 | Source pack của tác giả | Theo nguồn gốc dự án đã có | Khung kệ và mặt đỡ nguyên bản; bỏ sách để dùng trong tạp hóa |
| Sunglasses13395037201 | Source avatar skye | Theo nguồn gốc dự án đã có | Kính cho vịt; chỉ hiệu chỉnh transform/material |
| Native shrubs/flowers/fences | Source pack của tác giả | Theo nguồn gốc dự án đã có | Hàng rào, bụi, hoa quanh sân |

**Loại bỏ sau QA:** `pool_duck_hatmyguy.glb` từ https://poly.pizza/m/8DnpFRLldK mang tên Rubber Duck Pool Toy nhưng hình thực là phao hồng cổ dài. Không dùng trong cảnh. Tên asset không được coi là bằng chứng hình dáng đúng.

## Các kiểm tra đã làm

1. Render riêng các asset bể, vịt, nhà nhỏ, nhà lớn, kệ và ô để kiểm tra hình dáng/chiều cao/mặt trước.
2. Kiểm tra kệ bằng dữ liệu model.npz: giữ tám thành phần cấu trúc, bỏ cả cuốn sách nâu có cùng màu gỗ; không đơn thuần lọc màu rồi giữ sai sách.
3. Render pool v1/v2 trước khi duyệt: phát hiện nhà quá lớn và kính vịt sai hệ trục. Những ảnh này không được coi là ảnh bàn giao đạt.
4. Render grocery09 canary đã xác nhận hàng hóa có mặt đỡ và chủ quầy đọc được.
5. Render home08 canary đầu đã phát hiện nhà bên kia đường lấn toàn khung; sửa theo phiên bảnv2 trước bàn giao.

## Bằng chứng local

`audit_20261211/repair_work/exterior/` chứa ảnh asset riêng, các canary, JSON bake thử và biên nhận render của renderer tác giả. Các canary540×960/10samples chỉ dùng kiểm tra bố cục; ảnh review cuối do root chạy profile đã chốt. Không ghép video final từ các canary.

## Chưa được suy diễn từ ảnh tĩnh

Ảnh preview xác nhận bố cục/asset/vật lý mặt đỡ, không thay thế nghiệm thu chuyển động video. Đầu/cuối shot cần giữ chân tiếp đất, vật cầm bám tay và không xuyên nhau. Chỉ sau người dùng duyệt ảnh mới chuyển bước video final.

## Cập nhật cuối trước ảnh review

- Pool v5 đã có đủ ảnh đầu/giữa/cuối (1,15,33), hero đứng cố định ngoài basin, nước ở trong thành. V6 xử lý tiếp xúc kính với mặt vịt. V7 chỉ hiệu chỉnh dải màu lens từ atlas gốc: gọng xanh, lens cyan; không thay mô hình.
- Camera pool dùng bake thử `pool_camera_v4.json`, cần root chuyển thông số trên vào shotfactory trước sinh bake review. Face là `smug`, gần biểu cảm gốc.
- Home08 chuyển phần nhìn qua đường thành công viên đúng ref08; bỏ nhà giữa khung ở riêng shot này. Hai băng vàng liên tục trên đường, ghế/đèn ở trong góc nhìn. Hàng rào đầu và sau tạo chiều sâu.
- Các cảnh home khác vẫn có hai cánh cửa chớp hoạt động. Dùng geometry cánh chớp đã có, gắn đúng cửa sổ thật của SmallHouse (x1.17..6.21, z3.78..7.02). Không trả về danh sách cửa chớp rỗng. Chữ cáo buộc được raycast vào mặt nhà thật.
- Street dùng ba TownHouse CC0 đủ hình khối thay sáu dải tường phẳng cũ; mặt tiền giữ y−8.75 để cơ chế cửa xổ số/camera cũ còn đúng. Đài phun nước dời sang(16,−2), tránh trùng cửa xổ số.
- Ô mưa dùng năm sắc khác nhau từ cùng mesh gốc; nguyên lý bám tay do root bake đảm trách.
- Grocery canary xác nhận kệ có đáy đỡ, counter có mặt đỡ. Chưa tạo thêm các đạo cụ đồ gia dụng bằng hình khối mới.
- Mom dùng bun gốc14770789212, màu đỏ#b61925; giữ topology tóc.

### Các giới hạn cần nói đúng

Đây là tái dựng dựa trên bố cục và hành động nguồn, không khẳng định pixel giống hệt. Nhà nhiều tầng là asset Quaternius, bể là asset Wooden Tub đã hiệu chỉnh tỷ lệ/vật liệu. Cây dùng tài nguyên/hàm cây có sẵn của dự án. Ảnh540×960 canary không phải bản final hay phim hoàn chỉnh.

## Vòng sửa sau review native — 2026-12-11

Phạm vi được giao thêm: sửa các hàm ngoại cảnh trong `full_story.py` (`make_street`, `make_home_front`, `make_grocery`, `make_pool`, `make_busroad`, `make_townhall`, `make_news_exterior`, `make_baker_retreat`). Không sửa mã nguồn tác giả, không ghi đè các hàm nội thất/festival do người khác đảm trách. Bake trong `production` không được tái sinh bởi nhánh sửa này; canary dùng bản bake riêng.

### Những lỗi được sửa từ PNG native thật

- **Pool12:** mesh bể có sẵn được biến dạng đồng bộ sang chữ nhật bo góc, giữ khớp thanh gỗ/vòng đai/mặt nước. Xoay bể 12°, thu ngang thêm.76 và dời x−1.6 để góc bể hiện rõ. Thêm liner sáng vào các mặt trong có sẵn, nước xanh có phản xạ nhẹ. Nhà giữa xoay 20°/màu kem; lớp bụi rừng bám đúng bề mặt đồi, không nổi. Ảnh v10 xác nhận các frame1/16/33; canary v2 frame16 xác nhận lượt nhà cuối.
- **Phố/cộng đồng:** `long_street` có hai dãy nhà thật chạy dọc đường, đèn/ghế/vỉa hè và nhà kết thúc phối cảnh; nhóm 12 người quay đúng về máy. Procession nhìn sau lưng, bong bóng asset thật có dây gắn tay. `community_plaza` dùng đài phun có thật và nhóm đọc báo mặt đối máy.
- **Báo và tiệm bánh:** OTS nâng góc máy để đọc đủ headline; cảnh phản ứng hạ tờ báo xuống mặt lát thay vì vẫn giữ trước mặt. Cảnh rút vào tiệm có cửa ngoài xoay mở và thấy đủ bậc/khung cửa.
- **Home:** vị trí hero/mayor đặt đúng cửa thật; bậc rộng 10 để cả hai có mặt đỡ; cảnh súng thấy tay chuyển đồ vật. Firefighter dùng helmet trích từ asset có thật, không dùng avatar bố thường; vị trí tránh mũ che hero. Camera xe cứu hỏa bám cùng hàm vị trí của xe để không chạy nhanh hơn làm cắt đầu xe; hướng xe thống nhất với chiều chạy. Chữ cáo buộc tăng đọc được. Shot cửa sổ bỏ nhân vật ngoài nghĩa nguồn và không để rào che chủ thể; gap rào thống nhất ở các cảnh home thường, riêng shot bao cát vẫn rào đầy đủ.
- **Grocery:** đưa máy gần chủ quầy, chai nằm đúng mặt bàn, các hàng hóa có mặt kệ. Không giữ cuốn sách nổi của bản trước.
- **Newsroom exterior:** đủ cả khối nhà/biển trên mái, bảng 50 năm nằm trước mullion; camera hero chỉ biển đúng hướng. Nền liên tục được mở rộng xuống dưới đường, không còn thấy sky qua mép set.
- **Bus:** camera tránh các cây, cảnh rời thị trấn nhìn đuôi xe và thấy đủ biển. Xe dùng model9680600452. Hai cuboid trắng xoay chéo thừa tại mũi xe được nhận dạng sau mesh validation bằng mặt rộng, màu và tọa độ rồi xóa riêng 24 mặt; giữ thân, hood, bánh, đèn và bumper có sẵn. Khói hỏng máy là hiệu ứng kể chuyện tại mũi xe, không phải đạo cụ gia dụng mới. Driver có cap xanh, sơ mi/cà vạt và cử chỉ sửa xe.
- **Townhall:** thêm bảng lễ hội ngày mai gắn mặt tiền; microphone đúng cỡ và không che mặt. Máy/crowd đổi để đọc được diễn giả, lời phản đối và người bị loại khỏi nhóm.
- **Cast phối hợp với nội thất:** editor dùng tóc ngắn liền mesh Horn.002 từ avatar teacher, nhuộm bạc; ria thực tế từ principal hạ.20localZ; da vàng, cổ áo/bow tie nhỏ và nút áo. Mom giữ bun native đỏ. Teacher dùng bun native gọn/da vàng. School có role riêng redcap/greencap/denim/blond; không đổi avatar toàn cục.

### Asset bổ sung do lỗi thật

| Tệp | Nguồn và quyền | Phần thực dùng |
|---|---|---|
| `pie_kenney.glb` | Kenney, https://poly.pizza/m/GylOxuD0DB, CC0 | Bánh pie thấp + đĩa có sẵn, thay weddingcake sai loại |
| `balloon_google.glb` | Poly by Google, https://poly.pizza/m/d1gDDhM7pTf, CC-BY3.0 | Quả bóng và dây gốc; chiều cao 5.2 gồm dây, root đặt tại tay người mang |
| `fireman_benmitchell.glb` | Ben Mitchell, https://poly.pizza/m/ewkkzyp5fmt, CC-BY3.0 | Chỉ mesh helmet Part.7, fit đầu native và nhuộm đỏ; bỏ xe/figure đi kèm |

Hash, nguồn, license và các chỉnh sửa được ghi trong `EXTERIOR_ASSET_CREDITS.json`. Tóc/ria/kính/mũ và kệ tái sử dụng từ source pack đã có; không thay bằng khối giả.

### Bằng chứng review tách theo phiên bản

- `audit_20261211/native_review_v2/qa/exterior_native.json` + `.md`:47 job ngoại cảnh native ban đầu, so sánh đúng sourceframe. Không sửa báo cáo này để đánh dấu ngầm bản cũ đã đạt.
- `audit_20261211/native_review_v2/qa/exterior_repair_canaries.json` + `.md`: ảnh sửa sau đó, nêu rõ phiên bản, frame, nhận xét và trạng thái pending/pass layout.
- `audit_20261211/repair_work/exterior/revision_canary_v1`, `revision_canary_v2`, `revision_canary_v3`: các PNG thật và log author renderer. Canary360×640/6samples chỉ xác nhận hình học/bố cục; root chạy lại preview native theo profile chốt để nghiệm thu chất lượng.

Các thay đổi này ảnh hưởng toàn bộ variant tương ứng, kể cả khi chỉ một shot đại diện được canary. Cần tái render native toàn scope đã đổi; không ghép ảnh cũ có geometry cũ vào bộ preview mới. Video final vẫn chưa được phép.


### Đóng các blocker cuối của vòng native sửa

- Cửa chớp F1521: canary v4 frame7 và13 đã được hai người mở PNG độc lập. Khung đầu thấy đủ hai cánh ở ngoài kính và mái nhà; khung cuối cánh phủ kính. Nhà asset vẫn một tầng và cánh xanh so với nguồn hai tầng/cánh nâu: đây là sai khác đã ghi rõ, không gọi là sao chép giống hệt.
- Xe bus F2827/F2845: canary v4 xác nhận chỉ hai cuboid trắng thừa bị loại; hood, bumper, bánh và thân vàng gốc còn nguyên. Khói hỏng máy và driver cúi sửa đọc được. Driver chưa có cờ lê đỏ của nguồn; hình thức xe còn khác nguồn. Chuyển động quay bánh chưa được nghiệm thu vì đây là cổng ảnh preview.
- Procession F3382: canary v5 frame27 đã nhìn thấy hai cụm bóng tròn, không kéo dài thành xúc xích, gốc dây đặt ở hai bàn tay ngoài đang nâng. Dãy nhà và đồi tạo chiều sâu; khác biệt trang phục/kiểu kiến trúc nguồn còn được công bố.
- Townhall: phát hiện podium bottom z1.6 và mayor feet z2 nhưng không có mặt đỡ thực. Thay các bậc rời bằng landing đá liên tục top z2, thu thân podium để bottom z2/top z4 giữ mặt bàn cũ. Bốn bậc giảm dần tới mặt quảng trường. Nhóm phản đối cũng có chân z2 trên landing, máy nhóm nâng đồng bộ; người giữa dịch ra trước để không giao lectern. Đây là sửa tiếp xúc kiến trúc, không thêm đồ trang trí.
- F1227 được mở lại sau cross-review của root: canary v1 không đủ bằng chứng chai cầm/biểu cảm đúng. `angry.png` của nguồn tác giả thực tế có nét buồn; root xử lý mapping semantic trong bake, không sửa texture tác giả. Root đồng thời nới camera để chai cầm tay nằm trong khung. Không đổi báo cáo v1 thành PASS để che lỗi đã tìm thấy.

Các báo cáo canary chỉ là bằng chứng sửa bố cục. Nghiệm thu ảnh cuối phải mở lại đủ47 job ngoại cảnh và3 mốc bể trong native revision3 của đúng commit; việc có mã hoặc file render không tự tạo PASS.


## Native v3 — kiểm đủ 50 ảnh và sửa các lỗi còn lại

Đã mở 50 ảnh ngoại cảnh native của commit `01ca45efb388a6d559f8a0edce2c05eb4cc56a6e`: 37 ảnh không có blocker, 13 ảnh cần thay. `native_review_v3/qa/exterior_final.json` giữ nguyên trạng thái lỗi của các ảnh đã xuất; canary sửa sau không được dùng để đánh dấu bản native cũ đạt.

- F0498: mở lá cửa native nằm sâu sau cửa ngoài, giữ khung nhà gốc, thêm mặt sàn kiến trúc giữa hai ngưỡng để nhân vật có lối đi thật.
- F1077: dời người hàng xóm khỏi đường đi của hero, giữ hành động đi qua nhóm.
- F1371/F1423: dòng chữ chuyển lên lá cửa kín tái dùng từ model nhà9870718323; không còn bị cánh chớp cắt chữ. Bỏ các arm stop keys ghi đè phản ứng ôm đầu.
- F1534: biểu cảm có nước mắt và cửa chớp vẫn đóng, giữ liên tục với shot trước.
- F1855: giữ nguyên basin/sân/nhà/đồi và hero đứng ngoài bể; chỉ thêm phản ứng giật mình cùng giọt nước ở cuối cảnh. Đầu và giữa cảnh không có splash.
- F2560: bàn tay đưa lên cằm để đọc ý nghĩ kế hoạch, không giữ hai tay đưa trước ngực.
- F2904/F2946: có hero/backpack tham gia đẩy, nhóm đứng quanh đuôi và hông, tránh che cả xe; gốc xe bám theo vị trí bàn tay đẩy để sửa khe hở.
- F2970: nhóm trách móc đứng hoàn toàn ngoài footprint xe, tránh người nằm trong thân bus.
- F3180/F3273: biểu cảm và cử chỉ phản đối được giữ, không bị key talk sau đó ghi đè.
- F3382: kết luận canary cũ về bóng bị bác bởi ảnh native v3. Chùm bóng được giãn góc/cao độ, tay giữ dây nâng và khóa đúng kênh để walk không kéo về hông; vẫn dùng GLB bóng+dây nguyên bản.

Ảnh canary mới và scope thay nằm tại `audit_20261211/repair_work/exterior/native_v3_canary_v3`. Chỉ sau khi mở lại native replacement mới chốt trạng thái đưa người dùng xem; không sản xuất final video.
