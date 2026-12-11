# FIRE REFERENCE — triển khai rig và motion độc lập

Trạng thái ngày 11/12/2026: đã triển khai mã và kiểm hình học bằng số. Ảnh R1 đã được xem và dùng sửa dáng mở đầu, lớp trước/sau, tỷ lệ thân và nét đầu. Các thay đổi sau R1 phải tiếp tục được đánh giá bằng ảnh và clip GitHub; tài liệu này không xác nhận toàn bộ chuyển động đã đạt.

## Nguồn và phạm vi

- `fire/motion_fire.py` là bộ đánh giá timeline thuần Python theo thời gian tuyệt đối.
- `fire/rig_fire.py` dựng các nét phẳng có đầu tròn bằng mesh Blender; các khớp được điều khiển trực tiếp. Đây là rig khớp giải tích, **không phải armature của tác giả video**, không phải animation tải từ dự án Roblox.
- Không dùng code, rig, animation, tài nguyên hoặc pin nào từ `ROBLOX_CHAT_MASTER_V3.zip`.
- Bốn lane cùng clock 60 fps, 2910 frame; trạng thái được đánh giá độc lập thứ tự gọi. Điểm `(x,z)` dùng mét dựng lại, sàn tại `z=0`, camera nhìn từ phía `Y` âm.
- Furniture/đạo cụ thuộc `scene_fire.py`; rig không tạo bàn, ghế hoặc thanh đòn bẩy giả bằng primitive.

## Hợp đồng mã

`pose_at(lane_id, t)` nhận tên `madness`, `obsession`, `discipline`, `motivation`, hoặc chỉ số 0–3. Kết quả gồm `actors`, `camera`, `props`, `events`, `labels`, `frame`, `exit_x`.

Mỗi actor có 11 điểm: hông, vai, đầu, hai khuỷu, hai bàn tay, hai gối và hai bàn chân. `r` là chi sáng phía trước, `l` là chi tối phía sau. Màu, nét viền Mania, màu Purpose và chấn thương được lưu riêng với hình học. `StickFigure.update(actor)` cập nhật mesh; `hide()` và `set_visible(False)` ẩn actor đã ra khỏi khung.

Các lane giữ riêng hai đống rubble, slab, lever, beam, nạn nhân và bộ đếm. Nhãn đổi theo các frame đã đo; các khoảng chuyển động còn xấp xỉ được dàn thành pha có nội suy, không gọi chúng là dữ liệu rig nguyên bản.

## Sửa từ ảnh đầu R1

- Thay pose đầu bằng các khớp được đọc từ frame nguồn. Tâm đầu ở ảnh 1080×1920 là Madness `(460,369)`, Obsession `(459,748)`, Discipline `(494,1110)`, Motivation `(464,1487)`. Độ chính xác landmark nguồn khoảng vài pixel.
- Thân chạy dài hơn và đổ về phía trước; chân có giai đoạn gấp gót ra sau thay vì chỉ nhấc tại chỗ.
- NPC và hero nằm phía trước nội thất. Chân đang bị kẹt có lớp riêng ở sau slab; phần chấn thương của chân cũng theo lớp đó.
- Nét chi giữ bán kính `.045m`, đầu `.175m`; viền đầu mảnh sáng, chi xa tối. Không dùng khối cầu tại khớp gây phình nét.
- Đống chắn đầu Obsession được chuyển từ x6.4 sang x7.2 cùng đường chạy/điểm dừng và điểm đấm tương ứng, để đi vào khung liên tục sau mở đầu. Không dùng thao tác bật/tắt đống đá khi nó đang hiện rõ.

## Các contact đã triển khai

### Madness

Điểm chân bị ghim lấy từ chính pose chạy tại thời điểm khối rơi. Cú ngã chuyển sang chống tay; chân giữ điểm đó đến pha giật thoát, sau đó được thả liên tục. Khối nằm phía sau thân thay vì che toàn bộ vùng bò. Chấn thương còn giữ ở bò và ngồi ngoài cửa.

### Obsession

Đòn đấm có thu tay, vào điểm va, phản lực và thu hồi. Khuỷu dùng cung authored liên tục, tránh nhánh IK lật khi bàn tay đi sát vai. Pile thứ hai có trạng thái riêng và không bị phá theo pile thứ nhất. Chưa coi phản ứng cơ thể và đá của mọi cú đấm là đã đạt chỉ từ phép kiểm số.

### Discipline

