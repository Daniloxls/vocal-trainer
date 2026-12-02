import sys,re,json,base64,subprocess,struct,wave
import numpy as np
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from sf2parse import *
src,outdir=sys.argv[1],sys.argv[2]
data,ch=parse(src)
shdr=recs(data,ch,'pdta/shdr','<20sIIIIIBbHH')
smpl_b,smpl_sz=ch['sdta/smpl']
pcm=np.frombuffer(data,dtype='<i2',count=smpl_sz//2,offset=smpl_b)
by={}
for s in shdr[:-1]:
    nm=s[0].split(b'\0')[0].decode();m=re.match(r'piano(\d+)v(\d+)',nm)
    by.setdefault(int(m.group(1)),[]).append((int(m.group(2)),s))
SR=44100;DUR=4.0;out=[]
for key in range(33,97,3):
    v,s=min(by[key],key=lambda x:abs(x[0]-112))
    x=pcm[s[1]:s[2]].astype(np.float32)/32768
    n=int(DUR*SR);x=x[:n]
    f=int(0.6*SR)
    if len(x)>f: x[-f:]*=np.linspace(1,0,f)**1.5
    r=np.sqrt(np.mean(x[:int(.4*SR)]**2))+1e-9
    g=10**(-22/20)/r;x=x*g
    pk=np.max(np.abs(x));
    if pk>0.9:x*=0.9/pk
    root=s[6]+s[7]/100.0
    wp=f'{outdir}/k{key}.wav'
    w=wave.open(wp,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes());w.close()
    mp=f'{outdir}/k{key}.mp3'
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',wp,'-ac','1','-ar','44100','-b:a','80k',mp],check=True)
    b=open(mp,'rb').read()
    out.append({'m':root,'v':v,'d':base64.b64encode(b).decode()})
    print(key,v,round(len(x)/SR,2),len(b),'rms-gain',round(20*np.log10(g),1),'dB')
json.dump(out,open(f'{outdir}/piano.json','w'))
print('total KB',sum(len(o['d']) for o in out)//1024)
