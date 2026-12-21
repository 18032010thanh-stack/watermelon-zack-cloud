# Từ R01 đến Chiếc đồng hồ quay ngược

Thay rig, set, tham số hoặc thời điểm có thể làm sai kết quả. Kiểm lại cùng kiểu cảnh. Trở về tham chiếu 206ecbf trong worktree mới, chỉ phục hồi adapter chịu ảnh hưởng. Không ghi đè baseline.

|Mã|Triệu chứng và nguyên nhân|Cách sửa hoặc đề phòng|Kiểm chứng|Phạm vi|
|---|---|---|---|---|
|L01 STORY|658 khung proof không đủ chứng minh phim hoàn chỉnh|Đếm theo hợp các khoảng toàn cục và lưu QA riêng|18 jobs lịch sử|verified|
|L02 CHARACTER|Đổi màu và tóc toàn cục làm sai nhận dạng|Khóa style_actor theo vai và tên riêng, kiểm lại gần và xa|R01 EXTERIOR_REPAIR_NOTES, RC030|partial|
|L03 EXPRESSION|Tên ảnh sad và angry ngược ý mày mắt|Chuyển nghĩa ở FACE_FILE_FOR_MEANING, không ghi đè ảnh|R01 PREVIEW_REPAIR_REVISION_NOTES, xem bảng mặt|verified|
|L04 POSE|Cánh tay dừng ngang vai, quỳ sai sàn|Dùng joint matrix, root.ground, đo lại khi đổi tỷ lệ|F1423, RC030|partial|
|L05 INTERACTION|Vật bị nhân đôi giữa tĩnh và động|Gắn một nguồn transform, đo điểm tựa theo chuyển động chủ|F1720, F2310|partial|
|L06 PROPS|Đổi pivot làm lệch điểm va chạm|Giữ gốc đáy, tách vật sau tác động, kiểm ba thời điểm|Baker 192 frame thiết kế|partial|
|L07 ENVIRONMENT|Mặt tiền phẳng và thiếu nền lộ ở góc rộng|Nhà đủ chiều sâu, đất và đồi phủ xa, kiểm frustum|RC061/112|partial|
|L08 ENVIRONMENT|Giá đỡ lệch mặt bàn và cửa sổ thiếu cảnh|Dùng support thật, phòng có trần, ngoại cảnh qua cửa|RC023/77, RC019/49|partial|
|L09 PROPS|Tên asset đúng nhưng hình học sai|Kiểm thumbnail, mesh và kích thước rồi mới fit|Bể và 192 tam giác phao ở V7|partial|
|L10 CAMERA|Đảo góc qua ±180 độ hoặc lọt vật chắn|Đi cung ngắn, kiểm đường nhìn và biên ở cả hai đầu|F2271, RC015/46|partial|
|L11 LIGHTING|Tăng sáng làm cháy mặt khi key sai hướng|Tách profile nội ngoại và cân fill, giữ bóng tiếp xúc|R01 F3832, RC030/9|partial|
|L12 VFX|Nguồn và đích nước sinh độc lập|Dùng một kênh tiến độ cho vật, nước và reset|R01 gate3a, RC019/49|partial|
|L13 MOTION|Tích lũy delta khiến render ngẫu nhiên sai|Đánh giá khả năng truy cập từng frame, truyền lỗi ra ngoài|R01 RUNNER_INTERFACE, kiểm 55 file|verified|
|L14 QA|PNG tồn tại sau crash không chứng minh hợp lệ|Bắt buộc mã thoát, receipt và checksum, tách kiểm hình|48742161802 có 132 PNG và 131 receipt|verified|
|L15 RENDER|Nhân thời gian khung đầu làm sai dự báo|Tách setup, first và steady-state cùng preset|Pool V8 69.460 xuống 46.932 s. Loại ca exit139|partial|
|L16 RENDER|Khoảng frame và attempt dễ trộn phiên bản|Khóa cây, bake, cài đặt và checksum từng phần|V2 r02_request, rewind/control.py|partial|
|L17 AUDIO|Metadata âm thanh không bảo đảm nhịp và giọng|Giữ stems, kiểm câu đủ thời lượng và nghe trực tiếp|R02 20s chỉ diagnostic, 50824484336 92 câu|partial|
|L18 INTERACTION|Hai anchor trùng vẫn có thể xuyên mesh|Kiểm mesh tại mốc tiếp xúc và động tác nối|R02 chuyển vị carry 1.02952 xuống 0.19998|partial|
|L19 STORY|Áp nguyên giới hạn lịch sử sang phim mới|Chỉ tái dùng kỹ thuật, giữ quy tắc riêng cho từng phim|480s độc lập, 91 shot|verified|
|L20 RENDER|Máy cài gói thất bại khi nguồn Microsoft trả 403|Giới hạn danh sách apt ở nguồn Ubuntu trên runner|50824975157 job 156857206522 và 50825521276 RC019|verified|
|L21 MOTION|Hai tuyến cắt nhau ở RC067, khoảng cách gốc 0.13|Tách làn chạy, lấy cùng drive cho reset, so khoảng cách gốc|50825650085 và 50826361207|partial|
|L22 CAMERA|RC089 ông già che ngăn vali, RC015 máy trong nhà|Đổi mốc người bán và đưa máy ra phía mặt đường|50824975157 RC089 và 50825521276 RC015|partial|
|L23 AUDIO|Đổi cả mặt khi nói mất lông mày|Giữ vùng mắt và chỉ thay phần miệng bằng mask UV|50825521276 RC030/9, chưa xác minh toàn bộ chuyển động|partial|

Các mốc V7 b8950a5, rebuild 7f89150, V8 3384988 và nhánh tối ưu 79ee0c9 chỉ dùng để đọc lịch sử. Không áp dụng QA cũ và không render lại R01. Xem giới hạn riêng trong TECHNIQUE_REGISTRY.json.
