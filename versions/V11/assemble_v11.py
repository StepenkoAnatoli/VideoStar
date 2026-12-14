"""Assemble the portable V11 studio, including V10 comparison material, offline.

It changes into its own folder first, so it works from any directory. From the
repository root: python versions/V11/assemble_v11.py. Paths below are relative to this
folder; the V10 kit comes from ../V10. Archive names inside VideoStar-V11.zip are unchanged."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import os,subprocess,sys
root=Path(__file__).resolve().parent
os.chdir(root)
subprocess.run([sys.executable,'../V10/assemble.py'],check=True)
kit=Path('../V10/Video-Art-Direction-Portable-Kit-V10.zip')
movie=Path('case/Holdshort-V11.mp4')
data=b''.join(Path(f'parts/movie.{i:02d}').read_bytes() for i in range(9))
if sha256(data).hexdigest()!='662bec38b4db64640c76599db39e8b65716ee576ce0bf83561edcb70dcba2af6':raise SystemExit('Movie mismatch')
if movie.exists():
    if movie.read_bytes()!=data:raise SystemExit('Move previous film aside')
else:
    with movie.open('xb') as fp:fp.write(data)
for line in Path('V11SUMS').read_text().splitlines():
    digest,name=line.split('  ',1)
    if sha256(Path(name).read_bytes()).hexdigest()!=digest:raise SystemExit('Check failed for '+name)
target=Path('VideoStar-V11.zip')
tmp=Path('VideoStar-V11.partial')
with ZipFile(kit) as old,ZipFile('Production-V11.zip') as patch,ZipFile(tmp,'x',ZIP_DEFLATED,compresslevel=5) as out:
    for name in old.namelist():
        if name.startswith('video-art-direction/'):
            data=old.read(name)
            if name=='video-art-direction/SKILL.md':
                data=data.replace(b'# Direct the video',b'# Direct the video\n\nFor V11 threshold reveals and matched edits, read references/recognition.md. Run the first-view protocol in references/viewers.md. Keep editorial judgments separate from measured behavior.')
            out.writestr(name,data)
        if name.startswith('film/src/font/') or name=='film/case/voice.wav':
            out.writestr('V11/'+name[5:],old.read(name))
    for name in patch.namelist():out.writestr('V11/'+name,patch.read(name))
    for src,dst in [('field-guide','recognition'),('viewers','viewers')]:
        out.writestr('video-art-direction/references/'+dst+'.md',patch.read(src+'.md'))
    for name in ['Complete-V11.pdf','Studio-V11.pdf','START-V11.md','V11/quality.json','V11/source.json','V11/metrics.json','V11/loudness.txt','V11/measure.py','V11/case/F322.mp4','V11/case/F334.mp4','V11/case/F346.mp4','V11/case/Holdshort-V11.mp4']:
        out.write(name[4:] if name.startswith('V11/') else name,name)
    out.write(kit,'archive/V10.zip',compress_type=0)
with ZipFile(tmp) as bundle:
    if bundle.testzip() is not None:raise SystemExit('Damaged output')
if target.exists():
    if target.read_bytes()!=tmp.read_bytes():raise SystemExit('Move previous V11 zip and partial aside before rebuilding')
    tmp.unlink()
else:tmp.rename(target)
print('Verified',target)
