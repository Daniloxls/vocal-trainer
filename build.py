"""Builds dist/vocal-pitch-trainer.html (one self-contained file) from src/ and assets/.
Also copies it to index.html at the root, which is what GitHub Pages serves."""
import pathlib
root=pathlib.Path(__file__).parent
tpl=(root/'src/trainer.template.html').read_text(encoding='utf8')
core='\n'.join((root/f).read_text(encoding='utf8').strip('\n') for f in ('src/core.js','src/musicxml.js'))
piano=(root/'assets/piano.json').read_text(encoding='utf8')
assert '// __CORE__' in tpl and '/*__PIANO__*/[]' in tpl
out=tpl.replace('// __CORE__',core).replace('/*__PIANO__*/[]',piano)
dst=root/'dist/vocal-pitch-trainer.html'
dst.parent.mkdir(exist_ok=True)
dst.write_text(out,encoding='utf8')
print(f'{dst} ({len(out)//1024} KB)')
(root/'index.html').write_text(out,encoding='utf8')
print(root/'index.html')
