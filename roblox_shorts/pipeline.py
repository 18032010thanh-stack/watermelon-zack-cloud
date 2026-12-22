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


def ranges(manifest):
    jobs = []
    for shot in manifest["shots"]:
        n = shot["frames"]
        groups = math.ceil(n / 75)
        for index in range(groups):
            a = index * n // groups
            b = (index+1) * n // groups
            jobs.append(dict(shot=shot["name"], start=a+1, end=b, index=len(jobs)))
    return jobs


def identity(job):
    return job["shot"], job["start"], job["end"]


def plan(bakes, request=None, previous=None, supplement=None, fallback=None):
    manifest = json_from(bakes / "manifest.json")
    jobs = ranges(manifest)
    reuse = []
    if previous:
        configuration = json_from(request)
        older = json_from(previous / "manifest.json")
        if older["episode"] != manifest["episode"]:
            raise ValueError("Previous renders must belong to the same episode")
        old_jobs = {identity(job): job for job in ranges(older)}
        forced = set(configuration.get("repair_shots", []))
        forced_ranges = set(configuration.get("repair_ranges", []))
        shots = {shot["name"] for shot in manifest["shots"]}
        if not forced <= shots:
            raise ValueError(f"Unknown shots in correction batch: {sorted(forced - shots)}")
        if not forced_ranges <= {job["index"] for job in jobs}:
            raise ValueError("Unknown range index in correction batch")
        alternate = {}
        for folder, run_key, ranges_key in ((supplement, "replacement_run", "replacement_ranges"),
                                             (fallback, "fallback_run", "fallback_ranges")):
            if not folder:
                continue
            selected = configuration.get(ranges_key, [])
            if folder == supplement and "replacement_range" in configuration:
                selected = [configuration["replacement_range"]]
            if not selected or not set(selected) <= {job["index"] for job in jobs}:
                raise ValueError(f"Invalid alternate source ranges for {run_key}")
            if len(selected) != len(set(selected)) or set(selected) & alternate.keys():
                raise ValueError("Alternate source ranges must be unique")
            alternate.update({index: (folder, configuration[run_key]) for index in selected})

        def matches(job, folder):
            name = job["shot"] + ".json"
            return (folder / name).is_file() and (bakes / name).read_bytes() == (folder / name).read_bytes()

        for job in jobs:
            older_job = old_jobs.get(identity(job))
            if job["shot"] in forced or job["index"] in forced_ranges:
                continue
            if job["index"] in alternate:
                folder, run_id = alternate[job["index"]]
                source_manifest = json_from(folder / "manifest.json")
                source_ranges = {identity(item): item["index"] for item in ranges(source_manifest)}
                if source_manifest["episode"] != manifest["episode"] or identity(job) not in source_ranges or not matches(job, folder):
                    raise ValueError(f"Alternate source range {job['index']} does not match the current bake")
                reuse.append(dict(job, source_index=source_ranges[identity(job)], previous_run=run_id))
            elif older_job and matches(job, previous):
                reuse.append(dict(job, source_index=older_job["index"], previous_run=configuration["previous_run"]))
        if configuration.get("assemble_only", False):
            if len(reuse) != len(jobs):
                raise ValueError("Assembly-only recovery requires every range to be reusable")
        elif len(reuse) == len(jobs):
            raise ValueError("No visual change detected. Use the audio finishing step for audio-only adjustments.")
    skip = {item["index"] for item in reuse}
    jobs = [job for job in jobs if job["index"] not in skip]
    (bakes / "reuse.json").write_text(json.dumps(reuse, indent=2) + "\n", encoding="utf-8")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write("matrix="+json.dumps(dict(include=jobs),separators=(",",":"))+"\n")
        out.write("episode="+manifest["episode"]+"\n")
        out.write("reused="+str(len(reuse))+"\n")
        out.write("fresh="+str(len(jobs))+"\n")
    print(json.dumps(dict(frames=manifest["frames"], shards=len(jobs), reused=len(reuse), size=RESOLUTION)))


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
        cmd += ["-ss",f"{start:.6f}","-i",str(music)]
        base_level = 0.38
        level = str(base_level)
        for start_quiet, end_quiet, *override in metadata.get("quiet", []):
            quiet_level = override[0] if override else .18
            ramp = f"min(1,min((t-{start_quiet})/.09,({end_quiet}-t)/.09))"
            dipped = f"{base_level}-({base_level-quiet_level})*{ramp}"
            level = f"if(between(t,{start_quiet},{end_quiet}),{dipped},{level})"
        filters.append(f"[1:a]aresample=48000,volume='{level}':eval=frame,afade=t=out:st={max(0,duration-.35):.6f}:d=0.35[music]")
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


def restore_reused_ranges(parts, bakes, previous_parts):
    reuse_file = bakes / "reuse.json"
    reuse = json_from(reuse_file) if reuse_file.exists() else []
    if reuse and not previous_parts:
        raise RuntimeError("Reusable ranges were planned but earlier artifacts are missing")
    if not reuse:
        return
    receipts = {}
    for p in previous_parts.glob("**/[0-9][0-9][0-9].json"):
        receipt_key = (p.relative_to(previous_parts).parts[0], p.stem)
        if receipt_key in receipts:
            raise RuntimeError(f"Duplicate source receipt for run and range {receipt_key}")
        receipts[receipt_key] = p
    reuse_folder = parts / "reused"
    reuse_folder.mkdir(parents=True, exist_ok=True)
    for job in reuse:
        receipt_key = (str(job["previous_run"]), f"{job['source_index']:03d}")
        source = receipts.get(receipt_key)
        if source is None:
            raise RuntimeError(f"Missing source receipt for run and range {receipt_key}")
        receipt = json_from(source)
        if identity(receipt) != identity(job):
            raise RuntimeError(f"Prior render does not match planned range {job}")
        target = reuse_folder / f"{job['index']:03d}"
        shutil.copyfile(source.with_suffix(".mp4"), target.with_suffix(".mp4"))
        shutil.copyfile(source.parent / (source.stem + "-proof.png"), target.parent / (target.name + "-proof.png"))
        receipt.update(index=job["index"], previous_run=job["previous_run"])
        target.with_suffix(".json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


def assemble(parts, bakes, output, previous_parts=None):
    output.mkdir(parents=True,exist_ok=True)
    manifest = json_from(bakes/"manifest.json")
    restore_reused_ranges(parts, bakes, previous_parts)
    receipts = sorted(parts.glob("**/[0-9][0-9][0-9].json"), key=lambda p: p.stem)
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
    p.add_argument("--request",type=Path)
    p.add_argument("--previous",type=Path)
    p.add_argument("--supplement",type=Path)
    p.add_argument("--fallback",type=Path)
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
    p.add_argument("--previous-parts",type=Path)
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
