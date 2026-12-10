# EP01 — Bản nháp quy trình và bằng chứng tái sử dụng

**Trạng thái: NHÁP CHƯA NGHIỆM THU.** Tài liệu này tổng hợp phần đã thực hiện và bằng chứng đang có. Chưa phải gói workflow hoàn chỉnh, chưa cho phép mở câu chuyện tiếp theo. Người phụ trách sẽ cập nhật các mục còn chờ sau khi có video hoàn chỉnh và kiểm tra kết quả thực tế.

Phim đang làm: **EP01 — Ngôi làng có trọng lực đảo ngược**. Phạm vi đã chốt là 95 giây, 1920 × 1080, 24 fps, 2.280 frame; lời kể tiếng Việt bằng TTS. Thực hiện trực tiếp trong ChatGPT Chat, dùng code gốc tác giả và GitHub Render Control V10.

Mốc dữ liệu của bản nháp: các báo cáo G2 cập nhật khoảng 06:39 ngày 11/12/2026, giờ Việt Nam. Khi tiếp tục, lấy trạng thái mới từ run và báo cáo hiện hành; không coi ảnh chụp trạng thái trong tài liệu này là dữ liệu trực tiếp.

## 1. Điều người dùng đã chốt

Các yêu cầu sau đến từ người dùng hoặc bộ bàn giao đã được người dùng chọn. Đây không phải một bộ quy tắc mới.

- Hoàn thành và kiểm tra **một video đầy đủ** trước, sau đó mới đóng quy trình tái sử dụng. Chỉ khi việc đó xong mới bắt đầu câu chuyện tiếp theo.
- Bối cảnh theo câu chuyện và ảnh thật. Modern City không còn là mặc định. **Ưu tiên tìm asset nhà có sẵn; chỉ tự dựng nhà khi câu chuyện có yêu cầu đặc biệt về kiến trúc.** Đây là cập nhật mới nhất, thay cho quyền tự dựng nhà rộng hơn trong tài liệu cũ.
- Nội thất, sofa, bàn ghế, đồ vật nhỏ và đạo cụ phải dùng asset có sẵn. Có thể chỉnh vị trí, kích thước, hướng hoặc làm chuyển động cho model nguồn phù hợp cảnh; không tự dựng một model thay thế để bỏ qua yêu cầu tìm asset.
- Tận dụng nhân vật, rig, chuyển động, asset, TTS và kết quả đã đạt. Không lặp nghiên cứu đã đủ, không tự làm lại tài nguyên đã duyệt, không tiếp tục phim cũ.
- Thêm phụ đề sau khi ghép hình và âm thanh. Không kiểm từng frame để tránh che mặt; việc che mặt không phải lỗi phải sửa trong yêu cầu này.
- “.”, “tiếp”, “next” và các cách viết tương đương cho phép tiếp tục các quyết định có lợi trong phạm vi dự án, không cần hỏi lại những điều đã giao quyền.

### Mười nguyên tắc đang áp dụng

Nguồn: `source/master_v3/PRODUCTION_RULES.md`, đọc cùng cập nhật mới nhất của người dùng ở mục nhà/kiến trúc.

| Số | Nguyên tắc |
|---|---|
| 1 | Không cần xây cả thị trấn với đầy đủ tiện ích và asset. |
| 2 | Câu chuyện là trọng tâm. |
| 3 | Tìm và dùng asset có sẵn. Với nhà, chỉ tự dựng khi truyện có yêu cầu kiến trúc đặc biệt; nội thất và đồ vật nhỏ không tự dựng thay asset. |
| 4 | Chú ý ánh sáng. |
| 5 | Cảnh nhỏ thêm khoảng 2–3 món trang trí; cảnh lớn thêm vừa đủ phục vụ câu chuyện. |
| 6 | Không cầu toàn vô ích; không cần mọi cảnh hoàn hảo. |
| 7 | Có âm thanh môi trường và âm thanh phù hợp hành động. |
| 8 | VFX vừa đủ, khoảng 2–3 hiệu ứng phù hợp, không lạm dụng. |
| 9 | Cảnh rộng tạo ấn tượng bằng địa hình, thiên nhiên và nhà cửa phù hợp truyện; không cần quy hoạch hoàn hảo hoặc ép mọi cảnh có núi/tuyết. |
| 10 | Chuyển động tự nhiên nhất trong khả năng thực hiện. |

