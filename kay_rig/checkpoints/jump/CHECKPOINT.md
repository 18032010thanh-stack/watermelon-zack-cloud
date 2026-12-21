# EP01 Kay V5 · Bật nhảy, tiếp đất và phục hồi

Kay V5 là chuẩn hình ảnh duy nhất. Dùng bản này làm mốc cho việc tiếp quản sau P1. Bản P1 có header kỹ thuật cũ. Mọi bản xuất tiếp theo phải dùng header, mascot 05, màu, nhãn và bố cục V5 đã khóa.

## Kết quả kiểm tra

- **Hình ảnh.** Đối chiếu frame 59 với V5 frame 60. Cả 7 PNG khớp từng pixel vùng header với file được duyệt trong [artifact mascot](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48957247690/artifacts/16609214035). Đã kiểm lề, khoảng cách làn, vùng đáy, màu lõi nhãn và ánh hắt tại vách cạnh máy. Bảng màu nhân vật và SHA-256 của header được kiểm khi ghép. Vùng header cao 205 px. Làn cao 379/377/375/378 px, rộng 972/972/974/972 px, cách nhau 2 px, đáy 200 px. Khớp pixel chỉ áp dụng cho header PNG.
- **Chuyển động.** Đã sửa lỗi lật gối và khuỷu tay do đích điều khiển hướng gập bị vượt qua khi tay đưa cao. Đã mở lại file từ Actions, kiểm 4 rig × 20 xương và 20 action Blender, đọc khớp qua 144 frame và xem các mốc bật, bay, tiếp đất, hồi phục trong MP4. Mức dịch chuyển khớp lớn nhất trong hai frame liền kề giảm từ 0,756 m xuống 0,249 m. Phép kiểm này bổ sung cho kiểm tra đích IK. Vị trí đo trong scene.
- **Tích hợp.** Bốn camera độc lập, mỗi cụm trục có chuyển động và tay đỡ. Ánh hắt theo vị trí trục trong mỗi camera. Blender Workbench dựng từng làn. Bước ghép thêm header, nhãn và ánh hắt trước khi mã hóa. Video H.264 silent, 1080 × 1920, 60 fps, 144 frame liên tiếp, 2,4 giây. Đã kiểm timestamp và giải mã toàn bộ.

| Nhân vật | Frame đầu rời sàn | Frame chạm sàn | Hông nâng cao nhất | Độ chùng hông sau chạm |
| --- | ---: | ---: | ---: | ---: |
| Madness | 25 | 63 | 0,518 m | 0,259 m |
| Obsession | 40 | 74 | 0,417 m | 0,280 m |
| Discipline | 51 | 80 | 0,307 m | 0,169 m |
| Motivation | 63 | 105 | 0,629 m | 0,289 m |

## Nguồn và giới hạn

Commit render `24366206c1e99c1255c043564582d06d016369a6`. Blender 4.0.2 trên Ubuntu CPU, job 3 phút 12 giây. SHA-256 ZIP `e855b8e16b9796a683d3da3f2c2149da77fd4239823871a3dbd733ca7378b63d` khớp GitHub. Đã đối chiếu từng file với `manifest.json`. [Run 50822651441](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/50822651441) · [Artifact 17447061605](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/50822651441/artifacts/17447061605)

Các thông số nhảy được dựng độc lập theo từng nhân vật. Máy nghiền và ánh hắt là phần phục dựng. Mặt cắt lưỡi, chi tiết vật liệu và chuyển sắc còn khác V5. Chưa nghiệm thu chất lượng toàn cảnh ngang V5. Hông theo quỹ đạo đạn đạo trong pha bay. Chân tiếp đất trên mặt phẳng. Clip chưa kiểm phản lực khi tương tác vật nặng hoặc va chạm máy.

## Việc tiếp theo

1. Ghép chạy → lấy đà → nhảy → tiếp đất → chạy tiếp trong một action. Đo vận tốc tại các điểm nối, trôi chân trụ và hướng gập khớp trước khi render.
2. Dùng đạo cụ hai điểm nắm để kiểm nâng, thả, quán tính và phản lực khi vật chạm sàn. Kiểm từng tay trên cả pha nắm và nhả.
3. Đối chiếu hình ảnh với Kay V5 ở cùng tỷ lệ đầu và máy, tập trung vào lưỡi, lớp vật liệu và ánh hắt. Chỉ sửa theo sai lệch quan sát được.
4. Phân tích Falling Bridge và Prison Escape khi có hai MP4. Các phần rig và motion ở trên có thể tiếp tục độc lập.
