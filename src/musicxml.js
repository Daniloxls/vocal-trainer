/* ---------- MusicXML (.musicxml / .xml / .mxl) ---------- */
function parseXml(src){
  const ent={lt:'<',gt:'>',amp:'&',quot:'"',apos:"'"};
  const dec=s=>s.replace(/&(#x[0-9a-f]+|#\d+|\w+);/gi,(m,e)=>e[0]==='#'?String.fromCodePoint(e[1]==='x'||e[1]==='X'?parseInt(e.slice(2),16):+e.slice(1)):(ent[e]!==undefined?ent[e]:m));
  const root={name:'#root',attrs:{},kids:[],text:''};const st=[root];
  const re=/<!--[\s\S]*?-->|<!\[CDATA\[([\s\S]*?)\]\]>|<\?[\s\S]*?\?>|<!DOCTYPE[^>]*>|<(\/?)([\w:.-]+)((?:\s+[\w:.-]+\s*=\s*(?:"[^"]*"|'[^']*'))*)\s*(\/?)>|([^<]+)/g;
  let m;
  while((m=re.exec(src))){
    const top=st[st.length-1];
    if(m[1]!==undefined){top.text+=m[1];continue;}
    if(m[6]!==undefined){top.text+=dec(m[6]);continue;}
    if(m[3]===undefined)continue;
    if(m[2]){if(st.length>1)st.pop();continue;}
    const el={name:m[3],attrs:{},kids:[],text:''};
    m[4].replace(/([\w:.-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')/g,(x,k,a,b)=>{el.attrs[k]=dec(a!==undefined?a:b);return x;});
    top.kids.push(el);
    if(!m[5])st.push(el);
  }
  return root;
}
function xmlKid(el,name){for(const k of el.kids)if(k.name===name)return k;return null;}
function xmlKids(el,name){return el.kids.filter(k=>k.name===name);}
function xmlNum(el,name,def){const k=xmlKid(el,name);if(!k)return def;const v=parseFloat(k.text);return isNaN(v)?def:v;}
const STEP_SEMI={C:0,D:2,E:4,F:5,G:7,A:9,B:11};
function parseMusicXml(text){
  const doc=parseXml(text.replace(/^﻿/,''));
  const sc=xmlKid(doc,'score-partwise');
  if(!sc)throw new Error(xmlKid(doc,'score-timewise')?'MusicXML "timewise" is not supported; export as "partwise".':'This does not look like a MusicXML file.');
  const partNames={};
  const pl=xmlKid(sc,'part-list');
  if(pl)for(const sp of xmlKids(pl,'score-part')){const n=xmlKid(sp,'part-name');partNames[sp.attrs.id]=n?n.text.trim():'';}
  const title=(()=>{const w=xmlKid(sc,'work'),wt=w&&xmlKid(w,'work-title');if(wt&&wt.text.trim())return wt.text.trim();const mt=xmlKid(sc,'movement-title');return mt?mt.text.trim():'';})();
  const parts=xmlKids(sc,'part');
  /* pass 1: notes in quarter-note positions, plus tempo changes (q = quarters) */
  const tempos=[{q:0,bpm:120}];const raw=[];
  parts.forEach((part,pi)=>{
    let div=1,pos=0;const open={};
    for(const meas of xmlKids(part,'measure')){
      const mStart=pos;let maxPos=pos;let lastStart=pos;
      for(const el of meas.kids){
        if(el.name==='attributes'){const d=xmlNum(el,'divisions',0);if(d>0)div=d;}
        else if(el.name==='direction'||el.name==='sound'){
          const snd=el.name==='sound'?el:xmlKid(el,'sound');
          const bpm=snd&&parseFloat(snd.attrs.tempo);
          if(bpm>0&&pi===0)tempos.push({q:pos,bpm});
        }
        else if(el.name==='backup'){pos-=xmlNum(el,'duration',0)/div;}
        else if(el.name==='forward'){pos+=xmlNum(el,'duration',0)/div;maxPos=Math.max(maxPos,pos);}
        else if(el.name==='note'){
          const dur=xmlNum(el,'duration',0)/div;
          const chord=!!xmlKid(el,'chord'),grace=!!xmlKid(el,'grace');
          const start=chord?lastStart:pos;
          if(!chord)lastStart=pos;
          if(!grace&&!chord)pos+=dur;
          maxPos=Math.max(maxPos,pos);
          if(grace||xmlKid(el,'rest'))continue;
          const pit=xmlKid(el,'pitch');if(!pit)continue;
          const step=(xmlKid(pit,'step')||{text:'C'}).text.trim();
          const midi=12*(xmlNum(pit,'octave',4)+1)+(STEP_SEMI[step]||0)+Math.round(xmlNum(pit,'alter',0));
          const voice=((xmlKid(el,'voice')||{text:'1'}).text.trim())||'1';
          const staff=((xmlKid(el,'staff')||{text:'1'}).text.trim())||'1';
          const vk=pi+':'+staff+':'+voice;
          const ties=xmlKids(el,'tie').map(x=>x.attrs.type);
          const tieStop=ties.includes('stop'),tieStart=ties.includes('start');
          const ok=vk+':'+midi;
          if(tieStop&&open[ok]){open[ok].q1=start+dur;if(!tieStart)delete open[ok];continue;}
          let lyric='';
          const ly=xmlKids(el,'lyric').find(l=>!l.attrs.number||l.attrs.number==='1')||xmlKid(el,'lyric');
          if(ly){
            const tx=xmlKids(ly,'text').map(x=>x.text).join('');
            const sy=(xmlKid(ly,'syllabic')||{text:''}).text.trim();
            lyric=tx+((sy==='begin'||sy==='middle')&&tx?'-':'');
          }
          const n={pi,vk,midi,q0:start,q1:start+dur,lyric,vel:90};
          raw.push(n);if(tieStart)open[ok]=n;
        }
      }
      pos=Math.max(maxPos,mStart);
    }
  });
  tempos.sort((a,b)=>a.q-b.q);
  const tm=[{q:0,sec:0,bpm:120}];
  for(const t of tempos){const l=tm[tm.length-1];if(t.q===l.q){l.bpm=t.bpm;continue;}tm.push({q:t.q,sec:l.sec+(t.q-l.q)*60/l.bpm,bpm:t.bpm});}
  const q2s=q=>{let lo=0,hi=tm.length-1;while(lo<hi){const m=(lo+hi+1)>>1;if(tm[m].q<=q)lo=m;else hi=m-1;}const s=tm[lo];return s.sec+(q-s.q)*60/s.bpm;};
  const byKey=new Map();
  raw.forEach(n=>{if(!byKey.has(n.vk))byKey.set(n.vk,{vk:n.vk,pi:n.pi,notes:[]});byKey.get(n.vk).notes.push(n);});
  const perPart={};for(const g of byKey.values())perPart[g.pi]=(perPart[g.pi]||0)+1;
  const groups=[];let duration=0;
  for(const g of byKey.values()){
    const base=partNames[parts[g.pi].attrs.id]||'';
    const sub=g.vk.split(':');
    const name=(base||'Part '+(g.pi+1))+(perPart[g.pi]>1?' ('+sub[1]+'.'+sub[2]+')':'');
    const notes=g.notes.map(n=>({t0:q2s(n.q0),t1:q2s(n.q1),midi:n.midi,vel:n.vel,lyric:n.lyric}));
    notes.sort((a,b)=>a.t0-b.t0||b.midi-a.midi);
    let ov=0;for(let i=0;i+1<notes.length;i++)if(notes[i+1].t0<notes[i].t1-0.03)ov++;
    for(const n of notes)duration=Math.max(duration,n.t1);
    groups.push({key:g.vk,track:g.pi,ch:0,name,notes,isDrum:false,prog:-1,mono:notes.length?1-ov/notes.length:0,hasLyrics:notes.some(n=>n.lyric)});
  }
  groups.sort((a,b)=>a.track-b.track||(a.key<b.key?-1:1));
  return {format:'musicxml',title,groups,duration};
}
async function unzipRead(buf,pick){
  const u8=new Uint8Array(buf),dv=new DataView(buf);
  let e=u8.length-22;while(e>=0&&dv.getUint32(e,true)!==0x06054b50)e--;
  if(e<0)throw new Error('This does not look like a MusicXML file.');
  const n=dv.getUint16(e+10,true);let p=dv.getUint32(e+16,true);
  const ents=[];
  for(let i=0;i<n;i++){
    if(dv.getUint32(p,true)!==0x02014b50)break;
    const method=dv.getUint16(p+10,true),csize=dv.getUint32(p+20,true),nl=dv.getUint16(p+28,true),xl=dv.getUint16(p+30,true),cl=dv.getUint16(p+32,true),off=dv.getUint32(p+42,true);
    ents.push({name:new TextDecoder().decode(u8.subarray(p+46,p+46+nl)),method,csize,off});
    p+=46+nl+xl+cl;
  }
  const read=async en=>{
    const lo=en.off,nl=dv.getUint16(lo+26,true),xl=dv.getUint16(lo+28,true),d0=lo+30+nl+xl;
    const data=u8.subarray(d0,d0+en.csize);
    if(en.method===0)return new TextDecoder().decode(data);
    if(en.method!==8)throw new Error('Unsupported zip compression.');
    const ds=new DecompressionStream('deflate-raw');
    const w=ds.writable.getWriter();w.write(data);w.close();
    return new TextDecoder().decode(await new Response(ds.readable).arrayBuffer());
  };
  return pick(ents,read);
}
async function readMxl(buf){
  return unzipRead(buf,async(ents,read)=>{
    let path=null;
    const c=ents.find(x=>x.name==='META-INF/container.xml');
    if(c){const r=xmlKid(parseXml(await read(c)),'container');const rf=r&&xmlKid(r,'rootfiles');const f=rf&&xmlKid(rf,'rootfile');if(f)path=f.attrs['full-path'];}
    const en=ents.find(x=>x.name===path)||ents.find(x=>/\.(xml|musicxml)$/i.test(x.name)&&!/^META-INF\//.test(x.name));
    if(!en)throw new Error('This does not look like a MusicXML file.');
    return read(en);
  });
}
