# Bước 5 — Kế hoạch dọn dẹp độc lập với G2 nội thất
Trạng thái: PREPARED, không phải đã sửa Blender. Dùng dữ liệu B1 (run 47660689404), B2 (run 47661497216) và B3 (run 47662448150). Giữ master A đầy đủ vì crop C tiết kiệm warm frame ~14.2% nhưng mất hậu cảnh; crop B ~1.1% không đáng cắt mặc định. Không quy hoạch lại.
## Danh sách quyết định ban đầu
| Nhóm / nguồn nhận diện | Xử lý dự kiến | Điều kiện |
|---|---|---|
| Workspace/City_Template/CityTemplateBuildings | KEEP | Giữ nguyên 62 root/cụm kiến trúc, không nhập nhà ngoài. |
| Streets_Sidewalks/StreetMeshes | KEEP | Giữ 101 module và kết nối; J03/J05 chỉ ứng viên giảm theo shot, không cắt mặc định. |
| Park_Benches, Bus_Stop_01_A, StreetLamp_A/B, trashCan_a, dumpster, mailBox | KEEP_NATIVE | Kiểm công năng/điểm tiếp xúc và bóng; không thay bằng asset ngoài tương đương. |
| Giant Monster R6; Monster with jumpscare | RESERVE | Lưu nguyên hai root và toàn bộ con, không đưa vào cảnh render mặc định; không xóa. |
| Workspace/TempStorage/ | REVIEW_HELPER | Tên chưa chứng minh không ảnh hưởng render. Kiểm loại và con, collection, references, dependency; chỉ exclude nhóm xác minh an toàn. |
| HelperGUI; spawn decal; Part.023 | HOLD_REVIEW | Định danh root/mesh, vị trí, ảnh và chức năng trước khi loại. Không dùng wildcard Part/Decal để xóa. |
| Existing Interior / 26_bldg | KEEP | Có nội thất thật. Không xóa đồ chỉ vì nằm trong nhà, không trang trí lại hàng loạt. |
| Foliage | KEEP_FOR_B6_QA | Chỉ native Modern City; phân loại từng root, không dùng F10/F14. |
| Vehicle roots | KEEP_FOR_ROLE_QA | Không gộp hoặc xóa xe có thể cần tương tác. |
| Unmatched roots, terrain, camera/light/world | KEEP_REVIEW | Không xóa chỉ vì tên không hiểu. Kiểm đen bất thường J03/P02 trước. |
## Thực hiện độc lập
1. Lập bảng rule theo hierarchy, không dựa riêng tên leaf. Xuất danh sách chính xác object/root, số tam giác, world bounds, hidden/render flags, collection, parent và constraint/modifier references. 
2. Giữ riêng hai monster root; không sửa rig. Dự kiến tạo bản làm việc loại khỏi render bằng collection hoặc flags kiểm chứng; giữ toàn bộ bản gốc.
3. Chỉ đề xuất exclude helper đã xác minh, kèm trước/sau cùng camera J04/P01 và góc gặp vật thể đen. Không tự ý xóa mesh nguồn.
4. Rà soát dữ liệu mesh trùng có geometry/UV/normal/material đồng nhất; không gộp chỉ theo hash vị trí/index. Giữ transform/pivot, object animation/constraint và material slots. Chỉ thực hiện nếu có lợi ích đo được; nếu rủi ro thì skip.
5. Chuẩn bị B6 phân loại cây native theo nhóm gốc, tán, vị trí; không chờ sofa. Đánh giá trong cảnh, loại cây xấu/che camera, biến thể uniform scale/rotation.
6. B7 phân loại công trình: chỉ exterior, xuyên kính, interior hiện có, interior cần bổ sung. Chưa nhập sofa/giường chưa PASS.
## Gate
Không đóng G2 khi còn thiếu bằng chứng hoặc quyền. Các việc 1–5 độc lập với sofa có thể chuẩn bị/chạy thử trên bản sao; không đóng G3/G4/G5 hoặc khóa bản sản xuất khi chưa kiểm tra phụ thuộc. Ghi kết quả thực và ảnh A/B, giữ source hash. B5 chưa thực thi chỉnh Blender trong lượt lập kế hoạch.
