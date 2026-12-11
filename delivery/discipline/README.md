# Discipline — bộ ghép thành phẩm V1.1

Ảnh đã được Blender render trên GitHub tại commit `ec43a851996c767e95bfb10e3df790c719d95275`, run [48753618449](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48753618449). Mã tạo hình và workflow tại `discipline-stair/` của commit đó là nguồn chuẩn của 1.107 PNG.

Thư mục này chứa bản sửa của **bộ ghép MP4**, không phải lượt render ảnh mới. Lượt encode đầu đã bị bước kiểm cuối chặn vì FFmpeg chỉ ghi `color_range=tv` và `color_space=bt709`, còn `color_primaries` / `color_transfer` vắng mặt. Bản V1.1 ghi tường minh H.264 VUI bằng `h264_metadata` và MP4 `colr` bằng `write_colr`, đồng thời giữ nguyên toàn bộ kiểm tra hash, phạm vi frame, decode và metadata. Không bỏ qua gate bị lỗi.

```bash
python delivery/discipline/assemble.py \
  --artifacts /absolute/path/to/selected_verified_shards \
  --head-sha ec43a851996c767e95bfb10e3df790c719d95275 \
  --audio /private/path/to/supplied_reference.mp4 \
  --output /absolute/path/to/DISCIPLINE_REPLICA_V1.mp4
```

Mỗi thư mục shard cần PNG, `receipt.json`, `render_manifest.json` và `download_receipt.json`. Dùng V10 `artifact_manager.py --run 48753618449 --root artifact-cache --sync ARTIFACT_ID` để tải/kiểm ZIP; sau khi giải nén, sao chép receipt chuẩn `artifact-cache/18032010thanh-stack/watermelon-zack-cloud/48753618449/ARTIFACT_ID.json` thành `download_receipt.json` cạnh receipt do renderer tạo.

Tham số `--head-sha` là **commit tạo PNG** nêu trên, không phải commit chứa bộ ghép V1.1. Báo cáo xuất kèm video ghi `assembly_revision` và SHA-256 của chính script ghép để tách hai danh tính này rõ ràng. Âm thanh lấy từ file nguồn do người dùng cung cấp, được trim về 36,90 giây. Video giữ H.264 CRF16, 1080 × 1920, 30 fps, 1.107 frame; audio AAC stereo.

Nhánh bàn giao không kích hoạt workflow render, và không đổi nhánh render đã hoàn tất. Code này chỉ sử dụng Python chuẩn cùng FFmpeg/ffprobe.
