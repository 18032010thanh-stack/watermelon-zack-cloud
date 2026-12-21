# Kay V5 · Checkpoint P1

GitHub Actions đã render microclip kỹ thuật 4,4 giây bằng Blender 4.0.2 Workbench trên một runner Ubuntu CPU chuẩn. Job mất 4 phút 10 giây. Dựng rig, kiểm xương và render mất 3 phút 24 giây. FFmpeg ghép và kiểm video mất 10 giây. [Run 50819620047](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/50819620047)

Bản render từ commit `1415b488d4851e6c965edd10412b068303b26109`. Artifact `17445178785`, SHA-256 ZIP `be921b87b791cad7d87c29a07bca58bcbe43b9722c1dae6c3f25de683373c314`. Đã tải ZIP và đối chiếu toàn bộ file theo SHA-256 trong manifest. Thư mục này giữ bản sao lâu dài của file Blender, MP4, sáu PNG, log, manifest và dữ liệu QA để tiếp quản sau khi Actions hết hạn. [Artifact 17445178785](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/50819620047/artifacts/17445178785)

## QA hình · một phần

Đối chiếu PNG V5 ở frame 60 với PNG P1 ở frame 87 và các mốc pose đã decode. So đầu tròn, đường nét, màu nhận diện, phân lớp chi gần/xa, nền và bố cục bốn làn. Sau lượt render đầu tiên, đã hạ tay và bớt gập gối lúc nghỉ, tăng độ nghiêng khi tiến, đổi vị trí máy quay và tăng cỡ chữ làn. Bối cảnh của P1 dùng phòng thử kỹ thuật. V5 có thêm độ sâu ánh sáng, chi tiết máy và dàn cảnh. Chất lượng hình ảnh ngang V5 vẫn cần một lần nghiệm thu riêng với cảnh hoàn chỉnh. [Bản tham chiếu Kay V5](https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48963333215/artifacts/16611834728)

## QA motion · đã kiểm P1

Đã mở lại file Blender từ artifact. Bốn armature có 20 xương mỗi rig, điều khiển IK/FK và bốn action asset cho mỗi nhân vật. Đã can thiệp IK và FK trên từng rig. Đã xem chuỗi pose giải mã từ MP4 theo hai pha và đọc xương đã evaluate qua 264 frame. Bước lùi giữ hướng nhìn +X, root dịch −X. Gait tiến và lùi có pose và lịch bước riêng. Tốc độ dưới 0,10 m/s quanh điểm dừng được loại khỏi khoảng tốc độ đang bước.

| Nhân vật | Tiến | Lùi | Tốc độ tiến đang bước | Tốc độ lùi đang bước |
| --- | ---: | ---: | ---: | ---: |
| Madness | 2,18 m | 1,17 m | 0,15–1,90 m/s | 0,12–1,26 m/s |
| Obsession | 2,35 m | 0,93 m | 0,14–1,86 m/s | 0,12–1,00 m/s |
| Discipline | 1,76 m | 0,99 m | 0,12–1,62 m/s | 0,15–1,08 m/s |
| Motivation | 1,98 m | 0,87 m | 0,14–1,67 m/s | 0,12–0,93 m/s |

Độ trôi chân trụ lớn nhất giữa hai frame liền kề dưới 0,001 mm trong mô hình. Sai số này đo xương trong mặt phẳng scene. Variant local Blender 4.3.2 xác minh `speed=1.25`, `stride=0.8`, `amplitude=0.7` với 211 frame và đúng 80% quãng tiến/lùi. Hai đầu phạm vi tham số đã kiểm thêm bằng dựng rig và đọc xương. Bản runner đã render ở hệ số mặc định. Sửa vị trí ray theo hệ số sải bước sau lượt render này chỉ ảnh hưởng variant có sải khác mặc định.

## QA tích hợp · đã kiểm P1

Bốn camera độc lập chiếu bốn scene. Sau khi ghép, MP4 có 264 frame có timestamp liền mạch, 1080 × 1920, 60 fps, H.264, silent. FFmpeg đã giải mã hết video. Discipline chạm mặt slider bằng tay gần trong 20 frame, sau đó slider trượt và giảm tốc trên ray. Khoảng cách tay–mặt đo trong mặt phẳng 2.5D dưới 0,001 mm ở điểm tiếp xúc đã định. Chất lượng trọng lượng và phản lực nâng cao còn cần dựng và xem thêm.

Hạng mục tiếp theo gồm chuyển trạng thái và xoay thân, nhảy, leo bậc, vật nặng và va chạm, bối cảnh/ánh sáng ở mức Kay V5 và phân tích Falling Bridge cùng Prison Escape khi được cấp video. Các nguồn V5 và ảnh so sánh chứa tham chiếu được giữ riêng trong Cloud workspace.
