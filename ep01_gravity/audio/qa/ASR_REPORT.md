# EP01 — kiểm tra nội dung lời kể bằng ASR cục bộ

## Kết quả

Một lượt nhận dạng trên track lời kể 95 giây đã hoàn tất. Đối chiếu văn bản nhận dạng với `script_vi.txt` và 14 phần trong `voice_segments.json` cho thấy **cả 14 phần kể đều xuất hiện; không phát hiện câu hoặc đoạn bị bỏ hoàn toàn**. Kết quả này hỗ trợ kiểm tra nội dung, không chứng minh mọi âm được phát âm chính xác.

Chưa xác nhận lỗi giọng đọc nào. Có một cụm ASR không khớp có thể ảnh hưởng cách hiểu, cần giữ trạng thái **chưa xác nhận**:

| Phần | Vị trí ASR ước lượng | Kịch bản | ASR nhận dạng | Đánh giá |
|---|---|---|---|---|
| S10 | 68.66–69.28 giây | “ghế đã nghiêng” | “ghế đẳng yên” | Có thể là nhầm âm của model nhỏ. Không đủ bằng chứng kết luận TTS đã đọc sai. Không tự sửa audio hoặc chặn video. |

Các khác biệt thuần chính tả, dấu, viết hoa, tên và những cách ghi âm gần nhau không được lập thành lỗi nội dung. Bản transcript nguyên trạng được giữ riêng để có thể xem lại.

## Phạm vi đối chiếu

| Phần | Nội dung được nhận dạng |
|---|---|
| S01 | Quy luật chuông, đồ không neo/giữ từ mặt đất bay lên; một phút sau rơi xuống. |
| S02 | Buộc đồ đạc trong làng; trẻ giữ dây để diều bay. |
| S03 | Bác hàng xóm tin cân nặng sẽ giữ chiếc ghế. |
| S04 | Bo cùng bố đi ngang; chuông vang; cốc trà và mũ bay. |
| S05 | Bốn chân ghế nhấc khỏi đất; bác bám tay vịn và kêu cứu. |
| S06 | Dây đã buộc ghế, đầu kia còn trên cỏ cạnh cọc. |
| S07 | Bo chạy tới chộp đầu dây. |
| S08 | Ghế giật, Bo ghì chân và giữ được nhưng chưa kéo xuống. |
| S09 | Bố nắm dây phía sau; hai người đứng vững và cùng kéo. |
| S10 | Bác thò chân rồi ngồi yên, bám tay vịn; riêng cụm ghế nghiêng có bất đồng nêu trên. |
| S11 | Sắp hết một phút; kéo thêm, ghế chạm đất, bố giữ dây chờ chuông. |
| S12 | Chuông vang, dây chùng, mũ rơi đúng đầu bác. |
| S13 | Hôm sau bác buộc bàn, ghế và mũ. |
| S14 | Cốc lại bay; bác vẫn quên một thứ. |

## Phương pháp và giới hạn

- Audio kiểm tra: `EP01_narration_vi_95s.wav`, 95.000 giây. SHA256: `2b7807bea297ff172d36f1ea8aa5344c176fdc2dd27cf9864a5bfdf95c899c03`.
- Model: `Systran/faster-whisper-small`, revision `536b0662742c02347bc0e980a01041f333bce120`; bản chuyển đổi từ OpenAI Whisper small do SYSTRAN cung cấp.
- Runtime: `faster-whisper==1.2.1`, `av==16.0.1`, CPU int8, 4 luồng, tiếng Việt, beam 5, temperature 0.
- Không đưa kịch bản hoặc đáp án mong đợi vào prompt. Không dùng model thứ hai hoặc lặp dò kết quả.
- Chỉ tải các tệp model công khai. Sau khi tải, model chạy từ đường dẫn cục bộ với chế độ offline; không gửi audio tới dịch vụ ngoài.
- Timestamps và xác suất từ là ước lượng của ASR. Chúng không thay cho kiểm chứng bằng tai và không được dùng để viết lại phụ đề hiện có.
- **Chưa nghe duyệt.** Một model nhỏ có thể nhận dạng nhầm âm gần nhau; các mục nêu trên không phải lỗi TTS đã được xác nhận.
- Giữ nguyên narration, final mix, phụ đề và scene. Không mutation GitHub.

Tệp đi kèm: `asr_transcript.txt` để đọc; `asr_transcript.json` để kiểm tra tham số, package versions, checksum model và kết quả từng từ; `asr_findings.json` chứa kết luận có cấu trúc.

## Nguồn chính thức đã kiểm tra

- [SYSTRAN faster-whisper](https://github.com/SYSTRAN/faster-whisper) — cách chạy CPU int8 và transcribe cục bộ.
- [faster-whisper 1.2.1 trên PyPI](https://pypi.org/project/faster-whisper/1.2.1/) — release được pin.
- [Model card SYSTRAN faster-whisper-small](https://huggingface.co/Systran/faster-whisper-small) — nguồn chuyển đổi OpenAI Whisper small.
- [Upstream issue về PyAV 19](https://github.com/SYSTRAN/faster-whisper/issues/1492) — lý do dùng PyAV 16.0.1 đã pin thay vì lấy mặc định mới nhất.

