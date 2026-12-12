"""Reuse EP01's original run identity and verified RGB shard hashes."""
import pathlib,json,hashlib,zipfile,sys,subprocess
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def probe(p):
    j=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,nb_frames,r_frame_rate,duration','-of','json',str(p)]))
    v=j['streams'][0];assert (v['width'],v['height'],v['r_frame_rate'])==(1080,1920,'60/1'),v
    return v
def main():
    z=pathlib.Path(sys.argv[1]);a,b=int(sys.argv[2]),int(sys.argv[3]);expected=sys.argv[4];dest=pathlib.Path('verified_input');dest.mkdir(exist_ok=True)
    with zipfile.ZipFile(z) as ar:
        receipts=[n for n in ar.namelist() if n.endswith('request_receipt.json')]
        assert len(receipts)==1,receipts
        r=json.loads(ar.read(receipts[0]))
        assert str(r['run_id'])=='48823917685' and r['head_sha']=='6df3c353c2d5517db0642f2de7d1e82e516aacc5'
        assert r['technical_validation']=='PASS' and r['frame_ids']==list(range(a,b+1))
        assert r['media']['sha256']==expected
        files=[n for n in ar.namelist() if pathlib.PurePosixPath(n).name==r['media']['file']]
        assert len(files)==1
        import shutil
        path=dest/'source.mp4'
        with ar.open(files[0]) as f,path.open('wb') as w:shutil.copyfileobj(f,w,1048576)
    assert sha(path)==expected
    assert int(probe(path)['nb_frames'])==b-a+1
    print('VERIFIED_OLD_BLENDER_RENDER',a,b,expected)
if __name__=='__main__':main()
