"""Mux supplied reference audio without changing the GitHub-rendered picture."""
import argparse
import hashlib
import json
import subprocess
from fractions import Fraction
from pathlib import Path


SOURCE_SHA = '2c9555968d2ade1809fcdf87a536465da8d7b6fed26c1ed34678961d93fd4e58'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def probe(path):
    return json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-count_frames', '-show_streams',
        '-show_format', '-of', 'json', str(path)]))


def picture_hash(path):
    return subprocess.check_output([
        'ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:v:0',
        '-c:v', 'copy', '-bsf:v', 'h264_mp4toannexb', '-f', 'hash',
        '-hash', 'sha256', '-'], text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('visual', 'render-receipt', 'audio', 'source-reference', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    receipt = json.loads(args.render_receipt.read_text())
    assert receipt['task'] == 'fire-reference-20261211'
    assert receipt['decode'] == 'PASS' and receipt['frames'] == 2910
    assert receipt['presentation_timing']['status'] == 'PASS'
    assert sha(args.visual) == receipt['sha256']
    assert sha(args.source_reference) == SOURCE_SHA
    sound = probe(args.audio)['streams']
    assert len(sound) == 1 and sound[0]['codec_type'] == 'audio'
    assert sound[0]['codec_name'] == 'aac' and sound[0]['sample_rate'] == '44100'
    assert sound[0]['channels'] == 2 and Fraction(sound[0]['duration']) == Fraction(97, 2)
    args.output.mkdir(parents=True, exist_ok=True)
    movie = args.output / 'FIRE_R06_REFERENCE_PREVIEW_1080x1920_60fps_AUDIO.mp4'
    subprocess.run([
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
        '-i', str(args.visual), '-i', str(args.audio),
        '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy', '-t', '48.5',
        '-map_metadata', '-1', '-movie_timescale', '60000',
        '-video_track_timescale', '60000', '-movflags', '+faststart', str(movie)], check=True)
    result = probe(movie)
    video = next(s for s in result['streams'] if s['codec_type'] == 'video')
    audio = next(s for s in result['streams'] if s['codec_type'] == 'audio')
    assert (video['width'], video['height']) == (1080, 1920)
    assert int(video['nb_read_frames']) == 2910
    assert Fraction(video['r_frame_rate']) == Fraction(video['avg_frame_rate']) == 60
    assert Fraction(video['time_base']) * int(video['duration_ts']) == Fraction(97, 2)
    assert Fraction(video['start_time']) == Fraction(audio['start_time']) == 0
    assert Fraction(audio['duration']) == Fraction(97, 2)
    before, after = picture_hash(args.visual), picture_hash(movie)
    assert before == after, 'Picture elementary stream changed during audio mux'
    subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(movie), '-f', 'null', '-'], check=True)
    delivery = {
        'task': receipt['task'], 'file': movie.name, 'sha256': sha(movie),
        'file_size_bytes': movie.stat().st_size, 'width': 1080, 'height': 1920,
        'fps': 60, 'frames': 2910, 'duration_s': 48.5, 'decode': 'PASS',
        'picture_bitstream_preserved': True, 'picture_elementary_stream_hash': after,
        'picture_render_host': 'GitHub Actions', 'audio_mux_host': 'ChatGPT workspace',
        'audio': {'source_reference_sha256': SOURCE_SHA, 'trimmed_audio_sha256': sha(args.audio),
                  'origin': 'supplied reference video', 'alignment_start_s': 0,
                  'duration_s': 48.5, 'codec': 'AAC', 'sample_rate': 44100,
                  'channels': 2, 'trim_encode': 'AAC 192k; atrim 0..48.5; asetpts start at zero',
                  'auditioned': False},
        'render_receipt': receipt, 'user_quality_approval': False}
    path = args.output / 'FIRE_REFERENCE_DELIVERY_RECEIPT.json'
    path.write_text(json.dumps(delivery, indent=2) + '\n')
    print(json.dumps({k: delivery[k] for k in ('file', 'sha256', 'file_size_bytes',
                     'fps', 'frames', 'duration_s', 'decode', 'picture_bitstream_preserved')}))


if __name__ == '__main__':
    main()
