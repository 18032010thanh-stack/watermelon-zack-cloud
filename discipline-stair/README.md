# Discipline staircase — dự án dựng lại video

Đích xuất: **1080 × 1920, 30 fps, 1107 frame, 36,90 giây hình**. Reference SHA-256: `60daf1dc799d2a551fc5537a9dcc15e79a811c395009470425843bf305fa5605`.

## Cách dựng

Blender 5.0.1 / Cycles CPU tạo hình từ các polygon, nét và rig phẳng có chiều sâu theo phép chiếu. Bối cảnh tối, cầu thang, nhân vật, đạo cụ và hiệu ứng đều do code tạo. Cách dựng này phục vụ phong cách đồ họa của video tham chiếu; không phải kết luận về phần mềm tác giả gốc sử dụng.

- `stage.py`: hình học cầu thang, nền, góc nhìn, chiếu nghỉ và ánh sáng cuối.
- `motion.py`: đồng hồ thời gian F0–F1106, bước chân, IK tay/chân, tiếp xúc, giữ/thả, đòn đánh, quỹ đạo ném và điều phối nhân vật.
- `props.py`: các bộ phận cửa, TV, điện thoại, đồ ăn, slot, bàn đồ uống, giường/tủ/đồng hồ; các pha chuyển động và burst.
- `canvas.py`: lệnh hình học trong hệ 1080 × 1920, phép chiếu, lớp trước/sau và loại hình ngoài khung.
- `render.py`: chuyển lệnh sang mesh, font và shader Blender; glow liên tục, cache vật liệu, render PNG và manifest.
- `ci_contract.py`, `ci_plan.py`, `ci_run.py`: kiểm yêu cầu, chia frame, chạy renderer, kiểm kích thước/hash/giải mã và lưu receipt.
- `assemble.py`: chỉ ghép một tập frame đã kiểm, cùng head commit và cấu hình; kiểm video và âm thanh sau xuất.
- `camera_fit_receipt.json`: tọa độ dùng để khớp camera theo ảnh nguồn.

## Chạy trên GitHub

Workflow `.github/workflows/discipline-stair.yml` chỉ dành cho nhánh `discipline-stair-20261211`. Một commit thay đổi nội dung thuộc dự án này sẽ chạy request đang nằm trong `render_request.json`. Vì vậy hãy sửa `request_id`, phạm vi frame và cấu hình trước khi đẩy lượt render mới.

Core vận hành V10 được giữ nguyên tại `ops/render-control-v10`. Workflow kiểm `VERIFY_SOURCE.py`, cài Blender 5.0.1 từ archive có hash cố định, dùng action tham chiếu bằng full SHA, rồi tải lên artifact riêng cho từng shard/commit/attempt. Không chạy bộ setup EP02 cũ cho cảnh này.

Một technical receipt thành công xác nhận tệp và phạm vi frame hợp lệ. Nó không chứng minh bản dựng đã giống hình nguồn; vẫn cần đọc ảnh và chuỗi chuyển động.

### Render một đoạn bằng CLI

```bash
blender --background --python-exit-code 1 \
  --python discipline-stair/render.py -- \
  --config discipline-stair/render_request.json \
  --start 0 --end-exclusive 90 --output output/probe
```

Frame xuất mang tên `frame_000000.png` tới `frame_001106.png`. Số frame nguồn luôn bắt đầu từ 0; Blender nội bộ dùng `source_frame + 1`. Mỗi frame được tính trực tiếp từ chỉ số thời gian, nên các shard không phụ thuộc lịch sử chạy.

### Ghép bản đầy đủ

Tải artifact theo ID và kiểm SHA-256/CRC bằng V10. Mỗi thư mục shard cần có `receipt.json`, `render_manifest.json`, `download_receipt.json` và các PNG đúng tên. Đặt riêng đúng tập shard được chọn, không trộn receipt lỗi hoặc attempt cũ vào thư mục ghép.

```bash
python discipline-stair/assemble.py \
  --artifacts /absolute/path/to/selected_verified_shards \
  --head-sha RENDER_COMMIT_SHA \
  --audio /absolute/path/to/supplied_reference.mp4 \
  --output /absolute/path/to/DISCIPLINE_REPLICA_V1.mp4
```

Âm thanh dùng track của file tham chiếu do người dùng cung cấp, được trim về 36,90 giây. Cần truyền file đó khi ghép vì repo chỉ chứa hệ dựng hình. Phần hình thành phẩm lấy từ PNG Blender đã render trên GitHub.

Video xuất H.264, yuv420p, 1080 × 1920, 30 fps; AAC stereo khi có âm thanh; metadata BT.709 limited range. Pipeline giữ các giá trị màu hiển thị đã fit từ ảnh nguồn, không thực hiện xử lý HDR.

## Các lượt kiểm đã có

| Lượt | Phạm vi | Runtime | Trạng thái kỹ thuật |
|---|---|---|---|
| P01 / commit `3681f6ae` | 8 ảnh 1080 × 1920 / 8 samples | Blender 5.0.1 trên GitHub | Đủ ảnh, hash/CRC/decode PASS |
| P02 / commit `aa08c974` | 4 đoạn × 45 frame / 540 × 960 / 16 samples | Blender 5.0.1 trên GitHub | Đủ 180 ảnh, 4 job PASS |
| P03 / commit `c188f017` | 12 ảnh 1080 × 1920 / 32 samples | Blender 5.0.1 trên GitHub | Đủ 12 ảnh, 4 job PASS |

Sau P02, đã tiếp tục hiệu chỉnh bố cục đạo cụ, vị trí Distraction, tư thế ghì Doubt, độ tối bối cảnh, chiều cao chữ và lớp sáng chiếu nghỉ. Các ảnh/clip chẩn đoán trước đó không đại diện toàn bộ các sửa đổi mới này. Request hiện tại và commit của run là căn cứ tái tạo chính xác mỗi lượt xuất.

## Yêu cầu xuất đầy đủ

Request `final-f01-v004` giữ 1080 × 1920, 32 samples, chia chính xác [0,1107) thành 16 shard, mỗi shard tối đa 70 frame. Trần song song 16 để dùng slot khi GitHub có sẵn; số job chạy thực tế còn phụ thuộc các workflow khác và giới hạn tài khoản. Sau P03 chỉ điều chỉnh vị trí nhãn khi chạm mép ảnh để chữ không bị cắt, cùng cấu hình chia việc; không đổi rig hoặc đạo cụ.
