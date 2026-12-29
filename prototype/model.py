"""Reference-only space construction and independent measured evaluation."""

import csv, io, json, hashlib, re, zipfile
from fractions import Fraction as F
from math import sqrt, isfinite
import numpy as np
import ds_core as d

require = d.require
VERSION = "2-prototype.1"
NOTES = """Synthetic, non-confidential use only. No product quality or acceptance judgment.
Independently close rows to 100%, then equally average normalized reference rows.
S/R = 50 / Front percent (blank when zero). Similarity = sum of matched minima in percent.
RT and boundary use binary64. Front if reference apex RT < boundary. Ties go to Tail. Full peaks only.
Observed reference points include themselves in their baseline. Finite observed ranges
and conditional draws are not confidence intervals or population maxima.
SD uses n-1. SD/RSD undefined at n=1 and RSD undefined at zero mean.
Space 1 uses observed rows. Spaces 2 and 3 apply conditional changes to the mean.
Factors close A*(1+t*slope). Tilt slopes run from -1 to 1 in ID order.
Target interpolates toward a closed target. Transfer adds signed t*pp exactly.
Enabled noise uses six whole reference rows per theory with replacement in CSV order
(PCG64). Multiply theory by row/mean, then close. Zero mean requires zero theory.
A zero entry in a selected row stays zero. No retry on incompatible support.
Ratios assume transferable relative variation. Closure changes covariance.
Equal indices can hide distinct profiles. Minimum overlap saturates: against four
equal peaks, zero P1 and all others above 25% give 75% for many distributions.
Inspect individual peaks. A merged ID loses individual detail. No cross-boundary pools.
Raw decimals and integer ratios use exact rational closure, means and changes.
Scores and output areas are binary64. Display RT, width and spacing never split area.
Numeric zero is a reported value. 'removed' is a confirmed absence. Missing is invalid."""


def rows(text):
    require(0 < len(text) <= 150000, "Supply a CSV up to 150000 characters.")
    try:
        data = [
            [v.strip() for v in row]
            for row in csv.reader(io.StringIO(text), strict=True)
        ]
    except csv.Error:
        raise d.InputError("Check CSV quotation marks.") from None
    require(data and all(data), "Remove empty rows.")
    return data


def valid(name):
    return re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", name)


def num(v):
    if len(v) > 2048:
        require(
            re.fullmatch(r"[+-]?[0-9]{1,2108}/[0-9]{1,2108}", v)
            and int(v.split("/")[1]),
            "Invalid long fraction.",
        )
        x = F(v)
    else:
        x = d.number(v)
    require(
        x.denominator.bit_length() <= 7000 and x.numerator.bit_length() <= 7000,
        "Unsupported precision.",
    )
    return x


def close(r):
    s = sum(r)
    require(s > 0 and min(r) >= 0, "Areas must be nonnegative with positive total.")
    return tuple(x * 100 / s for x in r)


def profiles(text, ids, measured=False):
    header, *data = rows(text)
    require(
        len(header) == len(ids) + 1
        and header[0] == "Name"
        and set(header[1:]) == set(ids),
        "Use Name and every reference ID exactly once.",
    )
    require(1 <= len(data) <= 100, "Supply 1–100 complete rows.")
    result = {}
    for i, row in enumerate(data, 2):
        name = row[0]
        require(
            len(row) == len(header) and valid(name) and name not in result,
            f"Row {i}: check unique name and column count.",
        )
        values = []
        for k in ids:
            v = row[header.index(k)]
            try:
                x = F(0) if measured and v == "removed" else num(v)
                require(x >= 0, "Negative area.")
            except (ValueError, OverflowError):
                raise d.InputError(
                    f"Row {i}, {k}: enter known nonnegative area. Blank or unknown is not zero."
                ) from None
            values.append(x)
        result[name] = close(values)
        d.as_percent_float(result[name])
    return result


