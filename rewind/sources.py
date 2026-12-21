import pathlib,subprocess,hashlib,json
def download(url,path):
    subprocess.run(['curl','-fsSL','--max-time','120','--retry','2',url,'-o',path],check=True)
    print(path,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
def voice():
    url='https://huggingface.co/rhasspy/piper-voices/resolve/496a42ec36e99a5b544de784a102fbbb35b9967d/vi/vi_VN/vais1000/medium/vi_VN-vais1000-medium.onnx'
    for ext in ['.json','']:download(url+ext,pathlib.Path('voice.onnx'+ext))
if __name__=='__main__':voice()
