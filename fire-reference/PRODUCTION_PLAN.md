# FIRE REFERENCE — Kế hoạch triển khai đang thực hiện

Cập nhật: 11/12/2026, UTC+7. Yêu cầu triển khai trực tiếp: “lên plan và làm đi”.

## Đích đến

Dựng lại video tham chiếu bốn người que thoát khỏi đám cháy, 1080×1920, 60 fps, 2.910 frame, dài 48,5 giây. Mục tiêu là kiểm chất lượng tái tạo theo nguồn; chưa chuyển thành một câu chuyện mới hoặc tuyên bố quy trình đã được người dùng duyệt.

Làm trực tiếp trong ChatGPT Chat. Bộ ROBLOX_CHAT_MASTER_V3.zip và mọi phụ thuộc lấy từ bộ đó bị loại khỏi dự án này. GitHub Render Control V10 đính kèm riêng chỉ điều khiển runtime, theo dõi, artifact và khôi phục. Code của tác giả video chưa có; code mới là bản tái dựng độc lập, không nhận là code gốc.

## Kế hoạch theo kết quả

| Bước | Việc thực hiện | Bằng chứng giao | Điều kiện chuyển tiếp |
|---|---|---|---|
| 1. Cảnh và đồ họa | Dựng hành lang cháy tông nâu, người que mảnh, camera ngang, bốn dải và chữ; nhập bàn/ghế/tủ/đạo cụ từ asset có sẵn | Ảnh đầu phim render trên GitHub; nguồn/hash/license asset | Đọc rõ hình người, đúng bố cục và màu; không thiếu asset |
| 2. Contact khó | Kẹt chân và kéo lê; đòn bẩy; vác ngang vai; giữ dầm cho người đi qua | Ảnh 15,75 / 23 / 28,3 / 39,8 / 48,4833 giây | Tay/chân và vật khớp tiếp xúc; hướng nạn nhân đúng; trạng thái kết đúng |
| 3. Motion | Liên tục đủ 48,5 giây, camera riêng từng dải, nhãn/counter đúng mốc | Clip kiểm chuyển động từ GitHub | Không dịch chuyển đột ngột; contact không trượt; nhịp hành động đọc được |
| 4. Render và ghép | Chia phạm vi phù hợp số runner thực tế, render và encode tách nhau, ghép đúng frame | Video 1080×1920/60 fps, receipt, báo cáo vấn đề còn lại | Đủ 2.910 frame, decode được, không lẫn output cũ |
| 5. Người dùng đánh giá | Đối chiếu chất lượng với video tham chiếu | Video và ảnh trình bày trong chat | Chỉ đóng gói quy trình video mới khi người dùng đánh giá đạt |

Các bước trên là kế hoạch triển khai của nhiệm vụ đã giao, không thêm một bộ nguyên tắc sản xuất mới.

## Code và chuyển động

- `fire/motion_fire.py`: hàm thuần `pose_at(lane_id, t)` sinh trạng thái trên đồng hồ chung. X ngang, Z cao, sàn Z=0. Không phụ thuộc thứ tự job hoặc trạng thái ngẫu nhiên toàn cục.
- `fire/rig_fire.py`: hình người que có đầu tròn, các đoạn chi tròn mảnh; giải chuỗi hai khớp theo điểm tay/chân đã khóa. Đây là rig tính toán từ điểm khớp, không giả định có mocap hoặc animation của tác giả.
- `fire/scene_fire.py`: kiến trúc, asset nhập, các điểm tựa và cập nhật trạng thái vật. Nội thất và đồ nhỏ dùng asset có nguồn. Các mảng tường/dầm đổ là phần kiến trúc của hành lang.
- `fire/render_lane.py`: tạo cảnh một lần, cập nhật mỗi frame theo snapshot, camera trực giao, render PNG; lưu pose và thông số thật cùng ảnh.
- `fire/compose_fire.py`: ghép bốn lane, tiêu đề, thoại màn hình, nhãn, counter và các flash theo timeline.
- `fire/bake_fire.py`: lưu snapshot toàn timeline để shard đọc đúng cùng một nguồn chuyển động. Không chạy lại một solver có trạng thái từ đầu mỗi shard.

Giữ đúng khác biệt câu chuyện: Madness bị thương và bò tới đích; Obsession về đầu tiên nhưng tiếp tục đấm và chưa cứu được người; Discipline dùng đòn bẩy rồi vác ngang vai, cứu một người; Purpose giữ dầm và cứu sáu người.

## Chất lượng hình ảnh cần kiểm thực tế

Người que có đầu khoảng 34–38 pixel và chi khoảng 8–11 pixel ở cỡ cảnh đầu nguồn. Cảnh 2.5D tông nâu tối, bàn ghế/tủ có hình rõ nhưng không lấn màu nhân vật. Lửa cách điệu vàng/cam/đỏ, nhịp ngọn lửa khác nhau, có bụi và tia lửa. Màu hiển thị và độ tương phản phải đánh giá bằng ảnh từ runner, không kết luận chỉ từ thông số vật liệu.

Chữ và mascot được tái dựng để đối chiếu bố cục tham chiếu; không khẳng định biết font gốc hoặc project gốc. Camera từng dải đổi theo hành động; sàn local y≈271 chỉ là vị trí ban đầu, không phải một mặt nạ cố định cho toàn phim.

## GitHub

- Repo hạ tầng đã kiểm quyền: `18032010thanh-stack/watermelon-zack-cloud`, public, có quyền push.
- Nhánh nhiệm vụ: `fire-reference-20261211`; mọi code nằm trong `fire-reference/`, workflow riêng.
- V10 runtime Blender 5.0.1 và checksum được giữ nguyên; backup artifact mặc định 0; action dependency pin bằng SHA.
- Không thay đổi main, không chạy workflow của phim cũ.
- Bắt đầu bằng ảnh thật ít frame. Chỉ tăng khối lượng sau khi giải quyết lỗi có ảnh hưởng.
- Thu ảnh đã sẵn sàng trong lúc các job khác còn chạy; kiểm ZIP/hash/decode rồi hiển thị ngay trong chat, kể cả ảnh có lỗi.
- Lưu run ID, commit SHA, job, frame, artifact ID/digest, kết quả decode và nhận xét hình. Chỉ khôi phục phạm vi hỏng; giữ output độc lập đã tốt.

## Âm thanh

Track gốc chưa được nghe trong giai đoạn đặc tả. Bản đầu tập trung kiểm hình/chuyển động; báo rõ nếu bản xem thử chưa có audio. Không tự nhận các chữ trên màn hình là bản chép lời âm thanh. Trước bản đủ, quyết định audio theo dữ liệu thực tế và không đưa track gốc lên kho công khai chỉ để tiện render.

## Trạng thái hiện tại

Code cảnh/chuyển động và workflow đã chạy trên GitHub. R1/R2/R3 đã có ảnh sản phẩm thật; R3 có đoạn thử chuyển động22–24s. Các ảnh sản phẩm được phân biệt với ảnh trích video nguồn và gửi trong chat khi tải/kiểm xong. Trạng thái chi tiết cùng run/commit hiện hành nằm trong `RENDER_STATUS.md` và receipt của từng artifact. Chưa có bản đủ hoặc quyết định chất lượng của người dùng.
