"""BD02 only: a compact, grounded seated typing pose.
Preserve all other R03 actors and scene timing. Native Blender curves only.
"""
from stickman import Stickman,joint,rounded_path
from mathutils import Vector
from math import sin,pi
class TypingMusk(Stickman):
    CHAIR_ADVANCE=.12
    UPPER=.218
    FORE=.202
    def pose(self,walk=0,phase=0,gesture=0,sit=0,look=0,feet_override=None,reaction=0):
        super().pose(walk=walk,phase=phase,gesture=gesture,sit=sit,
                     look=look,feet_override=feet_override,reaction=reaction)
        if sit<.99:return
        # Chair is moved 0.12 toward the desk. Actor faces +Y in the world,
        # so local -Y is toward the actual keyboard keys at world y=-.44.
        shoulder=self.controls["shoulder"].location.copy()
        report=[]
        for side,sg in (("L",-1),("R",1)):
            sh=shoulder+Vector((sg*.012,0,0))
            # Cap bottom contacts key top .9855; the other hand lifts a
            # little, without stretching or changing the length of a bone.
            wave=sin(phase*2.8+(0 if sg<0 else pi))
            lift=.014*max(0,wave)**2
            desired=Vector((sg*.122,-.35,.9855+.0175+lift))
            elbow,tip=joint(sh,desired,self.UPPER,self.FORE,(sg*.16,.22,-1.0))
            self.arms[side].set(rounded_path([sh,elbow,tip],.049))
            self.controls["wrist"+side].location=tip
            err=(tip-desired).length
            upper=(elbow-sh).length;fore=(tip-elbow).length
            assert err<1e-5,(side,"typing reach",err)
            assert abs(upper-self.UPPER)<1e-5 and abs(fore-self.FORE)<1e-5
            assert elbow.z<sh.z-.055,(side,"elbow not naturally bent",elbow.z,sh.z)
            assert tip.z-.0175>=.9855-1e-5
            report.append({"side":side,"upper_length":upper,"forearm_length":fore,"tip_error":err,
                           "key_gap":tip.z-.0175-.9855,"elbow":list(elbow),"wrist":list(tip)})
        self.typing_qa=report
