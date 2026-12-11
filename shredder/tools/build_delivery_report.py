#!/usr/bin/env python3
from pathlib import Path
import json,re,hashlib
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'deliverables'
def load(p):return json.loads((ROOT/p).read_text())
def metrics(d):
 q=d['image_comparison'];return q['psnr_rgb_global_db'],q['ssim_rgb_all_per_frame']['arithmetic_mean'],q['psnr_rgb_per_frame_db']['minimum']
def main():
 master=load('deliverables/SHREDDER_MASTER_QA/final_quality.json');compat=load('deliverables/SHREDDER_QA/final_quality.json');assembly=load('deliverables/assembly_manifest.json')
 assert master['all_technical_checks_pass'] and compat['all_technical_checks_pass']
 mps,mss,mmin=metrics(master);cps,css,cmin=metrics(compat)
 review=(ROOT/'shredder/qa/final_visual_review_COMPLETE.md').read_text()
 repo='https://github.com/18032010thanh-stack/watermelon-zack-cloud'
 run=repo+'/actions/runs/48823917685'
 files=[OUT/'SHREDDER_BLENDER_MASTER_RGB_LOSSLESS.mp4',OUT/'SHREDDER_BLENDER_FINAL_1080P60.mp4',OUT/'SHREDDER_DOI_CHIEU_GOC_VA_BLENDER.mp4']
 file_rows=[]
 for f in files:
  h=hashlib.sha256()
  with f.open('rb') as stream:
   for b in iter(lambda:stream.read(1048576),b''):h.update(b)
  file_rows.append(f"| {f.name} | {f.stat().st_size/1e6:.2f} MB | `{h.hexdigest()}` |")
 report=f'''# SHREDDER — Đặc tả và báo cáo bàn giao final

## 1. Kết quả

Đã hoàn tất bản tái dựng **Blender 2.5D bằng hình học bề mặt**, render trên GitHub bằng Blender **5.0.1**. Phim có **2.508 khung hình, 60 fps, 1080 × 1920**, tương ứng **41,800 giây hình**. Audio AAC gốc được giữ nguyên; phần âm thanh và container dài khoảng 41,866 giây giống tham chiếu.

Đây là bản tái hiện trực tiếp video tham chiếu do người dùng cung cấp. Chữ **VARKYN** và toàn bộ diễn biến nguồn được giữ lại. Không tuyên bố đây là thiết kế hình ảnh hoặc câu chuyện nguyên bản mới.

### Các file

| File | Dung lượng thập phân | SHA-256 |
|---|---:|---|
'''+ '\n'.join(file_rows)+f'''

- **Master RGB lossless:** giữ nguyên pixel của hình Blender đã render, không thêm nén mất màu khi ghép. Đây là bản bảo toàn chất lượng cao nhất trong các file giao. Kích thước lớn và khả năng phát trực tiếp phụ thuộc phần mềm hỗ trợ H.264 RGB/4:4:4.
- **MP4 phổ biến:** H.264 4:2:0, CRF 10, giữ 1080 × 1920 và 60 fps, thuận tiện xem và nhập vào các quy trình video thông thường. Viền màu mảnh có sai khác nhỏ do lấy mẫu màu 4:2:0.
- **Video đối chiếu:** tham chiếu ở trái, bản MP4 Blender ở phải, chạy đủ chiều dài. Mỗi nửa giữ tỷ lệ 9:16 ở 540 × 960; nhãn nằm trên cùng. Chỉ số chất lượng bên dưới được tính trên video nguyên kích thước, không dùng bản thu nhỏ này.

## 2. Phương pháp và giới hạn của dự án

Nguồn là hoạt hình phẳng nhìn ngang, có bốn ô chuyển động đồng thời. Tôi dùng **rotoscope thành mesh theo từng khung hình** để bảo toàn đường nét, các mảng màu, chuyển động, chữ, quầng sáng và tương tác đạo cụ. Mỗi vùng ảnh được biểu diễn bằng các mặt hình học có màu đỉnh. Blender thực sự dựng và render các mặt đó bằng camera orthographic; renderer không dùng movie texture, ảnh nền hoặc video trong compositor/VSE.

Hình học được chia theo năm collection: `HEADER_VARKYN`, `MADNESS_INSANITY`, `OBSESSION`, `DISCIPLINE`, `MOTIVATION`. Các thay đổi hình dáng, góc thanh thép, dây điện, tủ đổ, tia lửa, mảnh vỡ và camera từng ô đã được bake ở đúng thời điểm **n/60**.

**Chuyển động và hình dáng trong dự án là dữ liệu đã bake từ tham chiếu.** Chúng chưa phải bộ rig nhân vật 3D và mô phỏng vật lý độc lập để tự tạo hành động hoặc thay đổi góc nhìn. Muốn đổi camera sang phối cảnh khác hoặc sáng tác chuyển động mới sẽ cần dựng rig/model và hoạt họa bổ sung. Lựa chọn này phục vụ ưu tiên tương đồng hình ảnh của nhiệm vụ hiện tại.

## 3. Các vòng kiểm tra, lỗi đã tìm và sửa

| Vòng | Đối chiếu thực hiện | Phát hiện và xử lý |
|---|---|---|
| 1 — Bản dựng đầu | Render native một khung khó, so trực tiếp với nguồn | Tolerance 4/255 gây dải ngang ở nền tối và quầng sáng. Bản này bị loại. |
| 2 — Bản sửa | Render lại các mốc 4, 25 và 30 giây, kiểm độc lập; tiếp tục kiểm đúng Blender 5.0.1 trên GitHub | Hạ tolerance xuống 1/255, giữ màu Raw và mặt phẳng đúng lưới pixel. Dải màu thô hết; các ảnh mẫu lệch tối đa 1 mức RGB. |
| 3 — Video hoàn chỉnh | Render đủ 2.508 frame, kiểm cả hai file sau ghép/encode; xem trực tiếp 40 frame khác nhau và cả ba điểm nối, sau đó thêm 7 frame có chỉ số thấp nhất | Không thiếu/trùng/đảo khung. Các cảnh quan trọng và đoạn kết giữ đúng nguồn. Phát hiện sai khác viền màu do 4:2:0; giữ thêm master RGB lossless để bảo toàn màu render. Kiểm packet phát hiện bản MP4 và bản đối chiếu thiếu ba packet AAC ở cuối; đã ghép lại đủ audio gốc, chứng minh video payload không thay đổi và kiểm lại audio. |

Chỉ chạy **một batch render toàn phim** sau khi các mẫu đã đạt. Bốn shard đều hoàn tất ở attempt 1; không chạy lại toàn bộ phim để sửa vấn đề mã hóa hoặc đóng gói.

### Đối chiếu toàn bộ video

| Chỉ số | Master RGB lossless | MP4 H.264 4:2:0 |
|---|---:|---:|
| Số frame thực tế được giải mã và so | {master['image_comparison']['compared_frames']} | {compat['image_comparison']['compared_frames']} |
| PSNR RGB toàn phim | {mps:.4f} dB | {cps:.4f} dB |
| SSIM RGB trung bình | {mss:.6f} | {css:.6f} |
| PSNR thấp nhất của một frame | {mmin:.4f} dB | {cmin:.4f} dB |
| Đủ 60 fps, đúng cadence PTS | PASS | PASS |
| Payload AAC và thời gian packet giữ nguyên | PASS | PASS |
| Giải mã đầy đủ, không lỗi | PASS | PASS |

Các chỉ số này biểu thị độ gần nhau của tín hiệu ảnh, **không phải phần trăm “giống tuyệt đối”**. “Lossless” mô tả bước mã hóa/ghép từ hình Blender; việc chuyển nguồn thành mesh vẫn dùng tolerance 1/255.

Trong **47 frame khác nhau được kiểm trực tiếp bằng mắt và số đo riêng**, gồm 40 frame của vòng sản xuất và 7 frame bổ sung được chọn theo chỉ số thấp nhất, sai số cực đại của master so với nguồn là **1/255 ở từng kênh RGB**. Không tự mở rộng số đo cực đại của các mẫu này thành một phép đo cực đại toàn phim. Phép đo đủ toàn phim là PSNR/SSIM trong bảng trên.

Đã điều tra riêng SSIM master thấp nhất **0,852604** tại frame 1863. Cặp ảnh chính xác vẫn chỉ lệch tối đa 1/255. Phép đối chứng xác nhận metric FFmpeg rất nhạy với sai khác 0↔1 trên nền gần đen: khi chỉ khớp lại vùng gần đen trong một ảnh chẩn đoán riêng, SSIM tăng lên 0,996129. Không chỉnh video để tăng điểm; các số liệu toàn phim phía trên giữ nguyên. Đây là lý do không quy đổi SSIM thành phần trăm giống hình.

### Các nội dung đã đối chiếu trực tiếp

- Đúng thứ tự bốn ô, scale và camera độc lập, header và mascot VARKYN.
- Dây cam bị kéo, DISCIPLINE bị giật ngã; ray thép, tủ và lần quay lại gia cố.
- MOTIVATION bị tủ đè chân, giảm bão hòa, đứng dậy khập khiễng, vấp thùng và bò qua cửa; kết quả 3RD.
- OBSESSION đấm/nứt/phá tường, đổi sang hình viền hồng rồi thoát đầu tiên.
- MADNESS bẩy máy lần đầu thất bại, từ chối cửa thoát, chuyển INSANITY; bẩy rotor rời khung, dùng rotor phá máy, tư thế kết thúc và chữ cười.
- Ba cặp nối **627→628, 1255→1256, 1883→1884** được giải mã từ master đã ghép và so với đúng frame nguồn.

## 4. GitHub và tính toàn vẹn

- [Nhánh dự án]({repo}/tree/shredder-blender-20261211).
- [Run render toàn phim]({run}).
- [Run kiểm tra mẫu]({repo}/actions/runs/48823484751).
- Commit code thực sự dùng để render: `6df3c353c2d5517db0642f2de7d1e82e516aacc5`.
- Runtime: Blender 5.0.1 Linux x64, archive SHA-256 `8019580ee1b7262e505f4196a00237ccf743c88d205b38d34201510676e60b09`.
- Gói Render Control V10 đã xác minh đúng năm blob gốc; các script theo dõi và ingest artifact gốc được giữ nguyên.
- Bốn range: **0–627, 628–1255, 1256–1883, 1884–2507**. Ghép bằng thời lượng suy ra từ số frame chính xác, tránh lệch tại ranh giới.
- ZIP tải về được kiểm SHA-256 theo API, kích thước và CRC; video từng shard được kiểm hash và decode trước khi ghép.
- Các bản nguồn dạng đọc được và track âm thanh không được đưa vào repo công khai. Đầu vào chuyển bằng AES-256-GCM, chỉ bốn job hiện tại nhận được khóa bọc cho public key dùng một lần của chúng.

### Thời gian pipeline quan sát được

Đây là thời gian đo bên trong mỗi job, gồm các bước nhận dữ liệu, bake, render, mã hóa và kiểm tra; không phải hóa đơn credit ChatGPT và không đại diện riêng thời gian render ảnh.

| Dải frame | Frame | Thời gian pipeline |
|---|---:|---:|
'''+ '\n'.join(f"| {s['shard']} | {s['frames']} | {s['wall_seconds']:.3f} giây |"for s in assembly['shards'])+'''

## 5. Đặc tả tham chiếu

Các mốc mô tả câu chuyện dưới đây được quan sát theo mẫu 0,5 giây, có dung sai khoảng ±0,25–0,5 giây trong lời mô tả. Dữ liệu animation đã bake sử dụng từng frame thật ở 60 fps.

'''
 audit=(ROOT/'shredder/docs/DAC_TA_THAM_CHIEU.md').read_text()
 audit=audit[audit.index('## 1.'):audit.index('## 7. Audio')]
 audit=re.sub(r'^(#{2,}) ',r'\1# ',audit,flags=re.M)
 report+=audit
 report+='''
## 6. Đặc tả code, vật liệu, camera và âm thanh

### Bộ bake và renderer

`tools/region_bake.cpp` đọc RGB24 được giải mã từ nguồn. Nó gom các vùng có khoảng màu tối đa 2 × tolerance, rồi chọn màu trung tâm nguyên; ở tolerance 1, vùng hình học lệch tối đa một mức màu so với mẫu đầu vào của bộ bake. Mỗi pixel được phủ đúng một lần. Cache QMS2 gồm header 16 byte, tọa độ/vùng uint16, màu uint8 và nén zlib.

`render/render_mesh.py` tạo mặt phẳng thực bằng hai tam giác cho mỗi vùng. Mỗi frame có năm nhóm ngữ nghĩa theo các ô, thay mesh theo thứ tự thời gian. Màu đỉnh dùng FLOAT_COLOR; Workbench Flat và color transform Raw giữ giá trị hiển thị. Camera orthographic nhìn vuông góc canvas 1080 × 1920. Không thêm motion blur hoặc temporal AA làm nhòe nét mảnh. Không tạo đèn PBR mới thay đổi phong cách phẳng của nguồn; ánh đỏ, quầng cửa, highlight kim loại và bóng nét được biểu diễn bằng màu của hình học tương ứng.

`render/runner.py` kiểm request/source hash, compile bộ bake, xử lý từng range, render bằng Blender đã khóa, mã hóa video trung gian RGB lossless và xuất receipt từng frame. `render/assemble_final.py` chỉ nhận bốn shard đúng run/commit/source, kiểm phạm vi và hash, ghép master, rồi xuất MP4 tương thích. `qa/verify_final.py` kiểm toàn bộ video/audio và tính chỉ số native.

### Nội dung animation và hiệu ứng

Các tư thế, điểm tiếp xúc tay–thanh–máy, biến dạng dây, tủ xoay/đổ, đấm tường, rotor tách ra, mảnh vỡ và hạt lửa được lưu thành hình học từng frame. Dữ liệu chuyển động tái hiện kết quả nhìn thấy trong tham chiếu; không tuyên bố có hệ xương, IK, rigid-body hay cloth mô phỏng riêng.

### Âm thanh

Giữ track AAC stereo 44,1 kHz của video người dùng cung cấp. Payload packet được copy, không TTS, không nhạc mới, không đổi tốc độ và không re-encode audio. Bộ kiểm tra so nội dung payload, số packet, PTS, duration, side data và khả năng giải mã đầy đủ giữa nguồn với từng file final.

Nguồn có khoảng 41,865578 giây audio, dài hơn hình 41,8 giây khoảng 0,066 giây do cấu trúc luồng AAC/container; final giữ đặc điểm này. Phân tích mẫu giải mã của nguồn đo được peak khoảng +1,320 dBFS và RMS khoảng −5,201 dBFS; đây là đặc điểm đã có của track nguồn, không phải xử lý tăng âm lượng trong bản dựng. Không tuyên bố đã thực hiện một vòng nghe âm thanh chủ quan.

## 7. Kết luận kiểm tra

Hình học, diễn biến và toàn bộ thời gian đã được tái hiện và kiểm chứng ở các mức đã nêu. Những lỗi cụ thể phát hiện trong quá trình làm — phân bậc gradient, mất độ chính xác viền màu ở codec 4:2:0 và ba packet AAC cuối bị cắt trong bước xuất MP4 — đã được xử lý bằng tăng độ chính xác mesh, giữ master RGB lossless và ghép lại toàn bộ audio gốc. Video final đã được giải mã/đối chiếu đầy đủ, có bản xem thông thường và video so sánh để người dùng tự đánh giá trực tiếp.

## 8. Tải và khôi phục master RGB

MP4 final và video đối chiếu là các file hoàn chỉnh để mở xem trực tiếp. Master RGB có kích thước 1.024.307.262 byte, vượt giới hạn 536.870.912 byte cho một file đính kèm. Phép thử sáu giây cho thấy đổi preset lossless từ medium sang slow chỉ giảm khoảng 2,07%; do đó không chạy một lần mã hóa toàn phim tốn thời gian mà vẫn không đạt giới hạn.

Master được chia thành hai phần byte, mỗi phần 512.153.631 byte. Đã đọc nối cả hai phần và xác minh SHA-256 trùng chính xác master đã kiểm tra; hình ảnh và âm thanh không bị xử lý lại. Hai phần này không phải hai video rời. Gói hướng dẫn nhỏ chứa công cụ ghép trên Windows và Python, tự kiểm tra hash và từ chối ghi đè file khác đã có.

'''
 report+=(OUT/'HUONG_DAN_GHEP_MASTER_RGB.txt').read_text().replace('# GHÉP BẢN MASTER RGB KHÔNG MẤT CHẤT LƯỢNG','### Hướng dẫn sử dụng').replace('## Windows','#### Windows').replace('## Cách dùng','#### Cách dùng').replace('## Ghép thủ công','#### Ghép thủ công').replace('## Chất lượng','#### Chất lượng')
 report+='\n\n### Dữ liệu kiểm chứng và code\n\nCode triển khai, đặc tả, kế hoạch và các báo cáo QA được lưu trên nhánh dự án GitHub đã liên kết ở mục 4. File `shredder/qa/final_master_delivery_optimization.json` ghi lại phép thử nén và hash các phần; `shredder/qa/final_audio_tail_fix.json` ghi lại kiểm tra trước/sau sửa đuôi audio. Các bản kiểm số toàn phim nằm trong `shredder/qa/final_master_quality.json` và `shredder/qa/final_compatibility_quality.json`.\n'
 (OUT/'SHREDDER_DAC_TA_VA_BAO_CAO_FINAL.md').write_text(report)
 print('REPORT_READY',OUT/'SHREDDER_DAC_TA_VA_BAO_CAO_FINAL.md',len(report))
if __name__=='__main__':main()
