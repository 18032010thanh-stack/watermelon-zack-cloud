"""Vietnamese Edge TTS with native word-boundary timing.
Source stays private. No invented timestamps, no ASR fallback by default.
"""
import argparse,asyncio,hashlib,json,pathlib
from google_vi import norm,duration,match

async def synthesize(text,audio,voice,rate):
    import edge_tts
    marks=[]
    with audio.open("wb") as f:
        async for chunk in edge_tts.Communicate(text,voice,rate=rate,boundary="WordBoundary").stream():
            if chunk["type"]=="audio":f.write(chunk["data"])
            elif chunk["type"]=="WordBoundary":
                t=chunk["offset"]/10000000
                marks.append({"word":chunk["text"],"start":t,"end":t+chunk["duration"]/10000000})
    return marks

def main():
    p=argparse.ArgumentParser()
    p.add_argument("input",type=pathlib.Path);p.add_argument("output",type=pathlib.Path)
    p.add_argument("--voice",default="vi-VN-NamMinhNeural");p.add_argument("--rate",default="+20%")
    a=p.parse_args();src=a.input.read_bytes()
    lines=[l.strip() for l in src.decode("utf-8-sig").splitlines() if l.strip()]
    if not lines:raise ValueError("empty narration")
    a.output.mkdir(parents=True,exist_ok=True)
    audio=a.output/"narration.mp3";marks=asyncio.run(synthesize(" ".join(lines),audio,a.voice,a.rate))
    d=duration(audio)
    if d<=0 or not marks:raise RuntimeError("missing audio or native boundaries")
    meta={"provider":"Microsoft Edge online TTS via edge-tts","voice":a.voice,"rate":a.rate,"sha256_input":hashlib.sha256(src).hexdigest(),"sha256_audio":hashlib.sha256(audio.read_bytes()).hexdigest(),"duration_s":d,"line_count":len(lines),"status":"VOICE_GENERATED_UNREVIEWED"}
    report=match(lines,marks,d)
    for row in [report,*report["lines"]]:
        if row["status"]=="ASR_MATCHED_NEEDS_AUDIO_QA":row["status"]="PROVIDER_MATCHED_NEEDS_AUDIO_QA"
    report.update(source_sha256=meta["sha256_input"],method="Edge TTS WordBoundary exact normalized token match",provider_words=marks,unmatched_words=[x for x in report["words"] if x["start"] is None])
    for name,obj in [("voice.json",meta),("alignment.json",report)]:
        (a.output/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Edge TTS complete; duration %.3fs; boundary coverage %.2f%%"%(d,100*report["coverage"]))
if __name__=="__main__":main()