def design(text):
    table = rows(text)
    require(2 <= len(table) <= 64, "Supply 2–64 reference peaks.")
    peaks = {}
    used = set()
    for i, row in enumerate(table, 1):
        require(
            len(row) in (3, 4),
            f"Peak {i}: use ID, RT, width and optional constituents.",
        )
        k, r, w = row[:3]
        require(
            valid(k) and k not in peaks and k not in FIELDS + ["Name", "series"],
            f"Peak {i}: unique non-reserved ID required.",
        )
        rt, width = float(r), float(w)
        require(
            -1000 <= rt <= 1000 and 0.001 <= width <= 100,
            "Use RT ±1000 and width 0.001–100.",
        )
        parts = {}
        if len(row) == 4:
            for token in row[3].split("|"):
                member, t = token.split("@")
                require(
                    valid(member) and member not in parts and -1000 <= float(t) <= 1000,
                    "Check constituent IDs and apex RT.",
                )
                parts[member] = float(t)
            require(len(parts) > 1, "List at least two constituents for a pool.")
        else:
            parts[k] = rt
        require(not used.intersection(parts), "Do not reuse a constituent ID.")
        used.update(parts)
        peaks[k] = (rt, width, parts)
    require(
        all(len(p) == 1 or k not in used for k, (_, _, p) in peaks.items()),
        "Use a separate ID for a pool.",
    )
    return peaks


def partition(peaks, cut):
    require(isfinite(cut) and -1000 <= cut <= 1000, "Boundary outside supported range.")
    front = []
    for k, (rt, _, parts) in peaks.items():
        require(
            all((t < cut) == (rt < cut) for t in parts.values()),
            f"{k}: pool spans boundary or conflicts with apex. Resolve peaks or move the boundary.",
        )
        front.append(int(rt < cut))
    return front


def baseline(ref):
    mean = tuple(sum(col) / len(ref) for col in zip(*ref.values()))
    require(
        all(
            max(x.numerator.bit_length(), x.denominator.bit_length()) < 7000
            for x in mean
        ),
        "Exact mean too complex. Reduce input precision.",
    )
    return mean


def stats(ref):
    result = []
    for col, m in zip(zip(*ref.values()), baseline(ref)):
        sd = rsd = None
        if len(col) > 1:
            scale = max(abs(x - m) for x in col)
            sd = (
                0.0
                if not scale
                else float(scale)
                * sqrt(float(sum(((x - m) / scale) ** 2 for x in col) / (len(col) - 1)))
            )
            require(not scale or sd > 0, "SD below supported precision.")
            if m:
                rsd = sd / float(m) * 100
        result.append(
            dict(
                mean=float(m),
                SD=sd,
                RSD=rsd,
                minimum=float(min(col)),
                maximum=float(max(col)),
            )
        )
    return result


FIELDS = ["space", "kind", "name", "amplitude", "draw", "source", "SR", "Similarity"]


def point(mean, front, x, space, kind, name, t="", draw=0, source=""):
    a = d.as_percent_float(x)
    sr, sim = d.scores(d.as_percent_float(mean), a, front)
    return [
        space,
        kind,
        name,
        str(t),
        draw,
        source,
        None if np.isnan(sr) else float(sr),
        float(sim),
        *map(float, a),
    ]


def theories(c, ids, m):
    start, end, step = map(num, c["sweep"].split(","))
    steps = d.transfer_steps(start, end, step)
    table = rows(c["vectors"])
    require(
        len(table) == len(ids)
        and all(len(row) == 4 for row in table)
        and {r[0] for r in table} == set(ids),
        "Supply each ID once with process, depletion and signed transfer columns.",
    )
    vec = {row[0]: list(map(num, row[1:])) for row in table}
    proc, loss, move = zip(*(vec[k] for k in ids))
    require(sum(move) == 0, "Transfers must balance exactly.")
    mode = c["process"]
    require(mode in ("tilt", "local", "target"), "Choose a process model.")
    if mode == "tilt":
        proc = [F(2 * i, len(ids) - 1) - 1 for i in range(len(ids))]
    if mode == "target":
        proc = close(proc)
    for space, kind, v in [
        (2, mode, proc),
        (3, "depletion", loss),
        (3, "transfer", move),
    ]:
        for t in steps:
            if kind == "transfer":
                x = tuple(a + t * b for a, b in zip(m, v))
                require(min(x) >= 0, "Transfer exceeds available area.")
            elif kind == "target":
                require(0 <= t <= 1, "Target amplitudes must be in [0,1].")
                x = tuple(a * (1 - t) + b * t for a, b in zip(m, v))
            else:
                require(
                    all(1 + t * b >= 0 for b in v), "Negative factor. Reduce amplitude."
                )
                x = close([a * (1 + t * b) for a, b in zip(m, v)])
            yield space, kind, t, x


