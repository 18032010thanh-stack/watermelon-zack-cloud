import copy, json, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from quality import plan_segments,verify_ranges
from core import validate
class Contract(unittest.TestCase):
 def fixture(self):
  return {'fps':30,'frames':[{'actors':{'A':{}},'cam':{}}],'r01':{'source_in_frame':0,'source_out_frame_exclusive':1,'cast_roles':{'A':'hero'},'props':[{'id':'x'}],'prop_frames':[{'frame':0,'props':[{'id':'x','mode':'held','attach_actor':'A'}]}],'action_frames':[{'frame':0,'channels':{}}]}}
 def test_scope(self):self.assertTrue(verify_ranges(30,plan_segments(30,7)))
 def test_gap(self):
  with self.assertRaises(ValueError):verify_ranges(8,[(1,4),(6,8)])
 def test_overlap(self):
  with self.assertRaises(ValueError):verify_ranges(8,[(1,4),(4,8)])
 def test_valid_bake(self):self.assertEqual(validate(self.fixture())['frames'],1)
 def test_duplicate_prop(self):
  d=self.fixture();d['r01']['prop_frames'][0]['props']*=2
  with self.assertRaises(ValueError):validate(d)
 def test_bad_owner(self):
  d=self.fixture();d['r01']['prop_frames'][0]['props'][0]['attach_actor']='lost'
  with self.assertRaises(ValueError):validate(d)
 def test_nonfinite(self):
  d=self.fixture();d['frames'][0]['cam']['x']=float('nan')
  with self.assertRaises(ValueError):validate(d)
