"""Check an extracted Actions artifact and summarize its decoded motion in one sheet."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v5_layout import BACKGROUND, COLORS, HEADER, HEADER_SHA, HEIGHTS, WIDTHS


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_files(root, manifest):
    require(manifest["header_sha256"] == HEADER_SHA, "Unapproved header hash")
    header = Image.open(HEADER).convert("RGB")
    count = 0
    for name, entry in manifest["files"].items():
        path = root / name
        with path.open("rb") as stream:
            require(hashlib.file_digest(stream, "sha256").hexdigest() == entry["sha256"], name)
        if path.suffix != ".png":
            continue
        count += 1
        image = Image.open(path).convert("RGB")
        require(image.size == (1080, 1920), name)
        require(image.crop((0, 0, 1080, 205)).tobytes() == header.tobytes(), name)
        y = 205
        for h, w, color in zip(HEIGHTS, WIDTHS, COLORS):
            x = (1080-w)//2
            require(image.getpixel((x+26, y+25)) == bytes_to_rgb(color), name)
            for box in ((0, y, x, y+h), (x+w, y, 1080, y+h), (0, y+h, 1080, y+h+2)):
                require(image.crop(box).getcolors(1) == [(box_area(box), BACKGROUND)], name)
            y += h+2
        require(image.crop((0, 1720, 1080, 1920)).getcolors(1) == [(216000, BACKGROUND)], name)
    return count


def bytes_to_rgb(color):
    return tuple(bytes.fromhex(color[1:]))


def box_area(box):
    return (box[2]-box[0])*(box[3]-box[1])


def contact_sheet(root, qa, total):
    moments = []
    for stats in qa["characters"].values():
        start = stats["first_airborne_frame"]
        end = stats["ground_contact_frame"]
        moments.append([start//2, start-7, start+1, (start+end)//2, end, end+9, (end+total)//2])
    frames = sorted({f for row in moments for f in row})
    select = "+".join(f"eq(n\\,{f-1})" for f in frames)
    clip = root / f"Kay_V5_{qa['performance']}.mp4"
    command = ["ffmpeg", "-v", "error", "-threads", "2", "-i", str(clip),
               "-vf", "select="+select, "-fps_mode", "vfr", "-threads", "1",
               "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    sheet = Image.new("RGB", (7*144, 4*194), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    with subprocess.Popen(command, stdout=subprocess.PIPE) as decoder:
        for f in frames:
            data = decoder.stdout.read(1080*1920*3)
            image = Image.frombytes("RGB", (1080, 1920), data)
            y = 205
            for i, row in enumerate(moments):
                if f in row:
                    lane = image.crop((245, y+48, 1026, y+HEIGHTS[i]))
                    target = Image.new("RGB", lane.size, COLORS[i])
                    r, g, b = ImageChops.difference(lane, target).split()
                    delta = ImageChops.lighter(ImageChops.lighter(r, g), b)
                    box = delta.point(lambda v: 255 if v < 32 else 0).getbbox()
                    require(box, f"No visible character in lane {i} at {f}")
                    x = (box[0]+box[2])//2
                    tile = lane.crop((x-128, 0, x+128, 330))
                    tile.thumbnail((142, 180), Image.Resampling.LANCZOS)
                    pos = (row.index(f)*144, i*194)
                    draw.text(pos, str(f), fill=COLORS[i])
                    sheet.paste(tile, (pos[0], pos[1]+14))
                y += HEIGHTS[i]+2
        require(decoder.wait() == 0, "Decode failed")
    sheet.save(root / "motion-review.jpg", quality=94)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    manifest = json.loads((root/"manifest.json").read_text())
    count = verify_files(root, manifest)
    qa = json.loads((root/"rig-qa.json").read_text())
    frames = manifest["video"]["verified_frames"]
    require(count == len(qa["stills"]) and set(qa["frames"].values()) == {frames}, "Missing frames")
    if qa["performance"] in ("jump", "run_jump"):
        contact_sheet(root, qa, frames)
    print(f"Run {manifest['run']} | hashes OK | {count} PNGs match V5 layout | {frames} frames")


if __name__ == "__main__":
    main()
