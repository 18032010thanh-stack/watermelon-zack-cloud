#!/usr/bin/env python3
"""Export four explicitly nonfinal motion diagnostics from the strict current no-FX collection."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import wave
import zipfile

import numpy as np
from PIL import Image

import verify_r07_mp4s as V

COLLECTION_SHA = "9d0e401f5a70027d4e897e6b759c0a5746937b667c794b10090794f98be29705"
CLIPS = [("TROPHY", 90, 155), ("PROJECTILES", 263, 360)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frames", type=Path, required=True)
    ap.add_argument("--output-dir", type=Path, required=True)
    ap.add_argument("--zip", type=Path, required=True)
    args = ap.parse_args()
    V.require(not args.output_dir.exists() and not args.zip.exists(), "Diagnostic outputs already exist")
    source, output = args.frames.resolve(), args.output_dir.resolve()
    tracked, commands = {}, []
    record = V.load(source / "merged_receipt.json", tracked, COLLECTION_SHA)
    freeze = V.load(V.ROOT / "qa/R07_SOURCE_FREEZE.json", tracked, V.FREEZE_SHA)
    V.require(record.get("schema") == "ep01.verified-frame-collection.v1" and record.get("mode") == "no_fx" and
              record.get("status") == "TECHNICAL_PASS" and record.get("media_decode") == "PASS" and
              record.get("visual_profile") == {**V.PROFILE, "no_fx": True} and
              record.get("render_dependencies") == freeze["render_dependencies"] and
              record.get("expected_frames") == list(range(64, 163)) + list(range(251, 360)) and
              all(record.get(key) == [] for key in ["missing_frames", "duplicate_frames", "unexpected_frames"]),
              "Not the accepted complete current r07 no-FX collection")
    for name, value in freeze["render_dependencies"].items():
        path = V.ROOT.parent / "ep01_frozen_r07" / name
        V.require(V.sha(path) == value, "Frozen r07 source differs")
        tracked[path] = value
    rows = {row["frame"]: row for row in record["frames"]}
    selected = [f for _, a, b in CLIPS for f in range(a, b)]
    for f in selected:
        row, path = rows[f], source / f"frame_{f:06d}.png"
        V.require(row["source_mode"] == "paired_no_fx" and row["head_sha"] == V.PATCH_HEAD and
                  row["run_id"] == V.PATCH_RUN and row["request_id"] == "g3-r07-contact-repairs" and
                  row["v10_remote_digest_verified"] is True and row["v10_zip_crc"] == "PASS" and
                  not path.is_symlink() and path.stat().st_size == row["bytes"] and V.sha(path) == row["sha256"],
                  "Selected no-FX PNG source differs")
        with Image.open(path) as im:
            V.require(im.format == "PNG" and im.size == (540, 960), "No-FX PNG dimensions/format differ")
            im.convert("RGB").load()
        tracked[path] = row["sha256"]
    wav = V.ROOT / "audio/SFX_ONLY.wav"
    V.require(V.sha(wav) == V.WAVS["sfx"][1], "SFX-only source differs")
    tracked[wav] = V.WAVS["sfx"][1]
    with wave.open(str(wav), "rb") as audio:
        V.require((audio.getframerate(), audio.getnchannels(), audio.getsampwidth()) == (48000, 2, 2), "SFX WAV format differs")
        pcm = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2").reshape(-1, 2).astype(np.float64) / 32768
    output.mkdir(parents=True)
    exports = []
    for name, start, end in CLIPS:
        for repeats in [1, 2]:
            audio_on = repeats == 1
            speed = "1x_SFX" if audio_on else "0p5x_SILENT_MOTION_DIAGNOSTIC"
            stem = f"EP01_R07_{name}_NO_FX_{speed}"
            mp4, count = output / (stem + ".mp4"), (end - start) * repeats
            with tempfile.TemporaryDirectory(prefix=".ep01-nofx-clip-", dir=output.parent) as temp:
                sequence = Path(temp)
                mapping = [f for f in range(start, end) for _ in range(repeats)]
                for index, f in enumerate(mapping):
                    os.link(source / f"frame_{f:06d}.png", sequence / f"frame_{index:06d}.png")
                command = ["ffmpeg", "-hide_banner", "-v", "error", "-n", "-framerate", "30", "-start_number", "0",
                           "-i", str(sequence / "frame_%06d.png")]
                if audio_on:
                    command += ["-i", str(wav), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k",
                                "-ac", "2", "-ar", "48000", "-af",
                                f"atrim=start_sample={start * 1600}:end_sample={end * 1600},asetpts=PTS-STARTPTS"]
                else:
                    command += ["-map", "0:v:0", "-an"]
                command += ["-frames:v", str(count), "-t", f"{count / 30:.9f}", "-vf",
                            "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p",
                            "-c:v", "libx264", "-threads", "1", "-crf", "18", "-preset", "fast", "-r", "30",
                            "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-movflags", "+faststart+write_colr", "-metadata", "title=" + stem,
                            "-metadata", "comment=NO_FX_REVIEW_NOT_APPROVED_FINAL_" + speed, str(mp4)]
                V.run(command, commands)
            V.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(mp4), "-f", "null", "-"], commands)
            probe = json.loads(V.run(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(mp4)], commands))
            video = next(s for s in probe["streams"] if s["codec_type"] == "video")
            audios = [s for s in probe["streams"] if s["codec_type"] == "audio"]
            V.require(int(video["nb_read_frames"]) == count and video["r_frame_rate"] == video["avg_frame_rate"] == "30/1" and
                      (video["width"], video["height"]) == (540, 960) and abs(float(video["duration"]) - count / 30) < .001 and
                      len(audios) == int(audio_on), "Diagnostic stream count/timing differs")
            audio_check = {"status": "SILENT_NO_AUDIO_STREAM"}
            if audio_on:
                a = audios[0]
                V.require(a["codec_name"] == "aac" and a["channels"] == 2 and int(a["sample_rate"]) == 48000 and
                          abs(float(a["duration"]) - count / 30) < .001, "Diagnostic audio format/duration differs")
                raw = V.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-map", "0:a:0", "-f", "f32le", "-"], commands)
                decoded = np.frombuffer(raw, dtype="<f4").reshape(-1, 2).astype(np.float64)
                expected = pcm[start * 1600:end * 1600]
                V.require(len(expected) <= len(decoded) < len(expected) + 1024, "Diagnostic decoded PCM length differs")
                x, y = expected - expected.mean(axis=0), decoded[:len(expected)] - decoded[:len(expected)].mean(axis=0)
                corr = float(np.sum(x * y) / np.sqrt(np.sum(x * x) * np.sum(y * y)))
                V.require(corr >= .98, "Diagnostic SFX does not correspond to the exact source crop")
                audio_check = {"status": "NUMERICAL_CROP_CORRESPONDENCE_PASS", "source_sha256": tracked[wav],
                               "source_start_sample": start * 1600, "source_end_sample_exclusive": end * 1600,
                               "normalized_correlation": corr, "listening": "NOT_TESTED"}
            receipt = {"file": mp4.name, "sha256": V.sha(mp4), "bytes": mp4.stat().st_size,
                       "source_collection_receipt_sha256": COLLECTION_SHA, "source_head": V.PATCH_HEAD, "source_run": V.PATCH_RUN,
                       "source_frames_end_exclusive": [start, end], "source_frame_count": end - start,
                       "output_frame_count": count, "fps": 30, "duration_seconds": count / 30,
                       "speed": 1 / repeats, "source_frame_repeats": repeats, "interpolation": False,
                       "source_frame_sha256": {str(f): rows[f]["sha256"] for f in range(start, end)},
                       "full_decode": "PASS", "audio": audio_check, "probe": probe,
                       "actual_playback_review": "NOT_TESTED", "quality_approval": "NOT_ASSERTED"}
            mp4.with_suffix(".verification.json").write_text(json.dumps(receipt, indent=2) + "\n")
            exports.append(receipt)
            print(mp4.name + " technical export complete.", flush=True)
    V.require(all(V.sha(path) == value for path, value in tracked.items()), "Diagnostic input changed during export")
    readme = """# EP01 r07 — No-FX motion review / Chưa phê duyệt cuối

