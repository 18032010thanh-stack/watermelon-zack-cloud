# SHREDDER — Đặc tả triển khai và kế hoạch kiểm chứng

## Mục tiêu và phạm vi

Xuất video hoàn chỉnh1080×1920,60fps,2.508 khung,41,8giây hình; giữ toàn bộ diễn biến bốn làn, chữ, logo nguồn và âm thanh tham chiếu. Dựng và render hình học thực trong Blender; GitHub chạy Blender5.0.1 theo gói Render Control V10. Không thay thế bằng hình ảnh AI. Tài liệu phân tích cảnh chi tiết đi kèm ở `DAC_TA_THAM_CHIEU.md` là danh sách đối chiếu hình ảnh.

## Phương pháp được chọn và giới hạn

Tham chiếu là hoạt hình2D phẳng. Phương pháp là rotoscope thành mesh2.5D: giải mã đúng từng khung, đo vùng màu và cạnh, tạo các mặt hình học không chồng/lọt, rồi dựng lại mặt đó trong Blender. Khung hình cuối được tính bởi renderer Blender từ các mesh và màu đỉnh; renderer không nạp ảnh hoặc movie texture. Phương pháp này giữ các biến dạng rất nhỏ, hiệu ứng, chữ, pan/zoom độc lập và tương tác đạo cụ mà dựng một chu kỳ chạy chung dễ làm sai.

Các vùng chia thành năm collection: HEADER_VARKYN, MADNESS_INSANITY, OBSESSION, DISCIPLINE, MOTIVATION. Hình học từng khung là animation đã bake. Đây không phải bộ rig3D có thể tùy ý đổi góc camera hoặc tạo hành động mới. Những file lấy mẫu đầu vào, nếu cần vận chuyển, phải ghi rõ là dữ liệu dẫn xuất trực tiếp từ tham chiếu; không coi đó là asset tự sáng tác hay có giấy phép mới.

## Nhân vật, chuyển động và camera

- Màu và silhouette: đầu tròn, chi nét mảnh đầu bo, chi phía sau tối hơn. Giữ lime/magenta/blue/yellow và các pha viền đen ở Insanity/Obsession.
- Mỗi frame có pose độc lập ở đúng thời điểm n/60. Không nội suy30fps lên60fps; không dùng một vòng chạy lặp cho toàn phim.
- Các điểm tiếp xúc tay–cáp, tay–thanh thép, thanh–rotor, chân–sàn, tủ–chân, người–tường được giữ từ dữ liệu hình học thực của khung tương ứng.
- Camera render chung orthographic,1080×1920 đơn vị ảnh. Các pan/zoom trong bốn ô đã bake vào vị trí mặt của từng ô, vì vậy không có dịch chuyển nhầm cả canvas.
- Giữ ranh ô y≈244,665,1084,1500 và header. Những mặt cắt qua ranh semantic vẫn nằm đúng vị trí màn hình, không bị crop lại sai.

## Asset, vật liệu, ánh sáng và hiệu ứng

Máy nghiền được tái hiện đầy đủ vùng màu/đường viền của hai rotor, răng cong, hub, bearing, tay đỡ, vít, khung chữX, đèn cam, quầng đỏ và vạch nguy hiểm. Khi bị phá, các mảnh và phần rotor rời dùng hình học ở từng frame; không thay bằng hiệu ứng nổ chung. Các tấm trần, pallet, dây cam, hộp điện, ray thép, locker hai cửa, khối xám, thùng xanh, tường nứt và cửa thoát đều có mặt hình học tương ứng.

Màu mặt dùng FLOAT_COLOR, được nội suy/giữ trong miềnRGB hiển thị qua Raw để tránh sai gamma. Workbench Flat không thêm bóng/lóa PBR vào nguồn2D. Ánh đỏ máy, gradient nền tối, vệt sáng cửa, tia lửa, bụi và debris cũng được bake thành các vùng màu, không bỏ qua. Không có world/image texture. Không bật motion blur hay TAA vì nguồn đã có nét động ở đúng thời điểm và việc chồng mẫu có thể làm mờ nét mảnh.

## Bộ bake

