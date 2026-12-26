"""Replay only synthetic fixtures without importing the application."""

import csv, hashlib, io, json, math, sys
from fractions import Fraction as F
from pathlib import Path
from zipfile import ZipFile

directory = Path(sys.argv[1])
manifest = Path(__file__).with_name("r5.sha256")
files = {}
for line in manifest.read_text().splitlines():
    digest, name, key = line.split()
    files.setdefault(name, {})[key] = digest
for name, expected in files.items():
    with ZipFile(directory / name) as z:
        assert sorted(z.namelist()) == sorted(expected), name
        for key, digest in expected.items():
            payload = z.read(key)
            if key == "settings.json":
                baseline = json.loads(payload)
                for field in ["reference_replicates", "sample_replicates"]:
                    if field in baseline:
                        entry = baseline[field]
                        text = entry.pop("input_text_rows")
                        assert [[float(x) for x in row] for row in text] == entry[
                            "input_rows"
                        ]
                payload = json.dumps(baseline, indent=2).encode()
            assert hashlib.sha256(payload).hexdigest() == digest, (name, key)
        cfg = json.loads(z.read("settings.json"))
        rows = list(csv.DictReader(io.StringIO(z.read("results.csv").decode())))
    ids = cfg["ids"]
    raw = [F(r[1]) for r in cfg["inputs"]]
    ref = [100 * w / sum(raw) for w in raw]
    early = cfg["early"]
    assert len(set(r["Point"] for r in rows)) == len(rows)
    for row in rows:
        x = [F(row["Area_" + k]) for k in ids]
        assert min(x) >= 0 and abs(sum(x) - 100) < F(1, 10**10)
        overlap = 100 - sum(abs(a - b) for a, b in zip(ref, x, strict=True)) / 2
        assert abs(float(overlap) - float(row["Similarity %"])) < 1e-10
        subtotal = (
            sum(a * F(str(w)) for a, w in zip(x, early, strict=True)) if early else 0
        )
        if subtotal:
            assert math.isclose(float(row["S/R"]), float(50 / subtotal), rel_tol=1e-12)
        else:
            assert row["S/R"] == ""
    if "vector_input" in cfg:
        changes = list(map(F, cfg["vector_input"]))
        assert sum(changes) == 0 and ref == list(map(F, cfg["exact_reference_percent"]))
        theories = [r for r in rows if r["Series"] == "Theory"]
        for r, t in zip(theories, map(F, cfg["exact_amplitudes"]), strict=True):
            for k, x, v in zip(ids, ref, changes, strict=True):
                assert float(r["Area_" + k]) == float(x + t * v)
    print(
        name,
        len(rows),
        "rows, R5 CSV/README bytes and original settings verified, metric replay OK",
    )
