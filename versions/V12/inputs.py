"""Reuse the repository's published V11 production inputs without copying any film."""
from zipfile import ZipFile
from pathlib import Path
import hashlib
here=Path(__file__).resolve().parent
with ZipFile(here.parent/'V11/VideoStar-V11.zip') as z:
 for line in (here/'inputs.sha256').read_text().splitlines():
  digest,name=line.split('  ',1)
  target=here/name
  data=z.read('V11/'+name)
  if hashlib.sha256(data).hexdigest()!=digest:raise ValueError(name)
  if target.exists() and target.read_bytes()!=data:raise FileExistsError(target)
  target.parent.mkdir(exist_ok=True,parents=True)
  if not target.exists():target.write_bytes(data)
