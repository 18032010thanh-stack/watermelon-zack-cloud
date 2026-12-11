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
