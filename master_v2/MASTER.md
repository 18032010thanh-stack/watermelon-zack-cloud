# Sổ chạy sản xuất

[Nhánh phim](https://github.com/18032010thanh-stack/watermelon-zack-cloud/tree/roblox-master-v2-rewind-clock-8min) kế thừa Master V2 learning 206ecbfc1a7caf1821e4d5f085df0fd36835ade0. R01 V8 3384988bff211f40483c8842c21b7991a4257aaa là tham chiếu bất biến. Không chạy các workflow cũ.

## Khôi phục

Dùng Git, Python 3.12 và checkout rời. Lấy SHA phiên bản phim ở START_NEXT_CHAT.txt hoặc bản ghi kèm gói. Bên trong checkout, khôi phục engine và kiểm tra trước khi tạo bất kỳ yêu cầu render nào.

```bash
git clone --sparse --filter=blob:none --single-branch -b roblox-master-v2-rewind-clock-8min https://github.com/18032010thanh-stack/watermelon-zack-cloud.git clock
cd clock
git sparse-checkout set .github/workflows master_v2 rewind roblox_master_v2 r01_newspaper ep01_gravity/assets ep01_gravity/render_v10
git init author
git -C author fetch --depth=1 https://github.com/CocajolaOffical/town-story-engine.git 709befbdfc002d8065014fffa1e86fe174f5b930
git -C author checkout --detach FETCH_HEAD
PYTHONDONTWRITEBYTECODE=1 python master_v2/restore.py
```

Không đưa author vào commit. Để dùng lại checkout khác của engine, đặt R01_AUTHOR_ROOT đến thư mục đó. Đọc ASSET_MANIFEST.json theo thư mục gốc repo, riêng tiền tố author chỉ sang checkout của engine. Xác minh 55 tệp khóa trước khi chạy. Nếu cây nguồn sai, dừng và tạo lại checkout đúng SHA, giữ bản sửa hiện có.

## Dựng và render

1. Dùng rewind/edit.txt làm bảng dựng. Mỗi dòng gồm giây kết thúc, stage, chủ thể máy, hành động, lời theo vai và hiệu ứng theo giây nội bộ. Đổi thoại trước khi khóa giây. Chạy python rewind/plan.py. SHOT_MANIFEST.json dùng khoảng toàn cục bắt đầu ở 0 và không gồm điểm cuối. Trong Blender khung đầu của mỗi shot là 1. Quan hệ là global = start + local − 1.
2. Giữ nguyên hai cây gốc và adapter author. StoryScene, walk_for, seated, part_anchor ở r01_newspaper/scene/full_story.py. Vai đi qua full_sets.py và repair_exterior_sets.py. Tư thế và rig nằm trong author/bounce/core/anim.py, author/bounce/moves và author/blender/rbx_import.py. Phim dùng rewind/bake.py cho storyboard chuyển động và rewind/adapter.py cho asset, biểu cảm, hiệu ứng. Chỉ runner sao chép callback vào cây tạm.
3. Khi thoại thay đổi, tăng audio.lock trên nhánh riêng. rewind-sound.yml tải mô hình đã pin, ghép thêm bản thu có quyền và tạo miệng theo năng lượng. Giữ cả artifact gốc, sao chép speech.json, mouth.json, audio_receipt.json, cập nhật run-id và name tương ứng của phần ghép. Kiểm thông tin bản quyền trong NOTICE.md. TTS có biến thiên, không ghi đè bản đã khóa.
4. Tăng bake.lock để chạy kiểm tra kỹ thuật toàn timeline. Thay probe.json chỉ khi cần thử một số khung rủi ro. Các job public chạy Ubuntu 24.04, Blender 5.0.1 xác thực archive, EEVEE ở 24 samples, ray tracing và shadow_budget_1_6. Mỗi lần sửa camera hoặc tiếp xúc phải đánh giá lại bằng chứng bị tác động.
5. Chạy python rewind/control.py plan trên cấu hình đã khóa. Chỉ thay dispatch.json nếu thực sự cần một lô production mới. Mỗi phần có đoạn frame, nguồn, SHA, thời gian và clip H.264. Render xong sẽ tải các phần và mix đã chọn, ghép theo thứ tự, kiểm giải mã, tạo contact sheet và nhật ký âm hình.
6. Nếu một phần lỗi, dùng Re-run failed jobs trên đúng lượt chạy sau khi kiểm nguyên nhân. Không tạo push mới cho lỗi runner thoáng qua. Tệp film-RCxxx_yyyy chứa part.json và clip. Giữ phần thành công. Nếu thay nội dung, so dependency, mã bake, profile và hash trước khi nhập lại. Không đổi tên tệp để vượt kiểm tra. Re-run không dùng được mã đã sửa sau commit.
7. Xem toàn phim đúng một lượt tổng hợp. Dùng markers.log khoanh vùng, xử lý P0 và P1 theo nhóm, chỉ xác minh phần sửa và đường nối. Chỉ đổi tên candidate sang FINAL sau khi đạt điều kiện. Giữ bản copy ngoài artifact có hạn dùng và kèm NOTICE.md.

## Sang phim tiếp

Tách nhánh riêng từ bản đã xác minh, dùng manifest và khóa nhân vật của Master. Tạo namespace dự án mới. Thay mốc phân đoạn, lớp dữ liệu stage, câu chuyện, cue, shot, thời lượng và thiết lập kiểm trong plan, preflight, control. Đổi bộ lọc nhánh và đường dẫn workflow trước khi push. Không kế thừa dispatch, mốc hiệu ứng, audio lock hay mã run của phim cũ. Xác minh phục hồi lại sau khi cập nhật registry. Tập phim này chưa là mẫu tự động cho mọi kịch bản.
