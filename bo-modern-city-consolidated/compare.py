import json,pathlib,sys,re,statistics
from PIL import Image,ImageChops,ImageDraw,ImageFont
out=pathlib.Path(sys.argv[1]);a,b=[json.loads((out/(m+"-report.json")).read_text()) for m in ("A","O")]
assert [r["name"] for r in a["frames"]]==[r["name"] for r in b["frames"]]
diffs=[]
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",18)
for x,y in zip(a["frames"],b["frames"]):
    n=x["name"];i,j=[Image.open(out/(m+"_"+n+".png")).convert("RGB") for m in ("A","O")];h=ImageChops.difference(i,j).histogram();mae=sum((k%256)*v for k,v in enumerate(h))/(3*i.width*i.height)
    diffs.append({"frame":n,"mean_abs_rgb":mae,"A_seconds":x["seconds"],"O_seconds":y["seconds"]})
    if n in ("motion_001","motion_006","motion_012","park_day","park_night","junction_night","J03_street","P02_street"):
        sheet=Image.new("RGB",(980,900),(25,28,33));d=ImageDraw.Draw(sheet)
        sheet.paste(i,(5,35));sheet.paste(j,(495,35));d.text((8,8),"A — "+n,font=font,fill="white");d.text((498,8),"O — "+n+f" | RGB diff {mae:.3f}",font=font,fill="white");sheet.save(out/("compare-"+n+".jpg"),quality=94)
def metrics(m,r):
    s=(out/(m+"-rss.txt")).read_text();k=re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)",s)
    return {"load_seconds":r["load_seconds"],"peak_rss_kib":int(k.group(1)) if k else None,"motion_seconds":sum(x["seconds"] for x in r["frames"][:12]),"warm_motion_median_seconds":statistics.median(x["seconds"] for x in r["frames"][1:12])}
result={"A":metrics("A",a),"O":metrics("O",b),"frames":diffs,"status":"HOLD_VISUAL_REVIEW","limitations":"12fps 480x854 one-second consecutive camera-only test; no avatar motion or full night lighting design; RGB diff not sufficient to prove visual quality or continuity."}
(out/"CD_REGRESSION.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
