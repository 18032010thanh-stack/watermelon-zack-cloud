# Baker proof — bản scene đã kiểm ảnh mẫu

## Interface và nguồn

`baker_scene.build()` trả một subclass của native `anim.Scene`, tên/set `r01_baker`, duration 6,4 giây. `bake(30)` gọi nguyên native bake rồi bổ sung `data.r01`; không thay code engine trên đĩa. Actor/pose dùng native `anim`, `moves.act`, `moves.walk`, `moves.fall`; camera dùng `camera.shots` và các camera channel của tác giả.

Nguồn đối chiếu: reference video frame **[639,831)**. Cut local **0,30,54,88,114,171**; 192 frame, 6 shot. Timing và giới hạn bằng chứng ở `R01_PRODUCTION/reference/PROOF_SHOTS.json`.

Bake hiện đã chốt: `bakes/baker.json`, SHA256 **893a249f3b13f3aa895a470f361767db05c5134cd5fc249359bb7db6707427bd**.

## Actor và tọa độ

- `courier`, avatar `principal`: người giao hàng, style áo vàng/mũ đen do `r01_sets` áp. Visible local frame 0–29.
- `baker`, avatar `lunchlady`: style thợ bánh do `r01_sets` áp. Hiện từ local frame 30; bắt đầu chân tại landing z=3,2, di chuyển/ngã về phía +Y.
- `hero`, avatar `principal`: xuất hiện ở local frame 114, mark **(3,6.5,0)**. World +X hiện phía trái khi camera đứng +Y nhìn về −Y.
- Sau ngã, baker mark **(-0.5,5.7,0)**. Cụm aftermath đã tiến 1,5 stud ra sân so với bản đầu để phần chân nằm hết khỏi bậc cuối. Camera và props sau ngã đi cùng phần dịch này.

Shot đầu nhìn từ phía nhà ra phố: camera đầu xấp xỉ **(-4,22; -12,77; 9,78)**. Integration của root ẩn front wall/door trong local frame 0–29; đây là cutaway theo shot, không phải đổi model nguồn.

## Cake contract

Ba tier có origin tại giữa đáy, kích thước stud:

| ID | Radius | Height |
|---|---:|---:|
| bottom | 1,55 | 0,95 |
| middle | 1,15 | 0,80 |
| top | 0,72 | 0,65 |

`data.r01.cake_frames` có đúng 192 bản ghi. Mỗi bản ghi chứa local frame, thời gian, stage và `tiers` với `loc`, `rot_deg`, `visible`. Rotation XYZ, độ, **world space**. Với tier `top` sau khi bám mũ, `attach_actor='baker'`, `attach_joint='Head'`, `attach_local=False`; loc/rot đã được tính từ pose world của actor, không transform lần hai trong renderer.

Các pha: courier carry → đặt xuống → baker nâng → giữ/bê → tách ba tier khi ngã → hai tier ở hai bên/phía sau đầu và top bám mũ. Đường bay, độ nghiêng và interpolation là tham số tái dựng ước lượng, không phải project gốc được khôi phục.

## Những lỗi đã sửa sau lookcheck

1. Bánh nguyên quá cao che miệng: hạ grip của baker và đổi góc tay tương ứng; giữ courier như ảnh đã đọc được.
2. Hai tier rơi ở tiền cảnh che toàn bộ người: chuyển về hai bên/phía sau đầu, giữ cú gag bánh trên mũ.
3. Phần chân người nằm có nguy cơ chạm vùng bậc: dời cả cụm aftermath ra sân 1,5 stud, giữ bố cục tương đối.
4. Sau nâng đầu, bánh trên mũ còn che mắt: nâng góc đầu thêm để đọc mắt/ria mép trong two-shot.

Đã render/view 7 lookframe ban đầu, sau đó chỉ render lại các frame giải quyết lỗi cụ thể. Các ảnh cuối gồm `proof_local/baker_final_look/0042.png` và `0140.png`; ảnh aftermath sau dịch vị trí ở `proof_local/baker_r3/0079.png`, `0100.png`, `0140.png`. Một số ảnh vòng trước dùng set material trước khi root đổi sang cửa gỗ/gạch, không dùng chúng làm mốc material cuối.

Đây là kiểm bố cục/pose/prop tại ảnh đã xem. Chưa xem chuyển động phát liên tục hoặc nghe clip thử hoàn chỉnh; chưa dùng nhãn đạt toàn video. Không có phụ đề hoặc phone prop mặc định.

## Ảnh cho báo

`graphics/photos/baker.png` là render mới từ frame local 41 (renderer frame 42), không có pixel của video tham chiếu. Đã ghép vào `graphics/news_baker.png`; manifest nguồn ảnh và receipt nằm ở `graphics/photos/baker_render_manifest.json`. `news_opening.png` và `news_traffic.png` cũng đã có ảnh phố render mới; `news_rain` không có ô ảnh theo layout hiện tại.