Không bổ sung nguyên tắc thứ 11. Các thông số và thao tác bên dưới mô tả cách EP01 đã được sản xuất, không biến mọi lựa chọn của EP01 thành điều bắt buộc cho tất cả tập sau.

## 2. Trạng thái nào đã có bằng chứng

| Hạng mục | Bằng chứng hiện có | Trạng thái bản nháp |
|---|---|---|
| Câu chuyện, cast, bố cục, tài nguyên nguồn | Scene hiện hành, timeline theo TTS, registry tài nguyên | Đã có |
| TTS và mix nguồn | 14 đoạn, WAV 95 giây, timing, ASR, đo mức âm | Đã có; chưa nghe duyệt |
| Các lỗi hình ảnh đã xác nhận | `quality_findings.json`, các impact report, ảnh/clip kiểm tra sửa lỗi | Đã sửa và kiểm trong phạm vi ghi nhận |
| G2 phần 01–20 | `production_review_story.json` | 19 phần đã kiểm; chờ 02 |
| G2 phần 21–40 | `production_review_assets.json` | 19 phần đã kiểm; chờ 24 |
| Ghép đầy đủ 40 phần | `assembly_receipt.json` của artifact cuối | **CHỜ** |
| MP4 có TTS, âm thanh và phụ đề | `EP01_Gravity_Village_VI.mp4` | **CHỜ** |
| Kiểm bản ghép cuối | Báo cáo final QA và kết quả sửa lỗi hậu kỳ nếu có | **CHỜ** |
| Workflow hoàn chỉnh để tái sử dụng | Bản hoàn thiện sau final QA | **CHƯA ĐÓNG GÓI** |

Hai báo cáo G2 xác nhận toàn bộ **38 phần hiện có** đều qua kiểm checksum/ZIP, đối chiếu receipt và giải mã MP4 đầy đủ. Kết luận hình ảnh chỉ áp dụng cho các ảnh/chuỗi frame đã xem và được liệt kê trong từng báo cáo. Không có tuyên bố đã xem phát liên tục toàn phim hoặc đã nghe âm thanh.

## 3. Nguồn chính xác của lần sản xuất này

| Thành phần | Giá trị đã khóa |
|---|---|
| Repository sản xuất | `18032010thanh-stack/watermelon-zack-cloud` |
| Nhánh nhiệm vụ | `ep01-gravity-chat` |
| Run G2 | [48631770348](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48631770348) |
| Commit dùng để render G2 | `8dfdfe8e545475cb00c528cf160d9d9ea5b83c19` |
| Tree của commit render | `ef495673ffa107c9a1805bcdf137a98b22723f87` |
| Tác giả / engine gốc | `CocajolaOffical/town-story-engine` |
| Commit tác giả | `709befbdfc002d8065014fffa1e86fe174f5b930` |
| Nguồn GitHub Render Control V10 | `b5d3ff6b1523d6359217b9a5a182f50ab5b4d3aa` |
| SHA256 bake G2 đầy đủ | `7ce30512c4fcf0e902b2ac494649bc885ae180a0d154fa1a45e39f6e91e6e9d3` |
| Render identity của 38 phần đã kiểm | `d0b5398a944b2ff6f16e0f3dcd4d5a01c45ef8b4ab0f0109f4f5938a1bcd0363` |
| Blender của runtime | 5.0.1, archive chính thức có checksum trong runtime |
| Runner của G2 | `ubuntu-24.04` |
| Chất lượng | Engine tác giả EEVEE, preset `final`, 16 samples |

Commit đầu nhánh có thể tiến lên để lưu checkpoint hoặc tài liệu. Khi đối chiếu video, dùng **commit render ghi trong receipt**, không lấy commit tài liệu mới nhất thay cho nguồn đã render.

