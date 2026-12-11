"""Accept only matching, complete ordered shards, then concatenate without rerender."""
import argparse
import hashlib
import json
import os
import subprocess
from fractions import Fraction
from pathlib import Path


TASK = 'fire-reference-20261211'
FRAME_COUNT = 2910
FPS = 60
SIZE = (1080, 1920)
TIMESCALE = 60000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def probe_video(movie, decoded_frames=False):
    command = ['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json']
    if decoded_frames:
        command += ['-count_frames', '-show_frames',
                    '-show_entries', 'frame=best_effort_timestamp,pts']
    command.append(str(movie))
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    require(not result.stderr.strip(), 'ffprobe reported decoding errors: ' + result.stderr[-1000:])
    probe = json.loads(result.stdout)
    streams = probe.get('streams', [])
    require(len(streams) == 1 and streams[0].get('codec_type') == 'video',
            'A visual shard/master must contain exactly one video stream')
    return probe, streams[0]


def check_video(video, count):
    require((video.get('width'), video.get('height')) == SIZE, 'Wrong encoded dimensions')
    require(Fraction(video['r_frame_rate']) == FPS, 'Wrong nominal frame rate')
    require(Fraction(video['avg_frame_rate']) == FPS, 'Nonuniform average frame rate')
    require(int(video['nb_frames']) == count, 'Encoded frame count differs from source interval')
    time_base = Fraction(video['time_base'])
    require(time_base == Fraction(1, TIMESCALE), 'Unexpected video time base')
    require(Fraction(int(video['duration_ts'])) * time_base == Fraction(count, FPS),
            'Encoded stream duration differs from its exact frame interval')
    require(Fraction(video.get('start_time', '0')) == 0, 'Encoded stream does not start at zero')
    return (video['codec_name'], video.get('pix_fmt'), video['time_base'],
            video['width'], video['height'], video['r_frame_rate'])


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    expected_sha = os.environ.get('GITHUB_SHA')
    expected_run = os.environ.get('GITHUB_RUN_ID')
    require(bool(expected_sha) and bool(expected_run), 'Current GITHUB_SHA and GITHUB_RUN_ID are required')
    candidates = {}
    for rp in sorted(a.input.rglob('receipt.json')):
        r=json.loads(rp.read_text())
        if 'start_frame' not in r:continue
        require(r.get('task') == TASK, 'Unexpected task in ' + str(rp))
        require(r.get('commit') == expected_sha and str(r.get('run_id')) == expected_run,
                'Shard does not belong to the current commit and run: ' + str(rp))
        start, end = r['start_frame'], r['end_frame_exclusive']
        require(type(start) is int and type(end) is int and 0 <= start < end <= FRAME_COUNT,
                'Invalid shard bounds: ' + str(rp))
        require(r.get('preview_stride') == 1 and r.get('fps') == FPS and r.get('source_fps') == FPS,
                'Preview frames cannot enter the full master')
        require((r.get('width'), r.get('height')) == SIZE, 'Wrong receipt dimensions')
        require(r.get('source_frames') == list(range(start, end)), 'Wrong source frame identities')
        require(r.get('output_frame_count') == end - start, 'Wrong receipt frame count')
        require(r.get('decode') == 'PASS', 'Shard has no successful decode receipt')
        require(Path(r['file']).name == r['file'] and Path(r['file']).suffix == '.mp4',
                'Shard filename must be a local MP4 basename')
        attempt = int(r['run_attempt'])
        require(attempt >= 1, 'Invalid run attempt')
        candidates.setdefault((start, end), {}).setdefault(attempt, []).append((r, rp.parent / r['file']))

    receipts = []
    rejected = []
    media_settings = None
    for interval, attempts in sorted(candidates.items()):
        # A rerun may leave both an original successful upload and a recovered
        # upload. Mixed attempts are valid only within this same commit/run.
        for attempt, duplicates in attempts.items():
            require(len({r['video_sha256'] for r, _ in duplicates}) == 1,
                    f'Conflicting outputs for interval {interval}, attempt {attempt}')
        selected = None
        for attempt in sorted(attempts, reverse=True):
            for r, movie in attempts[attempt]:
                try:
                    require(hashlib.sha256(movie.read_bytes()).hexdigest() == r['video_sha256'],
                            'Video SHA-256 mismatch')
                    _, video = probe_video(movie)
                    settings = check_video(video, interval[1] - interval[0])
                    if media_settings is not None:
                        require(settings == media_settings, 'Incompatible encoded stream settings')
                except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
                    rejected.append({'interval': list(interval), 'run_attempt': attempt,
                                     'file': str(movie.relative_to(a.input)), 'reason': str(exc)})
                    continue
                selected = (r, movie)
                media_settings = settings
                break
            if selected is not None:
                break
        require(selected is not None, f'No valid media for interval {interval}')
        receipts.append(selected)

    receipts.sort(key=lambda x:x[0]['start_frame'])
    require(receipts and receipts[0][0]['start_frame'] == 0, 'Missing first source frame')
    expected=0
    for r,pth in receipts:
        require(r['start_frame'] == expected, 'Gap or overlapping interval')
        expected=r['end_frame_exclusive']
    require(expected == FRAME_COUNT, 'Incomplete source coverage')
    a.output.mkdir(parents=True,exist_ok=True)
    listing=a.output/'concat.txt'
    listing.write_text(''.join("file '" + str(p.resolve()).replace("'", "'\\''") + "'\n" +
                               f"duration {r['output_frame_count'] / FPS:.9f}\n" for r,p in receipts))
    movie=a.output/'FIRE_REFERENCE_VISUAL_1080x1920_60fps.mp4'
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0',
                    '-i',str(listing),'-map','0:v:0','-an','-c:v','copy',
                    '-movie_timescale',str(TIMESCALE),'-video_track_timescale',str(TIMESCALE),
                    '-movflags','+faststart',str(movie)],check=True)
    probe, video = probe_video(movie, decoded_frames=True)
    check_video(video, FRAME_COUNT)
    require(int(video['nb_read_frames']) == FRAME_COUNT, 'Wrong decoded master frame count')
    frames = probe.pop('frames')
    require(len(frames) == FRAME_COUNT, 'Missing decoded presentation timestamps')
    time_base = Fraction(video['time_base'])
    pts = []
    for index, frame in enumerate(frames):
        timestamp = int(frame.get('best_effort_timestamp', frame.get('pts')))
        require(timestamp * time_base == Fraction(index, FPS),
                f'Presentation time gap or duplicate at frame {index}: {timestamp}')
        pts.append(timestamp)
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(movie),'-f','null','-'],check=True)
    timing = {'status': 'PASS', 'decoded_frames': len(pts), 'time_base': video['time_base'],
              'first_pts': pts[0], 'last_pts': pts[-1], 'step_ticks': TIMESCALE // FPS,
              'duration_s': float(Fraction(FRAME_COUNT, FPS))}
    summary={'task':TASK,'commit':expected_sha,'run_id':expected_run,
             'assembly_attempt':os.environ.get('GITHUB_RUN_ATTEMPT'),
             'frames':int(video['nb_read_frames']),'fps':FPS,
             'width':video['width'],'height':video['height'],'duration_s':timing['duration_s'],
             'decode':'PASS','presentation_timing':timing,'file':movie.name,
             'sha256':hashlib.sha256(movie.read_bytes()).hexdigest(),
             'audio':'not present; visual master','user_quality_approval':False,
             'shards':[r for r,_ in receipts],'rejected_candidates':rejected}
    (a.output/'FINAL_RENDER_RECEIPT.json').write_text(json.dumps(summary,indent=2)+'\n')
    (a.output/'ffprobe.json').write_text(json.dumps(probe,indent=2)+'\n')
    print('FINAL_FRAME_COVERAGE_PASS 2910 frames at60fps; exact decoded presentation timing')

if __name__=='__main__':main()
