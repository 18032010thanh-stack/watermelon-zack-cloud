"""R08 verified stream-copy assembly; no render, no release approval, no audio upload.
Accepts exact contiguous motion manifests or sample preview manifests with one
record per segment; source, frame range, codec config, packet bytes and PTS
must agree. Only use after the applicable visual gate for production.
"""
import argparse, hashlib, json, pathlib, subprocess, tempfile
from fractions import Fraction


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def probe(path):
    data = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_streams',
        '-show_packets', '-show_data_hash', 'sha256', '-show_entries',
        'stream=codec_name,profile,level,width,height,pix_fmt,avg_frame_rate,time_base,extradata_hash:packet=pts,dts,data_hash',
        '-of', 'json', str(path)]))
    return data['streams'][0], data['packets']


def validate_media(path, width, fps, n):
    st, pk = probe(path)
    check((st['width'], st['height'], st['avg_frame_rate']) ==
          (width, width * 16 // 9, f'{fps}/1'), f'Video contract: {path}')
    tb = Fraction(st['time_base'])
    expected = [Fraction(i, fps) for i in range(n)]
    check([int(p['pts'])*tb for p in pk] == expected, f'PTS: {path}')
    check([int(p['dts'])*tb for p in pk] == expected, f'DTS: {path}')
    check(st.get('extradata_hash'), f'Missing codec extradata: {path}')
    check(all('data_hash' in p for p in pk), f'Missing packet hashes: {path}')
    return st, [p['data_hash'] for p in pk]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--mode', choices=['proof','preview','final'], required=True)
    p.add_argument('--source', required=True)
    p.add_argument('--start', type=int, default=0)
    p.add_argument('--end', type=int, default=1800)
    p.add_argument('--width', type=int, required=True)
    p.add_argument('--fps', type=int, choices=[10,15,30], required=True)
    p.add_argument('--manifest', type=pathlib.Path, nargs='+', required=True)
    p.add_argument('--out', type=pathlib.Path, required=True)
    a = p.parse_args()
    check(len(a.source)==40 and all(c in '0123456789abcdef' for c in a.source), 'Exact source SHA required')
    check(0 <= a.start < a.end <= 1800, 'Invalid range')
    step = 30 // a.fps
    check(a.start % step == a.end % step == 0, 'Frame sample phase mismatch')
    if a.mode == 'final':
        check((a.start,a.end,a.width,a.fps)==(0,1800,1440,30),'Final contract')
    elif a.mode == 'preview':
        check((a.start,a.end)==(0,1800) and a.width in (540,720) and a.fps in (10,15),'Preview contract')
    else:
        check(a.fps==30 and a.width in (720,1440),'Proof contract')
    records=[]
    for mf in a.manifest:
        m=json.loads(mf.read_text())
        check(m['source_revision']==a.source, f'Mixed source: {mf}')
        x,y=m['start'],m['end']
        check(a.start<=x<y<=a.end and x%step==y%step==0, f'Range: {mf}')
        if 'records' in m:
            hits=[r for r in m['records'] if r['fps']==a.fps and r['frames']==list(range(x,y,step))]
            check(len(hits)==1, f'Sample manifest: {mf}')
            r=hits[0]; path=mf.parent/r['file']; expected=r['sha256']
        else:
            check([f['frame'] for f in m['frames']]==list(range(x,y,step)),f'Frame list: {mf}')
            path=mf.parent/m['video']; expected=m['sha256']
        check(digest(path)==expected,f'File SHA256: {path}')
        records.append((x,y,path.resolve()))
    records.sort()
    check(records[0][0]==a.start and records[-1][1]==a.end and
          all(left[1]==right[0] for left,right in zip(records,records[1:])), 'Coverage gap/overlap')
    config=None; hashes=[]
    keys=('codec_name','profile','level','width','height','pix_fmt','avg_frame_rate','time_base','extradata_hash')
    for x,y,path in records:
        st,pk=validate_media(path,a.width,a.fps,(y-x)//step)
        cur=tuple(st[k] for k in keys)
        if config is None: config=cur
        check(cur==config, f'Incompatible stream headers: {path}')
        hashes.extend(pk)
    out=a.out.resolve(); out.parent.mkdir(parents=True,exist_ok=True)
    check(out not in [r[2] for r in records],'Output must not overwrite input')
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        temp=pathlib.Path(temp); cat=temp/'concat.txt'; stage=temp/'master.mp4'; lines=[]
        # Alias inputs to safe short names. Use cumulative integer microseconds
        # to avoid duration-rounding drift over many independently encoded shards.
        for i,(x,y,path) in enumerate(records):
            alias=temp/f'{i:03d}.mp4';alias.symlink_to(path)
            us=round(Fraction((y-a.start)*1000000,30))-round(Fraction((x-a.start)*1000000,30))
            lines.extend([f"file '{alias.name}'", f'duration {us//1000000}.{us%1000000:06d}'])
        cat.write_text('\n'.join(lines)+'\n')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','0','-auto_convert','0','-i',str(cat),'-map','0:v:0','-c:v','copy','-an','-video_track_timescale','90000','-movflags','+faststart',str(stage)],check=True)
        st,pk=validate_media(stage,a.width,a.fps,(a.end-a.start)//step)
        check(pk==hashes,'Packet payload changed during concat')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(stage),'-f','null','-'],check=True)
        stage.replace(out)
    receipt={'status':'STREAM_COPY_TECHNICAL_PASS_NOT_VISUAL_APPROVAL','mode':a.mode,'source_revision':a.source,'start':a.start,'end':a.end,'width':a.width,'height':a.width*16//9,'fps':a.fps,'frames':len(hashes),'packet_payloads_preserved':True,'full_decode_pass':True,'sha256':digest(out),'ranges':[[x,y] for x,y,_ in records]}
    out.with_suffix('.receipt.json').write_text(json.dumps(receipt,indent=2)+'\n'); print(json.dumps(receipt))

if __name__=='__main__': main()
