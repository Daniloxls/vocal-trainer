// <core>
function parseMidi(buf){
  const u8=new Uint8Array(buf), dv=new DataView(buf);
  let p=0;
  const tag=()=>{const s=String.fromCharCode(u8[p],u8[p+1],u8[p+2],u8[p+3]);p+=4;return s;};
  if(u8.length<14||tag()!=='MThd') throw new Error('This does not look like a MIDI file.');
  const hlen=dv.getUint32(p); p+=4;
  const format=dv.getUint16(p), ntrk=dv.getUint16(p+2), div=dv.getUint16(p+4);
  p+=hlen;
  const smpte=!!(div&0x8000);
  const tempos=[]; const names={}; const raw=[]; const progs={};
  for(let ti=0;ti<ntrk&&p+8<=u8.length;ti++){
    const t=tag(); const len=dv.getUint32(p); p+=4;
    const end=Math.min(p+len,u8.length);
    if(t!=='MTrk'){p=end;ti--;continue;}
    let tick=0,run=0;const open={};
    const readVLQ=()=>{let v=0,b;do{b=u8[p++];v=(v*128)+(b&0x7f);}while(b&0x80&&p<end);return v;};
    while(p<end){
      tick+=readVLQ();
      let st=u8[p];
      if(st<0x80){st=run;}else{p++;if(st<0xF0)run=st;}
      if(st===0xFF){
        const type=u8[p++];const l=readVLQ();
        if(type===0x51&&l===3){tempos.push({tick,us:(u8[p]<<16)|(u8[p+1]<<8)|u8[p+2]});}
        else if(type===0x03&&!names[ti]){let s='';for(let i=0;i<l;i++)s+=String.fromCharCode(u8[p+i]);names[ti]=s.trim();}
        p+=l;
        if(type===0x2F)break;
      }else if(st===0xF0||st===0xF7){const l=readVLQ();p+=l;}
      else{
        const hi=st&0xF0,ch=st&0x0F;
        if(hi===0xC0||hi===0xD0){if(hi===0xC0&&progs[ti+':'+ch]===undefined)progs[ti+':'+ch]=u8[p];p+=1;}
        else{
          const a=u8[p++],b=u8[p++];
          const k=ch+':'+a;
          if(hi===0x90&&b>0){(open[k]=open[k]||[]).push({tick,vel:b});}
          else if(hi===0x80||(hi===0x90&&b===0)){
            const s=open[k];
            if(s&&s.length){const o=s.shift();raw.push({ti,ch,midi:a,tick0:o.tick,tick1:tick,vel:o.vel});}
          }
        }
      }
    }
    for(const k in open){for(const o of open[k]){const [ch,m]=k.split(':').map(Number);raw.push({ti,ch,midi:m,tick0:o.tick,tick1:Math.max(tick,o.tick+1),vel:o.vel});}}
    p=end;
  }
  tempos.sort((a,b)=>a.tick-b.tick);
  const tm=[{tick:0,sec:0,us:500000}];
  for(const t of tempos){
    const last=tm[tm.length-1];
    if(t.tick===last.tick){last.us=t.us;continue;}
    tm.push({tick:t.tick,sec:last.sec+(t.tick-last.tick)*last.us/1e6/div,us:t.us});
  }
  let spt=0;
  if(smpte){const fps=256-(div>>8);spt=1/(fps*(div&0xff));}
  const t2s=(tick)=>{
    if(smpte)return tick*spt;
    let lo=0,hi=tm.length-1;
    while(lo<hi){const mid=(lo+hi+1)>>1;if(tm[mid].tick<=tick)lo=mid;else hi=mid-1;}
    const s=tm[lo];return s.sec+(tick-s.tick)*s.us/1e6/div;
  };
  const groups=new Map();
  for(const r of raw){
    const k=r.ti+':'+r.ch;
    if(!groups.has(k))groups.set(k,{key:k,track:r.ti,ch:r.ch,name:names[r.ti]||'',notes:[],isDrum:r.ch===9,prog:progs[k]===undefined?-1:progs[k]});
    groups.get(k).notes.push({t0:t2s(r.tick0),t1:t2s(r.tick1),midi:r.midi,vel:r.vel});
  }
  const out=[...groups.values()];
  let duration=0;
  for(const g of out){
    g.notes.sort((a,b)=>a.t0-b.t0||b.midi-a.midi);
    let ov=0;
    for(let i=0;i+1<g.notes.length;i++){if(g.notes[i+1].t0<g.notes[i].t1-0.03)ov++;}
    g.mono=g.notes.length?1-ov/g.notes.length:0;
    for(const n of g.notes)duration=Math.max(duration,n.t1);
  }
  return {format,groups:out,duration};
}
function monophonize(src){
  const a=src.map(n=>({t0:n.t0,t1:n.t1,midi:n.midi,lyric:n.lyric})).sort((x,y)=>x.t0-y.t0||y.midi-x.midi);
  const out=[];
  for(const n of a){
    const last=out[out.length-1];
    if(last&&Math.abs(n.t0-last.t0)<0.015)continue;
    if(last&&n.t0<last.t1)last.t1=n.t0;
    out.push(n);
  }
  return out.filter(n=>n.t1-n.t0>=0.04);
}
function pickDefault(groups){
  let best=-1,bi=0;
  groups.forEach((g,i)=>{
    if(g.isDrum||g.notes.length<4)return;
    const s=(/vocal|voice|vox|melod|sing|lead|solo|soprano|alto|tenor|bass|choir/i.test(g.name)?1000:0)+g.mono*100+Math.min(g.notes.length,300)/10;
    if(s>best){best=s;bi=i;}
  });
  return bi;
}
function noteAt(notes,t){
  let lo=0,hi=notes.length-1,r=-1;
  while(lo<=hi){const m=(lo+hi)>>1;if(notes[m].t0<=t){r=m;lo=m+1;}else hi=m-1;}
  return(r>=0&&t<notes[r].t1)?r:-1;
}
function foldSemi(d){return((d+6)%12+12)%12-6;}
function yin(buf,sr){
  const N=buf.length,W=N>>1;
  const maxTau=Math.min(W-1,Math.floor(sr/70)),minTau=Math.max(2,Math.floor(sr/1100));
  const d=new Float32Array(maxTau+1);
  for(let tau=1;tau<=maxTau;tau++){let s=0;for(let i=0;i<W;i++){const x=buf[i]-buf[i+tau];s+=x*x;}d[tau]=s;}
  const cm=new Float32Array(maxTau+1);cm[0]=1;let run=0;
  for(let tau=1;tau<=maxTau;tau++){run+=d[tau];cm[tau]=run>0?d[tau]*tau/run:1;}
  let tau=-1;
  for(let t=minTau;t<=maxTau;t++){
    if(cm[t]<0.15){while(t+1<=maxTau&&cm[t+1]<cm[t])t++;tau=t;break;}
  }
  if(tau<0){
    let m=minTau;for(let t=minTau;t<=maxTau;t++)if(cm[t]<cm[m])m=t;
    if(cm[m]<0.3)tau=m;else return null;
  }
  let b=tau;
  if(tau>1&&tau<maxTau){
    const s0=cm[tau-1],s1=cm[tau],s2=cm[tau+1],den=2*(s0-2*s1+s2);
    if(den!==0)b=tau+(s0-s2)/den;
  }
  return{freq:sr/b,conf:1-cm[tau]};
}
// </core>
