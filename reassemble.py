from pathlib import Path
import hashlib, zipfile
root = Path(__file__).resolve().parent
parts = [root / f"PI_RAC_reproducibility.zip.part{i:02d}" for i in range(1, 4)]
output = root / "PI_RAC_reproducibility.zip"
expected = "caa35f168c978cef70b360a6bb170b75ae8d460c663e219bc350115b533c2806"
if output.exists():
    raise SystemExit("Output already exists; move it before reconstructing.")
with output.open("xb") as f:
    for part in parts:
        f.write(part.read_bytes())
if hashlib.sha256(output.read_bytes()).hexdigest() != expected:
    raise SystemExit("SHA-256 mismatch; check downloaded parts.")
with zipfile.ZipFile(output) as z:
    if z.testzip() is not None:
        raise SystemExit("ZIP integrity check failed")
print("Reconstructed and verified:", output)
