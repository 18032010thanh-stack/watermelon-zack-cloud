#!/usr/bin/env python3
"""Whole-film verification for the reference-driven Blender Shredder reconstruction.

Uses only Python's standard library plus ffmpeg/ffprobe. Reads both complete
videos at native resolution; never substitutes a still-image or resized score.
No listening or creative-approval claim is made by this numeric verification.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, re, statistics, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REF = ROOT / 'upload/YTSave.to_Shorts_Media_hFXSsazuXYw_Motivation-vs-Discipline-vs-Obsession-vs-Madness-The-Shredder-shorts_001_1080p.mp4'
DEFAULT_FINAL = ROOT / 'deliverables/SHREDDER_BLENDER_FINAL_1080P60.mp4'
EXPECTED = {'width': 1080, 'height': 1920, 'fps': 60, 'frames': 2508, 'video_seconds': 41.8}

def run(cmd, *, cwd=None):
    p = subprocess.run([str(x) for x in cmd], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        raise RuntimeError(f'Command failed ({p.returncode}): {cmd[0]}\n{p.stderr.decode(errors="replace")[-6000:]}')
    return p

def file_sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(4 * 1024 * 1024), b''): h.update(b)
    return h.hexdigest()

def probe(path):
    p = run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path])
    d = json.loads(p.stdout)
    return {'path': str(path), 'sha256': file_sha256(path), 'size_bytes': path.stat().st_size,
            'format': d['format'], 'video': next(s for s in d['streams'] if s['codec_type'] == 'video'),
            'audio': next((s for s in d['streams'] if s['codec_type'] == 'audio'), None)}

def frame_timing(path, log_path):
    # -show_frames actually decodes the video and returns presentation ordering.
    p = run(['ffprobe', '-v', 'error', '-err_detect', 'explode', '-select_streams', 'v:0',
             '-show_frames', '-show_entries', 'frame=best_effort_timestamp_time,duration_time,pkt_duration_time',
             '-of', 'json', path])
    log_path.write_bytes(p.stderr)
    frames = json.loads(p.stdout)['frames']
    pts = [float(f['best_effort_timestamp_time']) for f in frames]
    if not pts: raise RuntimeError(f'No decoded video frames: {path}')
    diffs = [b-a for a, b in zip(pts, pts[1:])]
    max_cadence_error = max(abs(p-pts[0]-i/EXPECTED['fps']) for i, p in enumerate(pts))
    return {'decoded_frames': len(frames), 'first_pts_seconds': pts[0], 'last_pts_seconds': pts[-1],
            'min_frame_step_seconds': min(diffs) if diffs else None,
            'max_frame_step_seconds': max(diffs) if diffs else None,
            'max_deviation_from_60fps_seconds': max_cadence_error,
            'decode_stderr': p.stderr.decode(errors='replace'),
            'fully_decoded': not bool(p.stderr.strip())}

def audio_checks(path, audio_stream, log_path):
    if audio_stream is None: return {'present': False, 'fully_decoded': False}
    decoded = run(['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-err_detect', 'explode',
                   '-i', path, '-map', '0:a:0', '-vn', '-f', 'null', '-'])
    log_path.write_bytes(decoded.stderr)
    packets_result = run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_packets',
                         '-show_entries', 'packet=pts_time,dts_time,duration_time,size,side_data_list', '-of', 'json', path])
    packets = json.loads(packets_result.stdout).get('packets', [])
    # The data muxer concatenates unchanged encoded AAC packet payloads. It adds
    # no ADTS headers and performs no decode/re-encode; hash is over actual bytes.
    elementary = run(['ffmpeg', '-nostdin', '-v', 'error', '-i', path, '-map', '0:a:0',
                      '-c:a', 'copy', '-f', 'data', '-']).stdout
    first, last = (packets[0], packets[-1]) if packets else ({}, {})
    pts = [float(p['pts_time']) for p in packets if 'pts_time' in p]
    sample_rate = int(audio_stream.get('sample_rate', 0) or 0)
    return {'present': True, 'codec_name': audio_stream.get('codec_name'),
            'sample_rate': sample_rate, 'channels': audio_stream.get('channels'),
            'fully_decoded': not bool(decoded.stderr.strip()),
            'decode_stderr': decoded.stderr.decode(errors='replace'),
            'packet_count': len(packets), 'packet_payload_bytes': len(elementary),
            'aac_elementary_payload_sha256': hashlib.sha256(elementary).hexdigest(),
            'first_packet_pts_seconds': float(first['pts_time']) if 'pts_time' in first else None,
            'last_packet_pts_seconds': float(last['pts_time']) if 'pts_time' in last else None,
            'last_packet_duration_seconds': float(last.get('duration_time', 0)),
            'packet_end_seconds': float(last.get('pts_time', 0)) + float(last.get('duration_time', 0)),
            'stream_start_seconds': float(audio_stream.get('start_time', 0)),
            'stream_duration_seconds': float(audio_stream.get('duration', 0)),
            'packet_pts_strictly_increasing': all(b > a for a, b in zip(pts, pts[1:])),
            'first_packet_side_data': first.get('side_data_list', []),
            'last_packet_side_data': last.get('side_data_list', []),
            'packets': packets}

def rgb_normalization(stream):
    """Return a documented native-size colour conversion, no geometric resize."""
    pix = stream.get('pix_fmt', '')
    if pix.startswith(('rgb', 'bgr', 'gbr')):
        return 'format=rgb24,format=gbrp', {'input_pixel_format': pix, 'input_is_rgb': True,
                'operation': 'RGB channel layout only; no YUV matrix/range conversion'}
    matrix = stream.get('color_space')
    assumption = None
    if matrix not in ('bt709', 'bt470bg', 'smpte170m', 'smpte240m', 'bt2020nc', 'bt2020c', 'fcc'):
        assumption = f'Undeclared/unsupported YUV matrix {matrix!r}; BT.709 used to match declared reference.'
        matrix = 'bt709'
    matrix = {'bt470bg': 'bt601', 'smpte170m': 'bt601'}.get(matrix, matrix)
    source_range = 'pc' if stream.get('color_range') == 'pc' or pix.startswith('yuvj') else 'tv'
    filt = f'scale=iw:ih:in_color_matrix={matrix}:in_range={source_range}:out_range=pc,format=rgb24,format=gbrp'
    return filt, {'input_pixel_format': pix, 'input_is_rgb': False, 'matrix': matrix,
                  'input_range': source_range, 'output_range': 'full RGB', 'assumption': assumption,
                  'operation': 'Native-size swscale YUV-to-RGB conversion; bicubic chroma reconstruction'}

def parse_stats(path):
    rows = []
    for line in path.read_text().splitlines():
        if not line.startswith('n:'): continue
        d = {}
        for key, value in re.findall(r'([A-Za-z0-9_]+):([^\s]+)', line):
            try: d[key] = int(value) if key == 'n' else float(value)
            except ValueError: d[key] = value
        rows.append(d)
    return rows

def percentile(values, p):
    s = sorted(values)
    if not s: return None
    k = (len(s)-1)*p; lo = int(math.floor(k)); hi = int(math.ceil(k))
    return s[lo] if lo == hi else s[lo] + (s[hi]-s[lo])*(k-lo)

def numeric_summary(values):
    finite = [v for v in values if math.isfinite(v)]
    return {'minimum': min(values), 'maximum': max(values),
            'arithmetic_mean': statistics.mean(values),
            'finite_arithmetic_mean': statistics.mean(finite) if finite else None,
            'infinite_count': len(values)-len(finite),
            'p01': percentile(values, .01), 'median': percentile(values, .5), 'p95': percentile(values, .95)}

def whole_video_metrics(reference, final, ref_stream, final_stream, out):
    ref_filter, ref_conversion = rgb_normalization(ref_stream)
    target_filter, target_conversion = rgb_normalization(final_stream)
    # Cadence/PTS is checked separately. Normalize only the starting timestamp;
    # preserve all 2508 native presentation frames for framesync comparison.
    graph = (f'[0:v:0]settb=AVTB,setpts=PTS-STARTPTS,{ref_filter},split=2[ra][rb];'
             f'[1:v:0]settb=AVTB,setpts=PTS-STARTPTS,{target_filter},split=2[ta][tb];'
             '[ta][ra]psnr=stats_file=psnr.log:stats_version=2:output_max=1:shortest=1:repeatlast=0[ps];'
             '[tb][rb]ssim=stats_file=ssim.log:shortest=1:repeatlast=0[ss]')
    p = run(['ffmpeg', '-nostdin', '-hide_banner', '-v', 'info', '-xerror',
             '-threads', '2', '-i', reference, '-threads', '2', '-i', final,
             '-filter_complex_threads', '2', '-filter_complex', graph,
             '-map', '[ps]', '-map', '[ss]', '-an', '-f', 'null', '-'], cwd=out)
    (out/'whole_film_metric.log').write_bytes(p.stderr)
    psnr, ssim = parse_stats(out/'psnr.log'), parse_stats(out/'ssim.log')
    if len(psnr) != len(ssim): raise RuntimeError('PSNR/SSIM frame counts disagree')
    rows = []
    for a, b in zip(psnr, ssim):
        if a['n'] != b['n']: raise RuntimeError('PSNR/SSIM frame identities disagree')
        rows.append({'frame_index': a['n']-1, 'time_seconds': (a['n']-1)/EXPECTED['fps'],
                     **{f'psnr_{k}': v for k, v in a.items() if k != 'n'},
                     **{f'ssim_{k}': v for k, v in b.items() if k != 'n'}})
    with (out/'per_frame_quality.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    pvalues = [r['psnr_psnr_avg'] for r in rows]
    svalues = [r['ssim_All'] for r in rows]
    mean_mse = statistics.mean(r['psnr_mse_avg'] for r in rows)
    worst_psnr = sorted(rows, key=lambda r: r['psnr_psnr_avg'])[:12]
    worst_ssim = sorted(rows, key=lambda r: r['ssim_All'])[:12]
    return {'comparison_domain': 'native-resolution full-range RGB, 8-bit, all presentation frames',
            'reference_conversion': ref_conversion, 'final_conversion': target_conversion,
            'alignment': 'native PTS cadence verified separately; both start PTS reset to zero; no fps resampling',
            'compared_frames': len(rows), 'psnr_rgb_per_frame_db': numeric_summary(pvalues),
            'psnr_rgb_global_db': 10*math.log10(255*255/mean_mse) if mean_mse else float('inf'),
            'mean_mse_rgb': mean_mse, 'ssim_rgb_all_per_frame': numeric_summary(svalues),
            'worst_psnr_frames': worst_psnr, 'worst_ssim_frames': worst_ssim,
            'metric_precision': 'Per-frame MSE/PSNR/SSIM are ffmpeg stats precision; global PSNR derived from mean reported MSE.'}

def compare_audio(reference, final):
    if not reference['present'] or not final['present']:
        return {'pass': False, 'reason': 'Reference or final has no audio stream.'}
    sample_tolerance = 1/max(reference['sample_rate'], final['sample_rate'], 1)
    same_payload = reference['aac_elementary_payload_sha256'] == final['aac_elementary_payload_sha256']
    rp, fp = reference['packets'], final['packets']
    same_count = len(rp) == len(fp)
    same_packet_sizes = same_count and all(a.get('size') == b.get('size') for a,b in zip(rp,fp))
    max_pts_error = max((abs(float(a.get('pts_time', 0))-float(b.get('pts_time', 0))) for a,b in zip(rp,fp)), default=0)
    max_duration_error = max((abs(float(a.get('duration_time', 0))-float(b.get('duration_time', 0))) for a,b in zip(rp,fp)), default=0)
    side_data_equal = all(a.get('side_data_list', []) == b.get('side_data_list', []) for a,b in zip(rp,fp)) and same_count
    duration_delta = final['stream_duration_seconds'] - reference['stream_duration_seconds']
    codec_match = all(reference.get(k) == final.get(k) for k in ('codec_name','sample_rate','channels'))
    passed = (same_payload and same_count and same_packet_sizes and codec_match and reference['codec_name'] == 'aac'
              and reference['packet_pts_strictly_increasing'] and final['packet_pts_strictly_increasing']
              and reference['fully_decoded'] and final['fully_decoded']
              and max_pts_error <= sample_tolerance + 1e-6 and max_duration_error <= sample_tolerance + 1e-6
              and abs(duration_delta) <= sample_tolerance + 1e-6 and side_data_equal)
    return {'pass': passed, 'unchanged_aac_elementary_payload': same_payload,
            'packet_count_equal': same_count, 'packet_sizes_equal': same_packet_sizes, 'codec_sample_rate_channels_match': codec_match,
            'packet_side_data_equal': side_data_equal, 'maximum_packet_pts_delta_seconds': max_pts_error,
            'maximum_packet_duration_delta_seconds': max_duration_error,
            'stream_duration_delta_seconds': duration_delta, 'one_audio_sample_seconds': sample_tolerance,
            'listening_review_performed': False,
            'scope': 'Encoded AAC payload, complete audio decode, packet timing and metadata only; no listening claim.'}

def comparison_video(reference, final, output, ref_stream, final_stream):
    output.parent.mkdir(parents=True, exist_ok=True)
    font = Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
    if not font.exists(): raise RuntimeError('Comparison label font is unavailable')
    rf, _ = rgb_normalization(ref_stream); tf, _ = rgb_normalization(final_stream)
    graph = (f'[0:v:0]setpts=PTS-STARTPTS,{rf},scale=540:960:flags=lanczos,setsar=1,'
             f'pad=540:1000:0:40:color=0x111722,drawtext=fontfile={font}:text=REFERENCE:fontcolor=white:fontsize=23:x=(w-tw)/2:y=7[l];'
             f'[1:v:0]setpts=PTS-STARTPTS,{tf},scale=540:960:flags=lanczos,setsar=1,'
             f'pad=540:1000:0:40:color=0x111722,drawtext=fontfile={font}:text=BLENDER:fontcolor=white:fontsize=23:x=(w-tw)/2:y=7[r];'
             '[l][r]hstack=inputs=2:shortest=1,scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p[v]')
    video_only = output.with_name('.' + output.stem + '.video_only.mp4')
    muxed = output.with_name('.' + output.stem + '.muxed.mp4')
    # Limit only the video encode. An audio stream in this invocation could
    # lose its final packets when -frames:v reaches the last video frame.
    run(['ffmpeg', '-nostdin', '-hide_banner', '-v', 'warning', '-y', '-i', reference, '-i', final,
         '-filter_complex_threads', '2', '-filter_complex', graph, '-map', '[v]', '-an',
         '-frames:v', str(EXPECTED['frames']), '-r', '60', '-fps_mode', 'cfr', '-c:v', 'libx264',
         '-preset', 'medium', '-crf', '16', '-threads', '2', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709',
         '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv',
         '-movflags', '+faststart', video_only])
    # Add the complete source AAC afterwards; no frame/time/shortest limits.
    run(['ffmpeg', '-nostdin', '-hide_banner', '-v', 'warning', '-y',
         '-i', video_only, '-i', reference, '-map', '0:v:0', '-map', '1:a:0',
         '-c:v', 'copy', '-c:a', 'copy', '-map_metadata', '-1', '-movflags', '+faststart', muxed])
    muxed.replace(output)
    video_only.unlink()
    return {'path': str(output), 'sha256': file_sha256(output), 'width': 1080, 'height': 1000,
            'left': 'Reference, scaled to 540x960', 'right': 'Blender render, scaled to 540x960',
            'header_height': 40, 'frames': EXPECTED['frames'],
            'audio_mux': 'Complete original AAC copied in a separate mux without video frame/time limits',
            'purpose': 'Visual comparison only. Quality scores use the unscaled native 1080x1920 films.'}

def json_clean(value):
    if isinstance(value, float) and not math.isfinite(value): return 'Infinity' if value > 0 else '-Infinity' if value < 0 else None
    if isinstance(value, dict): return {k: json_clean(v) for k,v in value.items()}
    if isinstance(value, list): return [json_clean(v) for v in value]
    return value

def human_report(d):
    q=d.get('image_comparison', {}); a=d.get('audio_comparison', {}); checks=d['technical_checks']
    lines=['# Shredder — kiểm tra video toàn bộ', '',
           'Đây là báo cáo kiểm tra kỹ thuật và đo đối chiếu; không thay thế nhận xét trực tiếp về hình ảnh hoặc nghe âm thanh.', '',
           f"- Nguồn: `{Path(d['reference']['path']).name}`", f"- Blender: `{Path(d['final']['path']).name}`", '',
           '## Kiểm tra kỹ thuật', '', '| Hạng mục | Kết quả |', '|---|---|']
    lines += [f"| {k} | {'PASS' if v else 'FAIL'} |" for k,v in checks.items()]
    if q:
        lines += ['', '## Đối chiếu đủ mọi frame ở độ phân giải gốc', '',
                  f"- Số frame đối chiếu: **{q['compared_frames']}**.",
                  f"- PSNR RGB toàn phim từ MSE trung bình: **{q['psnr_rgb_global_db']:.4f} dB**.",
                  f"- PSNR thấp nhất của một frame: **{q['psnr_rgb_per_frame_db']['minimum']:.4f} dB**.",
                  f"- SSIM RGB trung bình: **{q['ssim_rgb_all_per_frame']['arithmetic_mean']:.6f}**.",
                  f"- SSIM RGB thấp nhất: **{q['ssim_rgb_all_per_frame']['minimum']:.6f}**.",
                  '- Chỉ số cao thể hiện mức gần nhau của mẫu ảnh; không được đổi thành tuyên bố giống tuyệt đối hoặc đã được người dùng duyệt.', '',
                  '### Frame có PSNR thấp nhất', '', '| Frame (bắt đầu từ 0) | Giây | PSNR RGB | SSIM RGB |', '|---:|---:|---:|---:|']
        lines += [f"| {r['frame_index']} | {r['time_seconds']:.4f} | {r['psnr_psnr_avg']:.4f} | {r['ssim_All']:.6f} |" for r in q['worst_psnr_frames']]
    lines += ['', '## Âm thanh', '',
              f"- Payload AAC giữ nguyên: **{a.get('unchanged_aac_elementary_payload', False)}**.",
              f"- Kiểm tra toàn bộ packet và thời gian: **{'PASS' if a.get('pass') else 'FAIL'}**.",
              f"- Chênh lệch thời lượng audio: **{a.get('stream_duration_delta_seconds', 'n/a')} giây**.",
              '- Hai luồng audio đã được giải mã kiểm tra. Không có tuyên bố đã nghe hoặc đánh giá chủ quan âm thanh.', '',
              '## Phạm vi và giới hạn', '',
              '- Video được tái dựng bằng hình học bề mặt Blender 2.5D dựa trên tham chiếu; không phải nhân vật 3D mới có rig độc lập.',
              '- PSNR/SSIM dùng đủ các frame ở 1080×1920, giữ 60fps và căn theo PTS gốc đã chuẩn hóa điểm bắt đầu.',
              '- Video đối chiếu cạnh nhau, nếu được tạo, chỉ phục vụ xem trực quan; không dùng bản thu nhỏ đó để tính điểm.',
              '- Cần xem các frame xấu nhất và các chuyển cảnh quan trọng trước khi kết luận chất lượng đồ họa hoàn tất.']
    return '\n'.join(lines)+'\n'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--final', type=Path, default=DEFAULT_FINAL)
    p.add_argument('--reference', type=Path, default=DEFAULT_REF)
    p.add_argument('--output-dir', type=Path, default=ROOT/'deliverables/SHREDDER_QA')
    p.add_argument('--comparison-output', type=Path)
    a=p.parse_args()
    # Do not run partial verification or create misleading reports before media exists.
    for path in (a.final, a.reference):
        if not path.is_file(): p.error(f'Media is not available yet: {path}')
    a.final=a.final.resolve();a.reference=a.reference.resolve();out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    print('QA: decoding complete videos and checking frame/audio timing...', flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        ref_future=pool.submit(probe,a.reference);final_future=pool.submit(probe,a.final)
        ref, final=ref_future.result(),final_future.result()
        rt=pool.submit(frame_timing,a.reference,out/'reference_video_decode.log')
        ft=pool.submit(frame_timing,a.final,out/'final_video_decode.log')
        ref['video_timing'],final['video_timing']=rt.result(),ft.result()
        ra=pool.submit(audio_checks,a.reference,ref['audio'],out/'reference_audio_decode.log')
        fa=pool.submit(audio_checks,a.final,final['audio'],out/'final_audio_decode.log')
        ref['audio_verification'],final['audio_verification']=ra.result(),fa.result()
    checks={}
    for name, data in [('reference',ref),('final',final)]:
        v=data['video'];t=data['video_timing']
        checks[name+'_native_resolution']=(v['width'],v['height'])==(EXPECTED['width'],EXPECTED['height'])
        checks[name+'_declared_60fps']=Fraction(v['avg_frame_rate'])==EXPECTED['fps'] and Fraction(v['r_frame_rate'])==EXPECTED['fps']
        checks[name+'_2508_decoded_frames']=t['decoded_frames']==EXPECTED['frames']
        checks[name+'_continuous_60fps_pts']=t['max_deviation_from_60fps_seconds']<=2e-6
        checks[name+'_complete_video_decode']=t['fully_decoded']
        checks[name+'_complete_audio_decode']=data['audio_verification']['fully_decoded']
    report={'expected':EXPECTED,'reference':ref,'final':final,'technical_checks':checks,
            'listening_review_performed':False,'creative_user_approval_claimed':False}
    report['audio_comparison']=compare_audio(ref['audio_verification'],final['audio_verification'])
    checks['aac_payload_and_packet_timing_preserved']=report['audio_comparison']['pass']
    report['duration_comparison']={
        'video_duration_delta_seconds':float(final['video'].get('duration',0))-float(ref['video'].get('duration',0)),
        'container_duration_delta_seconds':float(final['format'].get('duration',0))-float(ref['format'].get('duration',0)),
        'reference_audio_minus_video_seconds':float(ref['audio'].get('duration',0))-float(ref['video'].get('duration',0)) if ref['audio'] else None,
        'final_audio_minus_video_seconds':float(final['audio'].get('duration',0))-float(final['video'].get('duration',0)) if final['audio'] else None}
    checks['video_duration_matches_reference']=abs(report['duration_comparison']['video_duration_delta_seconds'])<=1e-6
    if checks['reference_native_resolution'] and checks['final_native_resolution']:
        print('QA: comparing all native-resolution RGB frames with PSNR and SSIM...', flush=True)
        report['image_comparison']=whole_video_metrics(a.reference,a.final,ref['video'],final['video'],out)
        checks['metrics_cover_all_2508_frames']=report['image_comparison']['compared_frames']==EXPECTED['frames']
    else:
        report['image_comparison_error']='Native dimensions differ; refused to resize media merely to obtain a score.'
        checks['metrics_cover_all_2508_frames']=False
    if a.comparison_output:
        print('QA: creating labelled full-length side-by-side comparison...', flush=True)
        report['side_by_side_video']=comparison_video(a.reference,a.final,a.comparison_output.resolve(),ref['video'],final['video'])
    # Packet timing arrays remain auditable separately without bloating the main report.
    for name,data in [('reference',ref),('final',final)]:
        packets=data['audio_verification'].pop('packets',[])
        (out/f'{name}_audio_packets.json').write_text(json.dumps(packets,indent=2))
    report['all_technical_checks_pass']=all(checks.values())
    report['elapsed_seconds']=time.monotonic()-start
    (out/'final_quality.json').write_text(json.dumps(json_clean(report),ensure_ascii=False,indent=2))
    (out/'FINAL_QA_REPORT.md').write_text(human_report(report))
    q=report.get('image_comparison',{})
    print(json.dumps(json_clean({'technical_pass':report['all_technical_checks_pass'],'compared_frames':q.get('compared_frames'),
          'psnr_rgb_global_db':q.get('psnr_rgb_global_db'),'ssim_rgb_mean':q.get('ssim_rgb_all_per_frame',{}).get('arithmetic_mean'),
          'aac_payload_and_timing_preserved':report['audio_comparison']['pass'],'report':str(out/'final_quality.json'),
          'worst_psnr_frame_indices':[r['frame_index'] for r in q.get('worst_psnr_frames',[])]}),ensure_ascii=False,indent=2))
    return 0 if report['all_technical_checks_pass'] else 2

if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e:
        print(f'FINAL VERIFICATION FAILED: {e}',file=sys.stderr)
        sys.exit(1)
