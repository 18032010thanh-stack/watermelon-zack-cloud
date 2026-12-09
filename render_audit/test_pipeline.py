import json, os, pathlib, tempfile, unittest, sys
from PIL import Image
import pipeline as p
from segment_keys import render_key,post_key,dirty
class Tests(unittest.TestCase):
    def test_partition(self):
        g=p.partition(range(1,39),4);self.assertEqual([i for x in g for i in x],list(range(1,39)));self.assertEqual(len(g),4);self.assertEqual(p.ranges([1,2,5,6]),[[1,2],[5,6]]);self.assertEqual(p.partition([],4),[])
    def test_manifest(self):
        args=dict(engine='e',asset_dependencies=['a'],bake='b',camera='c',lighting='l',profile={'samples':16},runtime='r',temporal_context='t');k=render_key(**args);self.assertNotEqual(k,render_key(**dict(args,camera='new')));self.assertEqual(dirty({'s':k},{'s':k}),[]);self.assertEqual(dirty({'s':k},{'s':'different'}),['s']);self.assertNotEqual(post_key([k],'a','t','c','m','g','e'),post_key([k],'b','t','c','m','g','e'))
    def test_receipt_and_merge(self):
        cwd=os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            try:
                os.chdir(d);root=pathlib.Path('plan/frames');root.mkdir(parents=True);p.write('plan/manifest.json',{'key':'test','legacy':False,'reused':list(range(1,39))});im=Image.new('RGB',(540,960),(21,42,63));files={}
                for i in range(1,39):
                    name=f'{i:04d}.png';im.save(root/name);files[name]=p.digest(root/name)
                r={'render_key':'test','files':files};p.write('plan/receipt.json',r);self.assertEqual(len(p.validate_receipt(root,r,'test')),38)
                with self.assertRaises(RuntimeError):p.validate_receipt(root,r,'wrong')
                a=root/'0001.png';orig=a.read_bytes();a.write_bytes(orig[:-3]);self.assertFalse(p.png_valid(a));a.write_bytes(orig)
                missing=dict(r,files=dict(files));missing['files'].pop('0038.png');p.write('plan/receipt.json',missing)
                with self.assertRaises(RuntimeError):p.merge_cmd(None)
                self.assertFalse(pathlib.Path('result/b09-motion.mp4').exists());import shutil;shutil.rmtree('result');p.write('plan/receipt.json',r);p.merge_cmd(None);self.assertTrue(pathlib.Path('result/b09-motion.mp4').exists())
                # duplicate conflict and invalid hash
                other=pathlib.Path('other.png');Image.new('RGB',(540,960),(0,0,0)).save(other)
                with self.assertRaises(RuntimeError):p.add_frames(root,{1:other})
            finally:os.chdir(cwd)
if __name__=='__main__':unittest.main()