Mã engine tác giả và runtime/core V10 giữ nguyên. `scene/build_ep01.py`, `scene/render_ep01.py` và các script trong `production/` là phần kết nối, bố trí và vận hành riêng cho EP01. Không sửa checksum hoặc code đã khóa chỉ để làm bước xác minh báo thành công.

## 4. Cấu trúc truyện đã dùng trong EP01

Đây là cấu trúc rút ra từ phim hiện tại để lưu làm tham chiếu khi đủ điều kiện mở truyện mới, không phải kịch bản EP02.

| Chặng | Việc người xem cần hiểu | Cách EP01 thực hiện |
|---|---|---|
| Hook và quy luật | Một điều lạ đơn giản, nhìn thấy được | Chuông chiều làm đồ vật không được neo/giữ từ mặt đất bay lên; một phút sau rơi xuống. |
| Đời sống đã thích nghi | Người dân hiểu quy luật | Đồ đạc được buộc; trẻ giữ dây diều. |
| Một người chủ quan | Hành động tạo ra vấn đề | Bác hàng xóm tin cân nặng sẽ giữ ghế ở dưới. |
| Hậu quả tăng dần | Quy luật có tác động rõ | Cốc và mũ bay, rồi cả ghế và bác bị nhấc lên. |
| Cứu giúp có nguyên nhân | Giải pháp dùng vật đã giới thiệu | Dây đã buộc ghế nhưng đầu kia còn trên cỏ; Bo chộp dây. |
| Hành động phối hợp | Một người chưa đủ, người thứ hai tạo thay đổi | Bo giữ được; bố tới đứng vững cùng kéo để ghế hạ. |
| Giải quyết và nhẹ nhõm | Kết quả khớp quy luật | Ghế chạm đất, giữ dây chờ chuông; mũ rơi đúng đầu bác. |
| Callback | Chi tiết đầu trở lại tạo câu kết | Hôm sau bác buộc bàn, ghế, mũ nhưng vẫn quên cốc. |

Cast tái sử dụng từ nguồn tác giả: Bo là `red`, bố là `dad`, hàng xóm là `gary`. Hai vai phụ phần giới thiệu chỉ có mặt ở S02. Bối cảnh là sân nhà và làng nhỏ, không dựng cả thành phố.

Các mốc quan hệ nhân quả hiện hành: chuông 21,0 và 81,0 giây cách nhau đúng một phút; Bo bắt dây 44,8 giây; bố nắm dây 60,7 giây; bắt đầu kéo chung 61,96 giây; ghế xuống đất khoảng 78,035 giây; mũ về đầu 82,2 giây; sang hôm sau ở 85,068 giây; cốc bay lại 90,4 giây. Timing chính xác lấy từ `audio/shot_ranges_audio_timed.json` và `scene/audio_events.json`.

## 5. Tài nguyên đã có để dùng lại

### Nhà, nhân vật và đạo cụ

