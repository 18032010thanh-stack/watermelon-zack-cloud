"""Fan out contiguous frame ranges and verify the final GitHub Actions join."""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
RESOLUTION = "1080x1920"


def run(*command):
    subprocess.run([str(x) for x in command], check=True)


def json_from(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def info(path):
    probe = subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames",
                                    "-show_entries","stream=width,height,nb_read_frames,r_frame_rate",
                                    "-of","json",str(path)],text=True)
    return json.loads(probe)["streams"][0]


def plan(bakes):
    manifest = json_from(bakes / "manifest.json")
    jobs = []
    for shot in manifest["shots"]:
        n = shot["frames"]
        groups = math.ceil(n / 75)
        for index in range(groups):
            a = index * n // groups
            b = (index+1) * n // groups
            jobs.append(dict(shot=shot["name"], start=a+1, end=b, index=len(jobs)))
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write("matrix="+json.dumps(dict(include=jobs),separators=(",",":"))+"\n")
        out.write("episode="+manifest["episode"]+"\n")
    print(json.dumps(dict(frames=manifest["frames"], shards=len(jobs), size=RESOLUTION)))


def render(bakes, shot, start, end, index, output):
    output.mkdir(parents=True, exist_ok=True)
    intermediate = Path(os.environ.get("RUNNER_TEMP", str(output))) / f"frames-{index}"
    intermediate.mkdir(parents=True, exist_ok=True)
    begin = time.monotonic()
    run("xvfb-run","-a","blender","-b","-t","4","--python-exit-code","1",
        "-P",HERE / "render_scene.py","--",bakes / (shot+".json"),intermediate,
        "--res",RESOLUTION,"--samples","8","--quality","preview","--blur","0","--dof","-1",
        "--frames",f"{start}-{end}")
    elapsed = time.monotonic()-begin
    count = end-start+1
    frames = sorted(intermediate.glob("*.png"))
    if len(frames) != count:
        raise RuntimeError(f"{shot}: expected {count} PNGs, got {len(frames)}")
    first = frames[0]
    if not first.stem.isdigit() or [int(p.stem) for p in frames] != list(range(start,end+1)):
        raise RuntimeError(f"Unexpected coverage for {shot}: {first}")
    clip = output / f"{index:03d}.mp4"
    run("ffmpeg","-nostdin","-v","error","-y","-framerate","30","-start_number",start,
        "-i",intermediate / ("%0"+str(len(first.stem))+"d.png"),"-frames:v",count,
        "-c:v","libx264","-preset","fast","-crf","19","-pix_fmt","yuv420p",clip)
    probe = info(clip)
    if int(probe["nb_read_frames"]) != count:
        raise RuntimeError(f"Wrong frame count after encode for {shot}")
    shutil.copyfile(frames[len(frames)//2], output / f"{index:03d}-proof.png")
    (output / f"{index:03d}.json").write_text(json.dumps(dict(index=index, shot=shot,
        start=start,end=end,frames=count,render_seconds=round(elapsed,2),video=probe),indent=2)+"\n")


def add_audio(video, manifest, output, music=None, supplemental=None):
    """Mix supplied recordings at the authored cue times; never synthesize sound effects."""
    stage = Path(os.environ["SHORTS_AUTHOR"]) / "assets" / "sfx"
    duration = manifest["frames"] / manifest["fps"]
    cmd = ["ffmpeg","-nostdin","-v","error","-y","-i",str(video)]
    tracks = []
    filters = []
    if music:
        metadata = manifest["music"]
        start = metadata["source_drop"]-metadata["video_drop"]
        cmd += ["-ss",str(start),"-i",str(music)]
        level = "0.38"
        for a,b in metadata.get("quiet",[]):
            level = f"if(between(t,{a},{b}),0.18,{level})"
        filters.append(f"[1:a]aresample=48000,volume='{level}':eval=frame,afade=t=out:st={duration-.35}:d=.35[music]")
        tracks.append("[music]")
    base = 2 if music else 1
    sounds = manifest["cues"] + (supplemental or [])
    for index,sound in enumerate(sounds):
        sample = Path(sound["path"]) if "path" in sound else stage / (sound["sample"]+".wav")
        if not sample.is_file():
            raise FileNotFoundError(sample)
        if sound.get("source_in"):
            cmd += ["-ss",str(sound["source_in"])]
        if sound.get("length"):
            cmd += ["-t",str(sound["length"])]
        cmd += ["-i",str(sample)]
        label = f"s{index}"
        delay = round(sound["t"]*1000)
        filters.append(f"[{base+index}:a]aresample=48000,aformat=channel_layouts=stereo,"
                       f"volume={sound['gain']},adelay={delay}:all=1[{label}]")
        tracks.append(f"[{label}]")
    if not tracks:
        raise RuntimeError("An episode needs actual sound cues")
    filters.append("".join(tracks)+f"amix=inputs={len(tracks)}:normalize=0,"
                   f"apad=whole_dur={duration},atrim=duration={duration},alimiter=limit=0.94:level=0[a]")
    cmd += ["-filter_complex",";".join(filters),"-map","0:v:0","-map","[a]","-c:v","copy",
            "-c:a","aac","-b:a","160k","-movflags","+faststart",str(output)]
    run(*cmd)


def assemble(parts, bakes, output):
    output.mkdir(parents=True,exist_ok=True)
    manifest = json_from(bakes/"manifest.json")
    receipts = sorted(parts.glob("**/[0-9][0-9][0-9].json"))
    ordered = [json_from(p) for p in receipts]
    if [r["index"] for r in ordered] != list(range(len(ordered))):
        raise RuntimeError("Shards out of order")
    seen = {(r["shot"],i) for r in ordered for i in range(r["start"],r["end"]+1)}
    expected = [(s["name"],i) for s in manifest["shots"] for i in range(1,s["frames"]+1)]
    actual = [(r["shot"],i) for r in ordered for i in range(r["start"],r["end"]+1)]
    if actual != expected or len(seen) != manifest["frames"]:
        raise RuntimeError("Non-contiguous source ranges")
    concat = output/"concat.txt"
    concat.write_text("".join(f"file '{p.with_suffix('.mp4').resolve()}'\n" for p in receipts))
    visual = output / (manifest["episode"]+"-visual.mp4")
    run("ffmpeg","-nostdin","-v","error","-y","-f","concat","-safe","0","-i",concat,
        "-c","copy","-movflags","+faststart",visual)
    probe = info(visual)
    if (probe["width"],probe["height"],probe["r_frame_rate"],int(probe["nb_read_frames"])) != (
        1080,1920,"30/1",manifest["frames"]
    ):
        raise RuntimeError(f"Unexpected final stream: {probe}")
    add_audio(visual,manifest,output/(manifest["episode"]+"-foley.mp4"))
    visual.unlink()
    concat.unlink()
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    (output/"render-receipts.json").write_text(json.dumps(ordered,indent=2)+"\n")
    proofs = output/"proofs"
    proofs.mkdir(exist_ok=True)
    for proof in parts.glob("**/*-proof.png"):
        shutil.copyfile(proof,proofs/proof.name)
    print(json.dumps(dict(status="TECHNICAL_RENDER_COMPLETE_VISUAL_QA_PENDING",video=probe,
                          runner_render_seconds=round(sum(r["render_seconds"] for r in ordered),2))))


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    modes=parser.add_subparsers(dest="mode",required=True)
    p=modes.add_parser("plan")
    p.add_argument("bakes",type=Path)
    p=modes.add_parser("render")
    p.add_argument("bakes",type=Path)
    p.add_argument("shot")
    p.add_argument("start",type=int)
    p.add_argument("end",type=int)
    p.add_argument("index",type=int)
    p.add_argument("output",type=Path)
    p=modes.add_parser("assemble")
    p.add_argument("parts",type=Path)
    p.add_argument("bakes",type=Path)
    p.add_argument("output",type=Path)
    p=modes.add_parser("mix")
    p.add_argument("video",type=Path)
    p.add_argument("manifest",type=Path)
    p.add_argument("music",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--supplemental",type=Path)
    opts=vars(parser.parse_args())
    mode=opts.pop("mode")
    if mode=="mix":
        opts["manifest"]=json_from(opts["manifest"])
        if opts["supplemental"]:
            opts["supplemental"]=json_from(opts["supplemental"])
        add_audio(**opts)
    else:
        {"plan":plan,"render":render,"assemble":assemble}[mode](**opts)
