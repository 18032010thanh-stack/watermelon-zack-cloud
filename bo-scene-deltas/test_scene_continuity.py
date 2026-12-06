import math, unittest
from scene_continuity import seat_track,shadow_step

class TestContinuity(unittest.TestCase):
    def test_two_seats_follow_same_turn_and_stop(self):
        pose={"loc":[0,0,0],"yaw":0,"vis":True,"joints":{"Left Leg":[1,0,0]}}
        bake={"fps":4,"frames":[{"actors":{"a":dict(pose),"b":dict(pose)}} for _ in range(13)]}
        path=[(0,0,0,0,0,0),(1,0,10,90,0,0),(2,10,10,90,0,0),(3,10,10,90,0,0)]
        windows=[dict(actor=a,seat_id=a,start_frame=0,end_frame=12,local_root=(x,0,1),local_yaw_deg=0) for a,x in [("a",-2),("b",2)]]
        out=seat_track(bake,path,windows)
        for f in out["frames"]:
            a,b=f["actors"]["a"],f["actors"]["b"]
            self.assertAlmostEqual(math.dist(a["loc"],b["loc"]),4)
            self.assertEqual(a["joints"],pose["joints"])
        self.assertAlmostEqual(out["frames"][4]["actors"]["a"]["loc"][1],8)
        self.assertEqual(out["frames"][8]["actors"],out["frames"][12]["actors"])
        self.assertEqual(bake["frames"][4]["actors"]["a"]["loc"],[0,0,0])
        with self.assertRaises(ValueError):seat_track(bake,path,[windows[0],dict(windows[1],seat_id="a")])
    def test_owner_specific_events(self):
        s=shadow_step([],night=True,off_street_owners=["a"],directly_lit_owners=[])
        self.assertEqual(s["detached"],["a"])
        s=shadow_step(s["active"],night=True,off_street_owners=[],directly_lit_owners=["b"])
        self.assertEqual(s["active"],["a"])
        s=shadow_step(s["active"],night=True,off_street_owners=["b"],directly_lit_owners=["a"])
        self.assertEqual(s["returned"],["a"]);self.assertEqual(s["active"],["b"])
        s=shadow_step(s["active"],night=True,off_street_owners=[],directly_lit_owners=["b"])
        self.assertEqual(s["active"],[])
        self.assertEqual(shadow_step([],night=True,off_street_owners=[],directly_lit_owners=[])["active"],[])
        self.assertEqual(shadow_step([],night=False,off_street_owners=["a"],directly_lit_owners=[])["active"],[])
if __name__=="__main__":unittest.main()
