"""Reconstruct the Stage 13T15 archive from verified base64 segments."""
import base64
import hashlib
import json
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parent
manifest = json.loads((root / "archive_manifest.json").read_text(encoding="utf-8"))
digest = lambda b: hashlib.sha256(b).hexdigest()
payload = bytearray()
for item in manifest["parts"]:
    part = root / item["filename"]
    text = part.read_bytes()
    # Git checkouts on Windows may normalize line endings; strip only line separators.
    canonical = b"".join(text.splitlines()) + b"\n"
    if digest(canonical) != item["text_sha256"]:
        raise ValueError(f"Encoded segment checksum failed: {part.name}")
    data = base64.b64decode(canonical.strip(), validate=True)
    if len(data) != item["decoded_size_bytes"] or digest(data) != item["raw_sha256"]:
        raise ValueError(f"Decoded segment checksum failed: {part.name}")
    payload.extend(data)
if len(payload) != manifest["archive_size_bytes"] or digest(payload) != manifest["archive_sha256"]:
    raise ValueError("Final archive size or checksum mismatch")
output = root / manifest["archive_filename"]
if output.exists() and output.read_bytes() != payload:
    raise FileExistsError(f"Refusing to overwrite unrelated file {output}")
output.write_bytes(payload)
with zipfile.ZipFile(output) as z:
    bad = z.testzip()
    if bad is not None:
        raise ValueError(f"Archive integrity failed: {bad}")
    inner = json.loads(z.read("manifest_sha256.json"))
    expected = set(inner) | {"manifest_sha256.json"}
    actual = {n for n in z.namelist() if not n.endswith("/")}
    if expected != actual:
        raise ValueError("Archive manifest membership mismatch")
    for name, sha in inner.items():
        if digest(z.read(name)) != sha:
            raise ValueError(f"Internal checksum failed: {name}")
print(f"PASS: {output.name}, {len(payload):,} bytes, {len(inner)} internal file hashes")
print("SHA-256:", digest(payload))
