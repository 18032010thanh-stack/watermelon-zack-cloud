"""Assemble and verify the four sealed GitHub renders using the original AAC."""
import argparse
import base64
from fractions import Fraction
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from production import FPS, H, LOCAL_SHA, N, W, hashfile

SHARDS = ((0, 275), (276, 551), (552, 827), (828, 1103))


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", *map(str, args)], check=True)


def probe(file, *args):
    result = subprocess.check_output(
        ["ffprobe", "-v", "error", "-of", "json", *args, str(file)]
    )
    return json.loads(result)


def packet_hashes(file, stream):
    packets = probe(
        file, "-select_streams", stream, "-show_packets",
        "-show_entries", "packet=data_hash", "-show_data_hash", "sha256",
    )["packets"]
    return [packet["data_hash"] for packet in packets]


def read_shard(path, key, run_id, start, end, directory):
    with ZipFile(path) as outer:
        receipt = json.loads(outer.read("receipt.json"))
        ciphertext = outer.read("render.enc")
    expected_frames = list(range(start, end + 1))
    if (
        receipt["mode"] != "full" or receipt["frames"] != expected_frames
        or receipt["source"]["file_sha256"] != LOCAL_SHA
        or not receipt["source"]["exact_file_sha256_match"]
        or any(receipt[round_id] != "PASS" for round_id in ("qa1", "qa2", "qa3"))
    ):
        raise ValueError(f"Shard receipt failed source, coverage or QA checks for {start}–{end}")
    aad = f"KAY-DONE:{run_id}:{start}:{end}".encode()
    if receipt["aad"].encode() != aad or hashlib.sha256(ciphertext).hexdigest() != receipt["sealed_sha256"]:
        raise ValueError(f"Wrong workflow run or ciphertext for shard {start}–{end}")
    aes_key = key.decrypt(
        base64.b64decode(receipt["wrapped_key_b64"], validate=True),
        padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None),
    )
    plaintext = AESGCM(aes_key).decrypt(
        base64.b64decode(receipt["nonce_b64"], validate=True), ciphertext, aad
    )
    if hashlib.sha256(plaintext).hexdigest() != receipt["plaintext_zip_sha256"]:
        raise ValueError(f"Archive SHA-256 mismatch for render output {start}–{end}")
    part = directory / f"part-{start:04d}.mp4"
    with ZipFile(io.BytesIO(plaintext)) as inner:
        part.write_bytes(inner.read("part.mp4"))
        encoded_qa = json.loads(inner.read("encoding_qa.json"))
        render_qa = json.loads(inner.read("rgb_qa.json"))
        render = json.loads(inner.read("render_receipt.json"))
    if (
        hashfile(part) != receipt["encoded_sha256"]
        or encoded_qa["frame_ids"] != expected_frames
        or [f["frame"] for f in render_qa] != expected_frames
        or [f["frame"] for f in render["frames"]] != expected_frames
        or not render["blender"].startswith("5.0.1")
        or not render["no_image_textures"]
        or min(encoded_qa["psnr"]) < 36
        or sum(encoded_qa["psnr"]) / len(expected_frames) < 40
        or any(f["max_abs"] > 4 or f["mae"] > 1.5 for f in render_qa)
    ):
        raise ValueError(f"Rendered media or QA data invalid for {start}–{end}")
    return part, encoded_qa["psnr"]


def verify_final(final, source, expected_video_packets):
    tracks = probe(final, "-select_streams", "v:0", "-show_streams", "-show_frames")
    stream = tracks["streams"][0]
    frames = tracks["frames"]
    time_base = Fraction(stream["time_base"])
    if (
        (stream["width"], stream["height"], stream["avg_frame_rate"]) != (W, H, f"{FPS}/1")
        or len(frames) != N
        or any(int(f["best_effort_timestamp"]) * time_base != Fraction(i, FPS) for i, f in enumerate(frames))
    ):
        raise ValueError("Final video dimensions, cadence or frame coverage are invalid")
    if packet_hashes(final, "v:0") != expected_video_packets:
        raise ValueError("Final video packets differ from the four validated render shards")
    if packet_hashes(final, "a:0") != packet_hashes(source, "a:0"):
        raise ValueError("Final AAC packets differ from the source")
    audio = probe(final, "-select_streams", "a:0", "-show_streams")["streams"][0]
    original = probe(source, "-select_streams", "a:0", "-show_streams")["streams"][0]
    fields = ("codec_name", "sample_rate", "channels", "start_time", "duration")
    if any(audio[field] != original[field] for field in fields):
        raise ValueError("Final AAC format, timing or tail differs from the source")
    ffmpeg("-xerror", "-i", final, "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-")
    return {field: audio[field] for field in fields}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--private-key", type=Path, required=True)
    parser.add_argument("--run-id", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--shards", type=Path, nargs=len(SHARDS), required=True,
                        help="GitHub artifact ZIPs in start-frame order")
    args = parser.parse_args()
    if hashfile(args.source) != LOCAL_SHA:
        raise ValueError("The original uploaded reference is required for exact AAC and QA")
    if args.output.exists() or args.output.with_suffix(".qa.json").exists():
        raise FileExistsError("Choose a fresh output path")
    key = serialization.load_pem_private_key(args.private_key.read_bytes(), password=None)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as temp:
        directory = Path(temp)
        parts, psnr = [], []
        for path, (start, end) in zip(args.shards, SHARDS, strict=True):
            part, scores = read_shard(path, key, args.run_id, start, end, directory)
            parts.append(part)
            psnr.extend(scores)
        expected_video_packets = [digest for part in parts for digest in packet_hashes(part, "v:0")]
        concat = directory / "parts.ffconcat"
        concat.write_text("ffconcat version 1.0\n" + "".join(f"file {part.name}\n" for part in parts))
        final = directory / "assembled.mp4"
        ffmpeg("-f", "concat", "-safe", 1, "-auto_convert", 0, "-i", concat, "-i", args.source,
               "-map", "0:v:0", "-map", "1:a:0", "-c", "copy", "-movflags", "+faststart", final)
        audio = verify_final(final, args.source, expected_video_packets)
        report = {
            "github_run_id": args.run_id, "source_sha256": LOCAL_SHA,
            "video_sha256": hashfile(final), "frames": N, "fps": FPS,
            "size": [W, H], "duration_video": N / FPS, "source_audio": audio,
            "encoded_min_psnr": min(psnr), "encoded_mean_psnr": sum(psnr) / len(psnr),
            "video_packet_identity": "PASS", "audio_packet_identity": "PASS",
            "decode_and_timing": "PASS", "visual_review": "PENDING",
        }
        info = directory / "assembled.qa.json"
        info.write_text(json.dumps(report, indent=2) + "\n")
        final.replace(args.output)
        info.replace(args.output.with_suffix(".qa.json"))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