- Thanh asset có chiều dài2.1m, chiều cao thực trong Blender.08m sau đổi hệ trục glTF; .13m là chiều sâu. R2 đã bộc lộ sai lệch khi nhầm .13m là chiều cao. Hình học contact nay dùng kích thước mesh đã đo: mặt dưới thanh tỳ điểm fulcrum, mặt trên đầu tải chạm mặt dưới slab.
- Fulcrum là điểm cố định. Tâm trục thanh có offset pháp tuyến.04m. Góc vát ở đúng đầu dài có offset mặt trên.0346667m theo vertex thực, không giả bằng mặt phẳng .04m ở đoạn giữa thanh.
- Slab xoay quanh cạnh dưới phía phải. Công thức center/rotation giữ đầu tải trên cùng đường mặt dưới slab.
- Nhặt thanh: hạ thân trước khi nắm; tay đi theo transform thật của thanh từ sàn đến vị trí tỳ. Bỏ thanh: hạ về sàn trước khi thả.
- Vác ngang qua vai: đầu nạn nhân rủ phía sau/trái, chân phía trước/phải, cẳng chân đỏ giữ liên tục. Chưa dùng generic piggyback.

### Purpose

Nạn nhân nằm bên trái slab, chân đưa sang phải bên dưới. Hai tay bám các anchor trong tọa độ slab; slab nghiêng nâng đầu trái quanh cạnh dưới phải. Pha giữ dầm dùng hai điểm trên cùng mặt dưới dầm; tay bắt dầm khi nó còn đang hạ, trước lúc dầm đứng yên. Một gối thấp và thân chịu tải được giữ đến hết clip. Bộ đếm cuối là6.

## Chu kỳ chạy nguồn cho Discipline — bổ sung R3

Nguồn dữ liệu là `reference/RUN_CYCLE_KEYPOSES.json`, do đối chiếu trực tiếp các frame nguồn0,5,10,15,20,24,30,35 cùng phép theo dõi nền. Chu kỳ lặp hình ước lượng37frame, tương đương.616667s; khoảng tiến cùng chân1.64m theo đơn vị dựng lại. Đây là suy ra từ hình, không phải timeline gốc của tác giả.

Hai điểm tay xa tại F24 bị che khuất. Mã nội suy từ các mẫu tay rõ lân cận và ghi rõ đó là phần tái dựng; không thay `null` bằng tọa độ0. Các track thân/tay dùng nội suy C1. Bàn chân có cửa sổ stance và anchor world cố định; gối giải IK hai đoạn.445m, thay vì spline toàn bộ khớp rồi để chân trượt.

Để giữ cả nhịp37frame và contact, chạy đầu Discipline có tốc độ2.659459459m/s. Đường ban đầu của bản dựng là2m/s, nên toàn bộ actor/camera/props/contact của lane này nhận thêm offset ngang `.659459459 × min(t,17.5)`. Offset cuối là11.540540541m. `ANCHORS` giữ exit gốc68.3; `pose_at().exit_x` trả79.840540541. Scene phải dùng exit tương ứng. Chỉ cộng một lần.

## Kiểm bằng số đã thực hiện

- Đã đánh giá 11.640 lane-frame cho đủ khớp, tọa độ hữu hạn và actor ID không trùng.
- Các bước chuyển pose chính được nối qua cửa sổ ngắn; không còn bước nhảy tức thời tại các mốc đổi phase được kiểm. Điều này không thay cho xem clip để đánh giá nhịp.
- Đòn bẩy sau khi đã đặt vào vị trí: sai số bàn tay–grip bằng0 theo dữ liệu pose. Sau sửa theo mesh thực, phép đo vertex Blender tại23s ghi sai số đầu tải–slab `7.25e-7m`, thanh–fulcrum `1.26e-7m`, điểm thấp nhất slab `.019999996m`. Phép kiểm số ban đầu trên hình học giả định không phát hiện được việc nhầm chiều cao thanh; đã ghi rõ và sửa theo ảnh R2.
- Hai tay nâng slab Purpose và hai tay giữ beam khớp anchor theo dữ liệu pose sau cửa sổ bắt vật. Sai số tính toán bằng0 hoặc xấp xỉ sai số dấu phẩy động.
- Chu kỳ Discipline: chân xa ở world X `.195m` tại F0/5/10/15; chân gần `1.005m` tại F20/24/30; chân xa kế tiếp `1.835m` tại F35/37/42/47/52. Không trượt ngang trong các stance này.

## Hạn chế còn phải kiểm bằng output

1. Chu kỳ nguồn mới áp dụng đoạn chạy đầu Discipline. Các lane khác và chạy khi vác vẫn là chuyển động dựng độc lập; cần xem nhịp và quán tính thực tế trước khi gọi sát nguồn.
2. NPC hiện có tốc độ/pha riêng và các vai cứu người có timeline riêng, nhưng các đoạn giao thông NPC qua chướng ngại chưa được đối chiếu từng frame. Không nhận rằng mọi va chạm phụ đã được kiểm.
3. Transfer vác người, hạ người cuối phim, cú giật Madness, đấm trở lại và lúc bắt dầm cần clip, vì ảnh đơn không chứng minh được continuity.
4. Các số contact kiểm centerline/transform trong Python. Độ đọc contact, che khuất và bề mặt mesh thực phải được xác nhận bằng render.
5. Không có âm thanh hoặc biểu cảm mặt đầy đủ trong hai module này. Header, dialogue, mascot, nhạc/SFX và compositing do phần dựng/hậu kỳ khác quản lý.

