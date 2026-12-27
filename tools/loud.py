# loudness per 8 s window, to choose loop points
import subprocess,sys,re
for f in sys.argv[1:]:
    o=subprocess.run(['ffmpeg','-v','info','-i',f,'-af','ebur128=metadata=0','-f','null','-'],capture_output=True,text=True).stderr
    t={}
    for m in re.finditer(r't:\s*([\d.]+)\s.*?S:\s*(-?[\d.]+)',o): t.setdefault(int(float(m[1])//8),[]).append(float(m[2]))
    print(f.split('/')[-1], {k*8:round(sum(v)/len(v),1) for k,v in t.items()})
