import sys,json,numpy as np
from scipy.io import wavfile
d=sys.argv[1]
js=json.load(open(d+'/piano.json'));out=[];keys=list(range(33,97,3))
for k,o in zip(keys,js):
    sr,y=wavfile.read(f'{d}/k{k}.wav');y=y.astype(np.float64)/32768
    seg=y[int(.3*sr):int(1.5*sr)]*np.hanning(int(1.5*sr)-int(.3*sr))
    N=1<<20;S=np.abs(np.fft.rfft(seg,N));fr=np.fft.rfftfreq(N,1/sr)
    nom=440*2**((o['m']-69)/12);ests=[];ws=[]
    for n in (1,2,3):
        lo,hi=n*nom*2**(-0.5/12),n*nom*2**(0.5/12)
        if hi>sr/2*0.9: continue
        m=(fr>=lo)&(fr<=hi);i=np.argmax(S[m]);f=fr[m][i];a=S[m][i]
        ests.append(f/n);ws.append(a)
    # keep partials whose magnitude is at least 15% of the strongest
    ws=np.array(ws);ests=np.array(ests);keep=ws>=0.15*ws.max()
    f0=np.average(ests[keep],weights=ws[keep])
    m=69+12*np.log2(f0/440)
    print(k,'label',round(o['m'],3),'measured',round(m,3),'diff cents',round((m-o['m'])*100,1),'| per-partial cents',[round(1200*np.log2(e/nom),1) for e in ests])
    o['m']=round(float(m),3)
json.dump(js,open(d+'/piano_tuned.json','w'))
