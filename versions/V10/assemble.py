"""Reconstruct the original V10 archive without network access."""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

root = Path(__file__).resolve().parent
target = root / "Video-Art-Direction-Portable-Kit-V10.zip"
data = b"".join((root / "parts" / f"kit.{i:03d}").read_bytes() for i in range(25))
if sha256(data).hexdigest() != "2cb64f896bfc480ca871476a6da8a189cb5a5d6135d4b146f0f36b089de0c0eb":
    raise SystemExit("Archive mismatch. Download the complete branch again.")
with ZipFile(BytesIO(data)) as archive:
    if archive.testzip() is not None:
        raise SystemExit("Archive integrity check failed.")
if target.exists():
    if target.read_bytes() != data:
        raise SystemExit("Move the existing ZIP aside first.")
else:
    with target.open("xb") as out:
        out.write(data)
print("Verified", target.name)
