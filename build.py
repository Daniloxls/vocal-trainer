"""Builds dist/vocal-pitch-trainer.html (one self-contained file) from src/ and assets/.
Also copies it to index.html at the root, which is what GitHub Pages serves."""
import pathlib
root=pathlib.Path(__file__).parent
tpl=(root/'src/trainer.template.html').read_text(encoding='utf8')
core='\n'.join((root/f).read_text(encoding='utf8').strip('\n') for f in ('src/core.js','src/musicxml.js'))
piano=(root/'assets/piano.json').read_text(encoding='utf8')
inst=(root/'assets/instruments.json').read_text(encoding='utf8')
assert '// __CORE__' in tpl and '/*__PIANO__*/[]' in tpl and '/*__INST__*/{}' in tpl
out=tpl.replace('// __CORE__',core).replace('/*__PIANO__*/[]',piano).replace('/*__INST__*/{}',inst)
dst=root/'dist/vocal-pitch-trainer.html'
dst.parent.mkdir(exist_ok=True)
dst.write_text(out,encoding='utf8')
print(f'{dst} ({len(out)//1024} KB)')
(root/'index.html').write_text(out,encoding='utf8')
print(root/'index.html')

# PWA files for the hosted copy (GitHub Pages): the HTML itself stays self-contained.
import hashlib,json,shutil
ver=hashlib.sha1(out.encode('utf8')).hexdigest()[:10]
(root/'sw.js').write_text((root/'src/sw.template.js').read_text(encoding='utf8').replace('__VERSION__',ver),encoding='utf8')
shutil.copy(root/'src/manifest.webmanifest',root/'manifest.webmanifest')
for n in ('icon-192.png','icon-512.png'):shutil.copy(root/'assets'/n,root/n)
print('sw.js version',ver)
