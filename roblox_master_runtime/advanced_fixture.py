"""Seat-support pose and one-owner held->world release: new diagnostic, not R01 story replay."""
from pathlib import Path
import argparse,json,math,os,subprocess
import core as M
import quality

def build(project,author,out):
    M.configure(project,author)
    s=M.Shot('SEAT_RELEASE',2,'classroom','Seated student watches another student release a paper boat onto desk',subjects=['seated','standing'])
    a=s.person('seated','student',(0,0,.2),0,'neutral');M.seat(a)
    M.pose(a,0,{'arms.swing':50,'head.turn':-15})
    M.face(a,.75,'shock')
    b=s.person('standing','friend',(3.35,-.15,0),-25,'happy')
    b.key(0,{'rarm.swing':75,'rarm.raise':8,'head.turn':18})
    M.pose(b,.5,{'rarm.swing':101,'rarm.raise':0},duration=.2)
    release=.75;end=(.5,1.65,3.12)
    def boat(t):
        if t<release:return M.held('boat',b,'Right Arm',(0,0,-1),(0,0,0),(.65,)*3)
        p=M.hand(b,release);u=min(1,(t-release)/.75)
        xyz=tuple((1-u)*x+u*y for x,y in zip(p,end))
        xyz=(xyz[0],xyz[1],xyz[2]+1.3*math.sin(math.pi*u))
        return M.world('boat',xyz,(0,0,12*u),(.65,)*3)
    s.prop('boat','paperboat',boat)
    M.track_camera(s,(1.25,.7,3),(7.5,10,6.4),51)
    return s.bake(out)

def main():
    p=argparse.ArgumentParser();p.add_argument('--project',type=Path,required=True);p.add_argument('--author',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    source=Path(__file__).resolve().parent;project=a.project.resolve();author=a.author.resolve();out=a.out.resolve();out.mkdir(parents=True);bake=out/'SEAT_RELEASE.json'
    build(project,author,bake);frames=[1,22,36,60];folder=out/'SEAT_RELEASE';folder.mkdir();env=dict(os.environ,MASTER_R01_ROOT=str(project))
    files=[bake,*source.glob('*.py')];hashes={str(f):quality.sha(f) for f in files}
    with (out/'blender.log').open('w') as log:
        subprocess.run(['blender','-b','-t','3','--factory-startup','--python-exit-code','1','--python',str(source/'render_master.py'),'--','--author-root',str(author),'--proof','story','--bake',str(bake),'--outdir',str(folder),'--res','360x640','--samples','8','--quality','preview','--frame-list',','.join(map(str,frames))],check=True,env=env,stdout=log,stderr=subprocess.STDOUT)
    if any(quality.sha(f)!=h for f,h in hashes.items()):raise RuntimeError('Inputs modified during test')
    report=quality.verify(bake,folder,frames,source/'master_adapter.py');report['limits']='Seat pose and single prop release; mesh support/contact and collision not measured';M.write(out/'REPORT.json',report)
if __name__=='__main__':main()