QMS2 gom các pixel cùng khoảng màu thành mặt chữ nhật, gộp dọc khi vẫn giữ được bound. Mỗi vùng có biên từng kênh không quá2×tolerance; chọn màu trung tâm nguyên đảm bảo |RGB_nguồn−RGB_mặt|≤tolerance. Bản final dùng tolerance1/255. Tọa độ uint16, màu uint8, nén zlib. Bộ bake kiểm kích thước, phạm viframe và byte đầu vào; canvas phải được phủ đúng một lần.

Blender dùng hai tam giác cho mỗi mặt và màu đỉnh giống nhau trên mặt đó. Mọi mặt nằm trên mặt phẳngxy; camera nhìn theo−z. Pixel biên đặt đúng lướiảnh. Không dùng ảnh minh họa thay cho render.

## Âm thanh

Âm thanh gốc có stereo AAC44,1kHz, khoảng128kbps; nguồn container dài hơn phần hình khoảng0,066giây. Dùng track người dùng cung cấp và giữ cùng mốc0; không bịa lời thoại từ chữ trên hình. Khi mux, ưu tiên giữ packet audio gốc để tránh thay đổi chất tiếng; container có thể giữ phần đuôi ngắn của packetAAC, cần báo thời lượng hình và âm riêng. Kiểm số lượng packet/dấu thời gian, giải mã và so PCM; nếu cắt thì công bố điểm cắt, không âm thầm đổi nhịp.

## Kế hoạch thực hiện

1. Phân tích84mốc đúng0,5giây; ghi các hành động phải có và sai lệch dễ xảy ra. Đọc và xác minh Render ControlV10.
2. Viết bộ bake và renderer; tạo ba frame rủi ro4s/25s/30s. Đối chiếu native1080p để chọn tolerance và color management.
3. Vòng1: phát hiện terracing ở tolerance4 và từ chối bản này.
4. Vòng2: sửa tolerance1, render lại ba frame; so từng pixel, chi tiết máy, người, glow, chữ và border.
5. GitHub small gate: dùng Blender5.0.1 đã kiểm checksum render mẫu thực; chỉ cho phép fullbatch sau khi tải artifact và so trực tiếp.
6. Fullbatch: bốn shard liên tục0–627,628–1255,1256–1883,1884–2507;fail-fastfalse,maxparallel4. Mỗi shard lưu receipt,hìnhQA và video trung gian lossless. Không chạy lại shard thành công nếu shard khác lỗi.
7. Vòng3 final: ghép theo đúng thứ tự, kiểm framecoverage, decode hết, đối chiếu chuyển động đoạn có rủi ro, soảnh và đồng bộ tiếng. Nếu có lỗi, sửa đúng phạmvi rồi render lại phần đó.
8. Bàn giao video final và bằng chứng so sánh; không dùng trạng thái job thànhcông làm đánh giá chấtlượng.

## Tiêu chí chấp nhận

- Toàn bộ câu chuyện trong bốn ô đúng và đồng thời; đủ pha bị thương/bò, phá tường, từ chối cửa và Insanity phá máy.
- Đúng2508khung,60fps,1080×1920; không thiếu/trùng/đảo frame; không đổi tốcđộ.
- Không hở mesh, răngcưa mới, đổi gamma, banding thô hoặc chữ/viền mất.
- Render nguồn bằng Blender được xác minh qua log và receipt; video cuối decode thànhcông.
- Các sốđo của mesh, renderPNG và MP4 sauencode phải ghi riêng; không gọi sai sốmesh1/255 là bound cho MP4 nén.
- Giữ attribution VARKYN; không tuyên bố đây là thiết kế mới hoặc model3D đầyđủ.


## Quyết định bảo toàn màu ở bước xuất

Thử mã hóa H.264 4:2:0 CRF10 trên ba frame cho PSNR RGB khoảng41,7–42,6dB, trong khi ảnh mesh/render khoảng50,9–51,0dB. Phần sai số lớn tập trung ở các nét màu mảnh do bước lấy mẫu màu. Bản master sẽ giữ nguyên video trung gian libx264rgb CRF0 để không thêm mất mát vào màu render. Bản MP4 4:2:0 được xuất kèm để thuận tiện xem trên thiết bị phổ biến. Chỉ số của hai bản phải báo riêng.

Dữ liệu đầu vào được chuyển bằng AES256-GCM; khóa giải mã chỉ được bọc cho public key dùng một lần của bốn job đang chạy. Repository chỉ nhận ciphertext. Không đưa bản gốc hoặc audio dạng đọc được lên repository. Các khóa riêng không được đưa vào artifact hoặc log.