Bốn clip ngắn để kiểm chuyển động từ các frame no-FX r07 đã xác minh. Đây là media phục vụ xem lại; việc tạo file không xác nhận đã nghe hoặc xem liên tục ở tốc độ1×/0.5×.

| Đoạn | Frame nguồn (đầu gồm, cuối loại) |1× có SFX |0.5× im lặng |
|---|---|---:|---:|
| Trophy |[90,155) —65 frame |2.166667 giây |4.333333 giây |
| Projectiles |[263,360) —97 frame |3.233333 giây |6.466667 giây |

Tên file và metadata ghi rõ tốc độ, NO_FX và SFX/SILENT. Bản0.5× giữ mỗi frame nguồn hai lần ở30fps, không nội suy, không có track âm thanh. Bản1× dùng đúng đoạn SFX_ONLY từ sample144000 (trophy) hoặc420800 (projectiles) của WAV48kHz. Không có nhạc tham chiếu riêng tư trong gói này.

## Các điểm cần đánh giá khi xem thực tế

- Kiểm trophy: động tác vươn/chạm, thời điểm pop và phục hồi tư thế.
- Kiểm projectile: cú gạt gỗ, né đá, đá kim loại; đọc đường bay và việc vật thể ra khỏi khung.
- Hai lần nhãn nhấc lên tại F350 và F355 đã được ghi nhận là MINOR trong review từng frame. Chữ vẫn rõ và không đè lên đầu/đạo cụ; cảm giác chuyển động ở1× còn cần đánh giá. Cả hai frame đều nằm trong clip projectile này.
- F264–268: nguồn xuất hiện của gỗ gần giày NPC phía trên là điểm đọc nguồn phát đã được ghi nhận MINOR cho preview; không coi đây là thao tác nhả vật từ tay đã xác minh.

