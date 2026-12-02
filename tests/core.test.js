// node tests/core.test.js : checks the MIDI parser against tests/fixtures/test.mid
const fs=require('fs'),vm=require('vm'),path=require('path');
const core=fs.readFileSync(path.join(__dirname,'../src/core.js'),'utf8')+'\n'+fs.readFileSync(path.join(__dirname,'../src/musicxml.js'),'utf8');
const ctx={Math,Uint8Array,DataView,Float32Array,String,Error};vm.createContext(ctx);vm.runInContext(core,ctx);
const buf=fs.readFileSync(path.join(__dirname,'fixtures/test.mid'));
const ab=buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.length);
const p=vm.runInContext('parseMidi',ctx)(ab);
for(const g of p.groups)console.log(g.name,g.ch,g.notes.length,g.mono.toFixed(2),g.notes.map(n=>n.midi+'@'+n.t0.toFixed(2)+'-'+n.t1.toFixed(2)).join(' '));

// MusicXML: lyrics, ties, tempo changes, accidentals
const assert=require('assert');
const mctx={Math,Uint8Array,DataView,Float32Array,String,Error,TextDecoder,Response,DecompressionStream};vm.createContext(mctx);vm.runInContext(core,mctx);
const mx=vm.runInContext('parseMusicXml',mctx)(fs.readFileSync(path.join(__dirname,'fixtures/lyrics.musicxml'),'utf8'));
const mn=mx.groups[0].notes.map(n=>n.midi+'@'+n.t0.toFixed(2)+'-'+n.t1.toFixed(2)+(n.lyric?' "'+n.lyric+'"':''));
console.log(mx.title,'|',mx.groups[0].name,'|',mn.join(' '));
assert.strictEqual(mx.title,'Teste & Letra');
assert.strictEqual(JSON.stringify(mn),JSON.stringify(['60@0.00-0.50 "Ma-"','63@0.50-1.00 "ria"','64@1.50-2.00 "lá"','67@2.00-3.00 "sol"']));
console.log('musicxml ok');
