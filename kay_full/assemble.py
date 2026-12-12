"""Assemble verified current Kay shards, using the frame-coverage policy from EP01."""
import json,pathlib,subprocess,hashlib
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    root=pathlib.Path('kay_shards');out=pathlib.Path('kay_final');out.mkdir(exist_ok=True)
    old=json.loads(pathlib.Path('shredder/qa/final_assembly_manifest.json').read_text())
    expected=[s['sha256'] for s in old['shards']]
    rows=[]
    for p in root.rglob('part.json'):
        d=json.loads(p.read_text());v=p.with_suffix('.mp4')
        assert sha(v)==d['output_sha256'];assert d['header_sha256']=='a664c3f384f9c1bb6277066a06fc12b40adf5f7ccdb42a75665e44c83e30cb05'
        rows.append((d['first'],d,v.resolve()))
    rows.sort();assert len(rows)==4
    assert [d['input_sha256'] for _,d,_ in rows]==expected
    assert [n for _,d,_ in rows for n in range(d['first'],d['last']+1)]==list(range(2508))
    listing=out/'concat.txt'
    listing.write_text(''.join("file '"+str(v)+"'\n"+f"duration {d['frames']/60:.12f}\n" for _,d,v in rows))
    v=out/'KAY_EP01_V5_SILENT.mp4'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','0','-i',str(listing),'-map','0:v:0','-c','copy','-movflags','+faststart',str(v)],check=True)
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate,nb_frames,duration,time_base:frame=best_effort_timestamp','-show_frames','-of','json',str(v)]))
    stream=data['streams'][0];assert int(stream['nb_frames'])==2508 and stream['r_frame_rate']=='60/1' and abs(float(stream['duration'])-41.8)<1e-4
    from fractions import Fraction
    tb=Fraction(stream['time_base']);frames=data['frames'];assert len(frames)==2508
    assert all(abs(Fraction(f['best_effort_timestamp'])*tb-Fraction(i,60))<=tb for i,f in enumerate(frames))
    subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(v),'-f','null','-'],check=True)
    qa=out/'qa';qa.mkdir(exist_ok=True)
    import shutil
    for p in root.rglob('*.png'):shutil.copyfile(p,qa/p.name)
    receipt={'method':'approved EP01 lossless Blender frames + exact rendered V5 header; not a fresh geometry rebuild','original_blender_run':48823917685,'header_blender_run':48957247690,'frames':2508,'duration':41.8,'cadence':'PASS','decode':'PASS','output_sha256':sha(v),'shards':[d for _,d,_ in rows],'audio':'intentionally excluded on public GitHub; mux approved EP01 AAC locally'}
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2));listing.unlink();print(json.dumps(receipt))
if __name__=='__main__':main()