Clip đề xuất để giải quyết rủi ro hiện hữu: 0–2s kiểm chạy/footplant/pha; 22–24s kiểm lực đòn bẩy và chân thoát; 27–29s kiểm chuyển tải sang vai; 38.5–40s kiểm bắt dầm và người đi qua. Render, giao ảnh và clip vẫn thực hiện trên GitHub theo phần điều khiển của dự án.

## Sửa sau ảnh R2

- Madness tại15.75s dùng pose chống sàn đã đo: đầu703,471; hông537,531; bàn tay phía trước694,575; bàn tay xa được tái dựng ở666,575 vì nguồn che một phần. Khối nhỏ được giữ sau chân; camera cận đủ đầu khoảng65px. Cú chống tay hoàn tất trước15.75s. Ở cuối phim thân ngả ra sau, đầu khoảng590,456 và hông671,535.
- Motivation ngồi thấp phía trước bench thật, không ngồi cao trên mặt ghế. Tại15.75s đầu hero khoảng241,1556, đầu nạn nhân600,1673; nạn nhân không còn nằm trùng người đang ngồi. Màu nền ấm xám trở lại vàng trong15.65–16.25s; đứng từ16.6s.
- Carry28.3s: đầu carrier590,1116; khuỷu phía sau555,1128 nằm dưới tâm đầu; tay trước608,1141; đầu victim533,1200. Các điểm này đối chiếu landmark nguồn, chưa xác nhận continuity bằng clip.
- Đoạn chạy đầu Discipline không còn nhóm NPC bám camera đến tận điểm cứu người; nhóm phía sau chậm lại tương đối và nhóm phía trước kéo ra khỏi khung.
- Dầm Purpose được kéo dài sang phải. Bản R4 sửa thêm vị trí hero và đường NPC như phần dưới; chưa coi clip đã đạt chỉ vì bộ đếm kết thúc đúng.

## R4 — staging cuối Purpose và hạ nạn nhân Discipline

R3 đã được commit trước các thay đổi này. R4 không sửa ảnh/clip R3 đang chạy.

- Sau khi hạ slab, Purpose bước lùi sang trái đến world X11.0 để đón dầm. Slab giữ nguyên vị trí13.5, nên nằm bên phải hero trong khung cuối. Không kéo slab đi hoặc ẩn nó khi NPC tới.
- Camera cuối `x=11.093,width=7.56,z=1.19` đặt sàn tại pixel1743, đầu Purpose khoảng521,1520, hai bàn chân khoảng462,1741 và610,1736. Hai tay bám mặt dưới dầm ở các world X10.58 và11.205; các cực khuỷu trái/phải ngược nhau để tay phải nằm phía phải đầu.
- Dầm vẫn dùng mesh kiến trúc dài6.5m, tâm X13.475 và Z`2.05+2.075*tan(.16)` sau lúc dừng. Anchor tay được tính từ đúng mặt phẳng dưới, không chỉ đặt gần dầm bằng mắt.
- NPC có profile bước qua slab hiện hữu: mỗi chân lấy độ cao liên tục khi tới và rời mặt đá, sau đó gối được giải lại. Đầu/thân cúi khi vào vùng dưới dầm; độ hở đầu dùng cùng mặt phẳng dưới của beam. Chân stance không được dịch đi chỉ để tránh va chạm.
- Sáu crossing đã chốt vẫn ở39.38,41.38,42.38,44.38,44.88,48.13s, đều nằm trong các cửa sổ đã quan sát. Mốc crossing vẫn world X17.6, không cộng thêm số cứu người từ các runner còn trong khung.
- Khung cuối nguồn còn người xám đang tiến tới. Hai quỹ đạo nền bổ sung được tái dựng để thể hiện những người đang tới đó; chúng chưa đi qua điểm đếm trong48.5s. Đây là quỹ đạo suy dựng, không nhận biết chính xác danh tính hoặc số thứ tự NPC của nguồn.
- Discipline ở frame cuối: đầu xanh khoảng487,1146, đầu xám476,1185; đầu nạn nhân ở phía sau/trái carrier, chân bị thương duỗi phải tới khoảng606,1304. Camera/sàn và pose cuối được chỉnh cùng nhau, thay vì chỉ đổi một phía của đầu.
- Kiểm nhắm vào đoạn vừa sửa: khoảng460 mẫu actor-pass từ38.6s đến cuối cho thấy đầu không xuyên mặt phẳng dưới dầm và bàn chân không xuyên vùng phẳng của slab. Hai tay Purpose có sai số anchor bằng0. Các kiểm số này vẫn cần ảnh/clip GitHub để đánh giá dáng cúi, chân bước qua đá và continuity.