| Thành phần | Tài nguyên hiện dùng | Cách đã sử dụng |
|---|---|---|
| Nhà | Model tác giả `8881398029` | Một nhà chính và bản bố trí xa; không tự dựng nhà mới. |
| Hàng rào | Model `115166383514065` | Nhập model gốc. |
| Cọc | Các phần nguồn 12, 23, 24 của hàng rào trên | Tách đúng geometry gốc thành OBJ, giữ vertex/face/màu; có provenance. |
| Bụi cây | Model `5003870763` và cây/hoa trong nguồn | Bố trí vừa đủ cho sân và cảnh rộng. |
| Ghế bành | `chair_creativetrio.glb` — [CreativeTrio](https://poly.pizza/m/myd1WSucAz) | CC0, quay và scale theo cast, đo mặt ghế/tay vịn. |
| Bàn | `table_creativetrio.glb` — [CreativeTrio](https://poly.pizza/m/KndwzSWSHR) | CC0, bố trí và neo dây vào vị trí của model. |
| Cốc | `cup_milkandbanana.glb` — [MilkAndBanana](https://poly.pizza/m/0uSqGCZqE8) | CC0, dùng cho mở đầu và callback. |
| Dây | `rope_jtoastie.glb` — [J-Toastie](https://poly.pizza/m/dkNzi6oDQj) | CC BY 3.0, biến dạng mesh nguồn để đi qua các điểm buộc/nắm. |
| Diều | `kite_google.glb` — [Poly by Google](https://poly.pizza/m/8Qq-NaPoBt6) | CC BY 3.0, điều chỉnh hướng mặt và bố cục để thấy rõ thân/đuôi. |
| Mũ | Accessory `10934249985` của `dad_rain` | Nhập accessory nguồn, làm chuyển động theo truyện. |
| Nhân vật | Cast, rig R6 và các module move của tác giả | Giữ giao diện nguồn, dùng chuyển động/camera gốc kết hợp diễn xuất EP01. |

`assets/acquisition_registry.json` giữ checksum model đã nhận; `scene/scene_assets.json` giữ slot, kích thước và anchor. Khi cần dùng lại đúng tài nguyên, lấy file gốc cùng registry thay vì tìm/download lại. Giữ `assets/ATTRIBUTION.md` đi cùng sản phẩm. Nội dung giấy phép của các GLB tải ngoài không tự áp dụng sang tài nguyên Roblox kế thừa từ gói tác giả.

Những chỉnh sửa hình học phục vụ dây/cọc không biến chúng thành model mới thay asset: dây giữ mesh topology, UV và material nguồn; cọc lấy geometry sẵn có của hàng rào. Nguồn và các thao tác đã được lưu trong báo cáo nhập tài nguyên.

### TTS, âm thanh và phụ đề

| Thành phần | Tệp/bằng chứng | Cách tái sử dụng |
|---|---|---|
| TTS gốc | 14 MP3, voice `vi-VN-NamMinhNeural`, qua `audio_tools/make_voice.py::edge` của tác giả | Giữ nguyên đoạn đã đúng; chỉ tạo lại phần nội dung thật sự thay đổi. |
| Đoạn đã xử lý | 14 WAV, timing trong `measured_voice_timing.json` | Đã cắt khoảng lặng đầu/cuối và rút khoảng nghỉ dài, không tăng tốc lời nói. |
| Track kể riêng | `EP01_narration_vi_95s.wav` | 95 giây, 48 kHz mono, giữ riêng để có thể đổi mix mà không gọi TTS lại. |
| Mix nguồn | `EP01_audio_mix.wav` | PCM 95 giây, SHA256 `7568cbf8585223d055a24da6f98c78c9a77f35e34fe60c1fd915f3940b45c4ea`. |
| SFX/ambience | `audio_mix_cues.json`, `AUDIO_ATTRIBUTION.md` | 22 cue hành động cộng ambience, đặt theo sự kiện scene. |
| Phụ đề | `EP01_captions_vi_phrases.srt` | 31 cue, tối đa hai dòng; timing cụm câu trong cửa sổ TTS đã đo. |
| Cache giọng đầy đủ | `ep01_gravity/audio/EP01_VOICE_SOURCE.zip` trong Git | 37 tệp, 11.170.065 byte, đủ raw/clean/track kể/script/tham số/timing. |

Cache giọng ở commit `4aee9985e730e4f10727fb5805420afc7b4d4c9d`, SHA256 `64de1b311a9dc0fbee3cdcf4efa924a09280e77a0186bb3e4ecf86a8fd368134`. Tệp local tương ứng là `audio/EP01_VOICE_SOURCE_GIT.zip`. Bản này bỏ một MP3 track kể bị trùng chức năng; các media nguồn giữ lại không đổi byte. `source_cache_commit.json` ghi commit upload; trường `render_commit` trong tệp đó là mốc lịch sử G1, không phải nguồn render G2.

Mix nguồn đã đo khoảng −18,38 LUFS, true peak −1,50 dBTP, không có sample bị clipping; đã giải mã đầy đủ. Đây là số đo **WAV nguồn**, không tự coi là kết quả đo AAC sau khi ghép. Chờ kiểm media cuối để ghi số đo cuối nếu thực hiện.

Một lượt ASR cục bộ đã nhận dạng đủ cả 14 phần lời kể. Có một khác biệt chưa xác nhận tại S10, khoảng 68,66–69,28 giây: kịch bản “ghế đã nghiêng”, ASR “ghế đẳng yên”. Chưa đủ bằng chứng kết luận TTS đọc sai nên không tự ghi âm lại. **Không thể nghe âm thanh trực tiếp trong công cụ hiện tại; không ghi “đã nghe duyệt”.** Chi tiết và giới hạn ở `audio/qa/ASR_REPORT.md`.

## 6. Trình tự sản xuất EP01 đã áp dụng

### Prepare — chốt điều cần kể và tài nguyên cần xuất hiện

Từ hook/quy luật, lập các beat rồi shot với thông tin cần thấy, nhân vật, hành động, camera, ánh sáng và âm thanh. Chọn cảnh sân nhà/làng nhỏ phù hợp truyện; tái sử dụng house/rig/cast của tác giả và bổ sung đúng các model đạo cụ còn thiếu. Tạo TTS theo từng phần, đo thời lượng thật và cập nhật shot range trước khi chốt animation.

Không cần tạo mọi tài nguyên cho cả thị trấn. Tài nguyên đã duyệt được giữ nguyên để dành thời gian cho kể chuyện, contact và diễn xuất.

### Build — dùng nguồn tác giả và phần bố trí riêng

`scene/build_ep01.py` dùng API scene/move của tác giả để tạo bake từ cast, asset registry và shot timing. `scene/render_ep01.py` nhập model nguồn, dựng bối cảnh cần thiết, áp bake và gọi renderer tác giả. Các thao tác phục vụ tập này nằm ở phần kết nối riêng; không sửa trực tiếp engine gốc.

Điểm ngồi, tay vịn, đầu dây và mặt đất phải lấy từ hình học thực của model đang dùng để hành động đọc được. Trong EP01, lỗi contact cụ thể đã được tìm bằng ảnh/clip thật rồi sửa đúng nguyên nhân; không dựa riêng vào kết quả bake hoặc screenshot đẹp để kết luận mọi chuyển động đã đúng.

### Preview — xem phạm vi có vấn đề thực tế

Đã có ảnh thật cho bố cục và ánh sáng; clip ngắn cho tiếp xúc dây và chân ngồi. Chọn renderer EEVEE của tác giả, preset final 16 samples sau so sánh thực tế: preset preview làm bóng chạm đất yếu hơn; Cycles thử nghiệm không đem lại lợi ích thời gian và làm đổi sắc thái. Không tiếp tục đổi engine khi đã đủ cơ sở chọn.

Các lượt kiểm sửa lỗi được thu hẹp vào frame/cảnh liên quan. Nếu bằng chứng hiện hành đã đủ thì không dựng lại test cũ. Mục này ghi cách làm đã áp dụng, không yêu cầu một số lượng cố định frame/clip cho mọi truyện.

### Produce — render đúng phạm vi trên GitHub

Workflow ở `.github/workflows/ep01-gravity.yml`. File local `production/ep01-gravity.yml` là bản nguồn tương ứng. Đường dẫn trong repository dùng tiền tố `ep01_gravity/`; thư mục làm việc cục bộ dùng `EP01_BUILD/`.

1. `production/run_config.json` xác định phạm vi đã chốt. Thay đổi file này trên nhánh nhiệm vụ là trigger của workflow; commit chỉ sửa tài liệu/checkpoint không tự render lại.
2. `production/plan_run.py` xác nhận task, số frame và matrix. G2 gồm 40 phần liên tiếp, mỗi phần 57 frame, bao phủ frame 1–2.280, tối đa 20 job đồng thời.
3. Mỗi job checkout đúng commit tác giả, chạy `render_v10/VERIFY_SOURCE.py`, cài runtime V10 không thay code đã khóa. Workflow có bước cập nhật APT chặt chẽ trước adapter; runner là Ubuntu 24.04.
4. `production/render_job.py` kiểm pin tác giả, checksum asset, tạo bake và đối chiếu SHA256 dự kiến trước khi render. Sau render kiểm PNG, encode H.264 CRF 16, `yuv420p`, 24 fps, giải mã MP4 và ghi receipt.
5. Artifact mỗi phần giữ MP4, ảnh đầu/giữa/cuối, bake, receipt và thông tin nhập asset. Tên gồm part và lần chạy; output thành công có thể giữ lại qua lần phục hồi.
6. Nhận và kiểm output khi có. Với lần G2, đã đối chiếu checksum/ZIP, head/bake/source, frame count và full decode cho 38 phần hiện có; xem thêm ảnh/chuỗi frame tại những hành động và cut liên quan.

Frame của phần `n`: từ `(n − 1) × 57 + 1` đến `n × 57`. Thông số 95 giây / 2.280 frame / 40 phần là cấu hình EP01 đã dùng, không phải yêu cầu mặc định cho một video bất kỳ.

### Assembly — hình, âm thanh, rồi phụ đề

`production/assemble.py` lấy các receipt từ artifact của run, đối chiếu đủ part, cùng head/render identity và phủ đúng 1–2.280. Nó concat hình, ghép mix nguồn thành AAC 192 kbps, sau đó mới burn phụ đề bằng DejaVu Sans. Kiểu hiện hành: cỡ 22, outline 2, margin dưới 26, căn giữa.

Các đầu ra dự kiến đã được code định nghĩa:

- `EP01_clean.mp4`: hình cùng TTS/âm thanh, chưa burn phụ đề.
- `EP01_Gravity_Village_VI.mp4`: bản có phụ đề.
- `EP01_captions_vi_phrases.srt`, `ASSET_ATTRIBUTION.md`, `AUDIO_ATTRIBUTION.md`.
- `ffprobe_final.json`, `assembly_receipt.json`.

Assembly chạy giải mã MP4 rồi kiểm 2.280 frame, 24 fps, 1080p, audio 48 kHz và thời lượng khoảng 95 giây. Receipt hiện được thiết kế để ghi `REQUIRES_FINAL_REVIEW`; việc job xanh không tự đồng nghĩa bản phim đã được duyệt hình ảnh.

Nếu lỗi chỉ ở ghép, âm thanh hoặc phụ đề, sửa bước hậu kỳ và dùng lại hình đã đạt. Không cần render lại 3D cho lỗi hậu kỳ.

## 7. Những vấn đề đã gặp và cách xử lý có bằng chứng

| Vấn đề quan sát được | Nguyên nhân/điều đã xác nhận | Cách đã sửa, phần giữ lại |
|---|---|---|
| Cốc mở đầu bị che | Các nhân vật giới thiệu xuất hiện quá sớm | Giới hạn vai giới thiệu ở S02, giữ cốc/bối cảnh nguồn. |
| Dây trông dẹt, đường dây đi qua thân | Hướng mesh/normal và bố trí contact chưa đúng | Sửa cách biến dạng mesh dây gốc, điểm nắm và bố trí actor; giữ model/UV/material nguồn. |
| Đầu dây đổi chiều dài đột ngột lúc chạm tay | Chuyển trạng thái tại Bo 44,8 s và bố 60,7 s | Cho đầu dây chuyển liên tục trước contact; clip sửa lỗi đã kiểm frame thật. |
| Chân Gary xuyên mặt ghế sau hai cử chỉ thân | `act.pose()` gốc bù chân kiểu đứng khi thiếu thông số chân | Truyền rõ `legs.swing: 95` cho đúng hai lời gọi; giữ tư thế ngồi trong các đoạn liên quan và kiểm clip đá chân. |
| Diều và dây bất ngờ bật hiện giữa S02 | Điều kiện visibility bắt đầu ở 12,2 s | Chuyển cả hai sang cut S02 ở 10,0 s; kiểm frame 241, 293, 294. |
| Một job G1 không tìm được package runtime | Package catalog lookup không thành công trên runner đó | Pin Ubuntu 24.04, cập nhật APT có log trước adapter nguyên bản. Không suy đoán một nguyên nhân mạng chưa chứng minh. |
| G2 phần 02 và 24 dừng ở setup | Cài runtime quá timeout 8 phút trong lúc tải package; chưa đến render | Chạy native retry đúng các job lỗi. 38 phần thành công vẫn dùng lại. Lần phục hồi đang render ở mốc của bản nháp. |

Các sửa đổi chân Gary và visibility diều tạo bake G2 mới. Run G1 `48620448896` đã bị hủy vì lỗi hình ảnh xác nhận; không trộn output G1 vào bản G2. Kiểm ảnh hưởng cho thấy không có một phần MP4 đầy đủ nào của G1 được duyệt để tái sử dụng trực tiếp với bake hiện hành. Điều này không ảnh hưởng việc tái sử dụng asset và audio gốc.

Bằng chứng sửa chân Gary: run `48628933232`; bằng chứng diều vào đúng cut: run `48630512397`; các báo cáo thay đổi trong `scene/gary_seat_fix/impact.json` và `scene/kite_visibility_fix/impact.json`.

### Phục hồi đang diễn ra ở mốc bản nháp

Lần đầu của G2 có 38/40 phần thành công. Phần 02 là frame 58–114; phần 24 là frame 1.312–1.368. Cả hai thiếu tổng cộng 114 frame, tương đương 4,75 giây hình.

Lệnh rerun failed jobs đã được nhận; lần thứ hai có job `149606685271` và `149606685592`. Cả hai đã vượt qua cài runtime và vào render. Đây là thử lại cùng source/head/bake, không phải khởi động một bản phim khác. Chờ artifact thật để xác nhận thành công, không coi việc gửi lệnh là đã có media.

Phiên theo dõi trước đó từng bị ngắt khi môi trường kết nối lại, khiến phục hồi không được gửi ngay lúc hai job dừng. Khi tiếp tục công việc cần đọc trạng thái thực từ GitHub; không giả định một vòng theo dõi vẫn sống sau ngắt phiên.

Khi lấy danh sách job/artifact, dùng API có `per_page=100` để thấy đủ 40 phần, thay vì bỏ sót trang sau. Artifact tải về cần được nhận đúng ID của G2, vì các lần trước cũng dùng tên `part_XX`.

## 8. Những mục phải bổ sung khi có bản cuối

Đây là các đầu việc còn thiếu của EP01 đã được giao, không phải đề xuất thêm vòng kiểm mới.

| Mục còn chờ | Nội dung cần điền sau khi làm thật |
|---|---|
| Phục hồi 02 / 24 | Job conclusion, artifact ID/digest, receipt, kết quả giải mã/kiểm phần liên quan. |
| Ghép 40 phần | Artifact cuối, run attempt, checksum archive, receipt cùng nguồn, đúng số frame và thời lượng. |
| Media bàn giao | Tên, dung lượng và SHA256 của MP4 cuối, MP4 clean và các tệp đi kèm. |
| Hình ảnh bản cuối | Các đoạn/cut thực sự đã xem, lỗi có phát hiện và cách sửa, kết luận trong đúng phạm vi quan sát. |
| Âm thanh sau ghép | Audio stream/decode/thời lượng/mức âm đã đo nếu có; tiếp tục ghi rõ giới hạn không nghe duyệt. |
| Phụ đề | UTF-8, chữ tiếng Việt và hiển thị/phân bố thông thường trên bản cuối; không kiểm che mặt theo frame. |
| Nghiệm thu quy trình | Ngày chốt, commit vận hành đã xác nhận, các tài nguyên dùng lại, những giới hạn còn tồn tại. |

Không dùng cụm “không có lỗi tuyệt đối” hoặc “đã nghe/xem toàn bộ” nếu thao tác thực tế không hỗ trợ điều đó. Báo cáo kết quả cụ thể: kiểm gì, phạm vi nào, có phát hiện lỗi thực chất hay không.

## 9. Cách tiếp nhận và dùng lại sau khi EP01 hoàn tất

Khi đã có nghiệm thu cuối, bản hướng dẫn được hoàn thiện sẽ trỏ tới code và cache trong repository, các output cuối cùng và báo cáo kiểm tra. Không tạo Master V4 hoặc Render Control V11. Bộ gốc vẫn là `ROBLOX_CHAT_MASTER_V3.zip` và V10.

Người tiếp nhận bắt đầu từ `00_READ_FIRST.md`, `AGENTS.md`, `PRODUCTION_RULES.md`, `CHECKPOINT.md`, rồi đọc checkpoint EP01 hiện hành và tài liệu liên quan đúng bước đang làm. Những mô tả lịch sử như “asset chưa duyệt”, “20 job đang chạy” hoặc `uploaded:false` phải được hiểu theo mốc tạo của chúng; dùng receipt/commit/báo cáo mới hơn để xác định kết quả thực tế, không tự lặp lại phần đã xong.

Tài nguyên có thể dùng lại gồm code tác giả đã pin, runtime V10, cách nhập asset, cast/rig/move/camera, model nhà/đồ vật, cache TTS, SFX, font, cách ghép video và dữ liệu kiểm sửa lỗi. Nội dung từng cảnh và timing cần theo câu chuyện mới, chỉ bắt đầu sau khi EP01 và workflow đã hoàn tất.

Các script EP01 hiện tại chứa hằng số riêng cho phim: `task_id`, 95 giây, 24 fps và 2.280 frame. Khi được giao một phạm vi khác sau này, phải làm cho scene/timing/config và các kiểm tra tương ứng thống nhất; **không chỉ đổi một số trong JSON rồi coi đây là runner tổng quát**. Đây là giới hạn thực tế của implementation hiện hành, không phải yêu cầu làm một framework mới ngay bây giờ.

## 10. Danh mục bằng chứng trong workspace

Các đường dẫn dưới đây tính từ `EP01_BUILD/`; trong repository dùng `ep01_gravity/` cho phần đã đồng bộ.

| Tệp | Chức năng |
|---|---|
| `current_run.json`, `CURRENT_STATUS.md` | Điểm tiếp tục; cần cập nhật sau recovery/assembly. |
| `quality_findings.json` | Lỗi đã quan sát, sửa và các run chứng minh. |
| `production/run_config.json` | Phạm vi G2 hiện hành. |
| `production/plan_run.py`, `render_job.py`, `assemble.py` | Lập matrix, render có đối chiếu nguồn, ghép hậu kỳ. |
| `production/ep01-gravity.yml` | Bản local của workflow GitHub. |
| `render_v10/SOURCE_LOCK.json`, `VERIFY_SOURCE.py` | Khóa nguồn và runtime V10. |
| `scene/build_ep01.py`, `render_ep01.py`, `scene_assets.json` | Bố trí/animation/import riêng EP01. |
| `assets/acquisition_registry.json`, `ATTRIBUTION.md` | Byte nguồn, provenance và credit asset. |
| `audio/measured_voice_timing.json`, `shot_ranges_audio_timed.json`, `audio_mix_cues.json` | Timing thật và cue âm thanh. |
| `audio/qa/ASR_REPORT.md`, `asr_findings.json` | Kiểm nội dung TTS cùng giới hạn. |
| `source_cache_commit.json` | Nguồn cache giọng đã upload. |
| `render_outputs/production_g2/production_review_story.json` | QA phần 01–20, frame thật đã xem. |
| `render_outputs/production_g2/production_review_assets.json` | QA phần 21–40, frame thật đã xem. |
| `release_draft/evidence_manifest_draft.json` | Ảnh chụp checksum và trạng thái để hoàn thiện bản phát hành. |

**Kết luận hiện tại của bản nháp:** đủ bằng chứng để lưu lại phương pháp đã dùng và bảo toàn tài nguyên; chưa đủ để gọi EP01 hoặc workflow là đã hoàn thành. Chờ hai phần phục hồi, assembly và kiểm bản video cuối.