Kiểm hash, giải mã, số frame, thời lượng và crop SFX đã chạy. Nghe thực tế, xem liên tục1×/0.5× và phê duyệt chất lượng vẫn NOT_TESTED/NOT_ASSERTED. Các clip chỉ bao phủ hai đoạn trên; không thay thế review toàn bộ phim36.9 giây. Xem verification JSON để biết nguồn, frame mapping và kết quả kỹ thuật.

Ảnh STORY_OVERVIEW_12_FRAMES.jpg bổ sung12 frame beauty thực tế của preview r07 để đọc ngữ cảnh câu chuyện. Đây là ảnh tổng quan tĩnh, không phải bằng chứng đã xem video liên tục.
"""
    (output / "README.md").write_text(readme, encoding="utf-8")
    overview_source = V.ROOT / "qa/G3_R07_STORY_OVERVIEW.jpg"
    V.require(overview_source.is_file(), "Actual12-frame story overview is missing")
    overview = output / "STORY_OVERVIEW_12_FRAMES.jpg"
    shutil.copyfile(overview_source, overview)
    V.require(V.sha(overview) == V.sha(overview_source), "Story overview copy differs")
    manifest = {"schema": "ep01.nofx-diagnostic-export.v1", "revision": "r07", "status": "TECHNICAL_EXPORT_COMPLETE_NOT_PLAYBACK_APPROVAL",
                "source_collection": str(source), "source_collection_receipt_sha256": COLLECTION_SHA,
                "source_profile": record["visual_profile"], "render_dependencies": freeze["render_dependencies"],
                "script_sha256": V.sha(Path(__file__)), "commands": commands, "clips": exports,
                "context_overview": {"file": overview.name, "sha256": V.sha(overview), "mode": "beauty",
                                     "selected_frame_count": 12, "basis": "Actual r07 story overview supplied and directly viewed by root; static context only.",
                                     "playback_evidence": False},
                "actual_listening": "NOT_TESTED", "continuous_1x_or_half_speed_review": "NOT_TESTED",
                "created_at_utc": dt.datetime.now(dt.timezone.utc).isoformat()}
    (output / "DIAGNOSTIC_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    args.zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.zip, "x", compression=zipfile.ZIP_STORED) as archive:
        for path in sorted(output.iterdir()):
            archive.write(path, arcname=path.name)
    with zipfile.ZipFile(args.zip) as archive:
        V.require(archive.testzip() is None, "Diagnostic ZIP CRC failed")
        V.require(all(V.sha(output / name) == hashlib.sha256(archive.read(name)).hexdigest() for name in archive.namelist()),
                  "ZIP bytes differ from actual diagnostic outputs")
    result = {"status": manifest["status"], "zip": str(args.zip.resolve()), "bytes": args.zip.stat().st_size,
              "sha256": V.sha(args.zip), "clip_count": 4, "manifest": str(output / "DIAGNOSTIC_MANIFEST.json")}
    (V.ROOT / "qa/R07_NO_FX_DIAGNOSTICS.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
