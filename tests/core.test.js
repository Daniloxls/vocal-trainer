// node tests/core.test.js : checks the MIDI parser against tests/fixtures/test.mid
const fs=require('fs'),vm=require('vm'),path=require('path');
const core=fs.readFileSync(path.join(__dirname,'../src/core.js'),'utf8');
const ctx={Math,Uint8Array,DataView,Float32Array,String,Error};vm.createContext(ctx);vm.runInContext(core,ctx);
const buf=fs.readFileSync(path.join(__dirname,'fixtures/test.mid'));
const ab=buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.length);
const p=vm.runInContext('parseMidi',ctx)(ab);
for(const g of p.groups)console.log(g.name,g.ch,g.notes.length,g.mono.toFixed(2),g.notes.map(n=>n.midi+'@'+n.t0.toFixed(2)+'-'+n.t1.toFixed(2)).join(' '));
