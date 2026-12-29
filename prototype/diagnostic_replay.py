"""Replay the trusted synthetic review bundle in the pinned environment."""

from pathlib import Path
import json, hashlib, sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prototype import diagnostics as g, model as m

folder = Path(sys.argv[1])
payload = (folder / "diagnostics.json").read_bytes()
r = json.loads(payload)
ref = (folder / "reference.zip").read_bytes()
measured = (folder / "measured.zip").read_bytes() if r["measured_sha256"] else None
if (
    m.canonical(
        g.report(ref, measured, r["tolerance"], r["small_mean_pct"], r["high_ratio"])
    )
    != payload
):
    raise ValueError("Diagnostic replay mismatch")
print("Diagnostic JSON regenerated exactly", r["version"])
if "--fixture" in sys.argv:
    for blob, expected in [
        (ref, "1fc0e3d2653ec802a6b50162931cc99cf38cd996bdef61917a6a9cf7f5c702ee"),
        (measured, "b3b619df227f59caaaf3ec8e921c3dda7014ee887da98d7311b72ce01513464b"),
    ]:
        if hashlib.sha256(blob).hexdigest() != expected:
            raise ValueError("Original v2 default ZIP changed")
    print("Both fixture ZIPs match the original v2 review archive")