def canonical(obj):
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def bundle(manifest, points, ids):
    buf = io.BytesIO()
    f = io.StringIO()
    writer = csv.writer(f)
    writer.writerow(FIELDS + list(ids))
    writer.writerows(points)
    with zipfile.ZipFile(buf, "w") as z:
        for name, payload in [
            ("manifest.json", canonical(manifest)),
            ("points.csv", f.getvalue().encode()),
            ("README.txt", NOTES.encode()),
        ]:
            z.writestr(
                zipfile.ZipInfo(name), payload, compress_type=zipfile.ZIP_DEFLATED
            )
    return buf.getvalue()


def build(c):
    peaks = design(c["peaks"])
    ids = list(peaks)
    require(
        c["confirmed"] or all(len(p) == 1 for _, _, p in peaks.values()),
        "Confirm common pooled identities.",
    )
    front = partition(peaks, c["cut"])
    ref = profiles(c["reference"], ids)
    m = baseline(ref)
    observed = list(ref.values())
    pts = [point(m, front, m, 1, "mean", "Reference")]
    for i, (name, x) in enumerate(ref.items(), 1):
        pts.append(point(m, front, x, 1, "observed", name, source=i))
    n = 6 if c["noise"] and len(ref) > 1 else 0
    rng = np.random.Generator(np.random.PCG64(c["seed"]))
    for space, kind, t, x in theories(c, ids, m):
        pts.append(point(m, front, x, space, kind, "Theory", t))
        if n:
            require(
                all(a or not v for a, v in zip(m, x)),
                "No observed support for a new peak. Disable draws or supply reference coverage.",
            )
            for j, index in enumerate(rng.integers(len(ref), size=n), 1):
                z = [v * r / a if a else F(0) for v, r, a in zip(x, observed[index], m)]
                require(
                    any(z),
                    f"{kind} at {t}, draw {j}: reference row {index+1} has incompatible support. No redraw. Disable draws or revise inputs.",
                )
                pts.append(
                    point(m, front, close(z), space, kind, "Draw", t, j, int(index) + 1)
                )
    manifest = dict(
        version=VERSION,
        inputs=c,
        ids=ids,
        front=front,
        mean_exact=list(map(str, m)),
        n=len(ref),
        statistics=stats(ref),
        draws=n,
        assumptions=NOTES,
        numpy=np.__version__,
        rng="PCG64",
    )
    manifest["revision"] = hashlib.sha256(canonical([manifest, pts])).hexdigest()
    return bundle(manifest, pts, ids)


def unpack(blob):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        return json.loads(z.read("manifest.json")), z.read("points.csv")


def evaluate(blob, text, confirmed=False):
    meta, _ = unpack(blob)
    peaks = design(meta["inputs"]["peaks"])
    require(
        confirmed or all(len(p) == 1 for _, _, p in peaks.values()),
        "Confirm matching measured pools.",
    )
    ids = meta["ids"]
    mean = tuple(map(F, meta["mean_exact"]))
    pts = [
        point(mean, meta["front"], x, "M", "sample", name)
        for name, x in profiles(text, ids, True).items()
    ]
    return bundle(
        dict(
            revision=meta["revision"],
            version=VERSION,
            measured=text,
            confirmed=confirmed,
            ids=ids,
        ),
        pts,
        ids,
    )
