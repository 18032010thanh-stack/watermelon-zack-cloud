import sys,pathlib,json,statistics,re
from PIL import Image,ImageDraw,ImageFont,ImageChops
out=pathlib.Path(sys.argv[1]);reports={m:json.loads((out/(m+"-report.json")).read_text()) for m in "ABC"}
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",20)
small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",16)
a=reports["A"];comparisons=[]
for m,r in reports.items():
    t=(out/(m+"-resource.txt")).read_text();rss=re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)",t);r["peak_rss_kib"]=int(rss.group(1)) if rss else None
    r["relative_warm_speedup"]=a["median_warm_seconds"]/r["median_warm_seconds"]
    r["render_time_saving_percent"]=(1-r["total_render_seconds"]/a["total_render_seconds"])*100
for i,fa in enumerate(a["frames"]):
    ref=Image.open(out/fa["image"]).convert("RGB");sheet=Image.new("RGB",(1500,945),(24,28,34));d=ImageDraw.Draw(sheet)
    for j,m in enumerate("ABC"):
        f=reports[m]["frames"][i];im=Image.open(out/f["image"]).convert("RGB")
        diff=ImageChops.difference(ref,im);hist=diff.histogram();mean=sum((k%256)*v for k,v in enumerate(hist))/(3*ref.width*ref.height)
        # Exact RGB difference is a screening measure, not an acceptance rule.
        comparisons.append({"mode":m,"frame":fa["name"],"mean_absolute_rgb_difference":mean})
        im.thumbnail((490,870));x=j*500+(500-im.width)//2;sheet.paste(im,(x,40))
        d.text((j*500+12,10),m+" | "+fa["name"],font=font,fill="white")
        d.text((j*500+12,912),f"{f['seconds']:.2f}s | mean RGB diff {mean:.2f}",font=small,fill="white")
    sheet.save(out/("compare-"+fa["name"]+".jpg"),quality=94)
result={"reports":reports,"comparisons":comparisons,"status":"HOLD_PENDING_VISUAL_QA","note":"One runner sequential fresh Blender processes; three J04 movement samples and one park frame. Region AABB trial, not true visibility culling. Peak RSS is process memory. No source deletion. Do not extrapolate to final footage without validation."}
(out/"RENDER_BENCHMARK.json").write_text(json.dumps(result,indent=2))
print(json.dumps({m:{k:r[k] for k in ("load_seconds","object_count","instance_triangles","peak_rss_kib","median_warm_seconds","total_render_seconds","render_time_saving_percent")} for m,r in reports.items()},indent=2))
