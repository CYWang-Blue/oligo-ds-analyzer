"""Read-only diagnostics. No scenario draw or space construction."""

from fractions import Fraction as F
from hashlib import sha256
import math
import ds_core as d
from prototype import model as m
from prototype.interpretation import guide

VERSION = "diagnostics-1"
LIMITS = """Descriptive only. Normalization discards total signal and loading.
Equal-weight averaging assumes equal reliability. Replicates may be dependent.
Held-out similarity compares each row to the mean of the other closed rows.
S/R always uses that row's absolute Front area. No independent validation.
Distinct patterns count exact normalized vectors. Six draws reuse the same rows.
Point density is not a sampling distribution or confidence interval.
Zero may be structural or below detection. Small means can amplify ratios.
Flags are adjustable display aids only. No deletion, imputation or acceptance rule.
Relative noise transfer can fail for additive errors, detection limits or saturation.
Imposed pp are pre-closure differences from the reference mean. Closure pp are
post-closure minus pre-closure. Net pp sum both. Theory only, no chemical attribution.
Front iff reference apex RT < boundary. A pool split or conflict makes an interval
invalid. Values follow partition order. Null denotes invalid, zero Front or numeric
overflow as separately indexed. Ranges cover defined finite values only.
Measured RT drift is not modeled. A changed assignment requires rebuilding.
Sensitivity and leave-one-out results never enter the three spaces."""


def finite_change(value):
    result = float(value)
    d.require(
        not value or result != 0,
        "Nonzero diagnostic change below supported precision. Original spaces remain available.",
    )
    return result


def loo(ref, mean, front):
    n = len(ref)
    data = []
    for name, row in ref.items():
        sr, sim = d.scores(d.as_percent_float(mean), d.as_percent_float(row), front)
        other = None
        if n > 1:
            comparator = [(n * a - b) / (n - 1) for a, b in zip(mean, row)]
            other = finite_change(sum(map(min, row, comparator)))
        data.append(
            dict(
                name=name,
                SR=None if math.isnan(sr) else float(sr),
                mean_similarity=float(sim),
                loo_similarity=other,
            )
        )
    return data


def support(ids, ref, mean, small, high):
    for k, a, col in zip(ids, mean, zip(*ref.values())):
        ratio = max(col) / a if a else None
        flags = []
        if not a:
            flags.append("no support")
        elif min(col) == 0:
            flags.append("intermittent zero")
        if 0 < a <= F(str(small)):
            flags.append("small mean")
        if ratio is not None and ratio >= F(str(high)):
            flags.append("high ratio")
        yield dict(
            id=k,
            zeros=col.count(0),
            mean=float(a),
            max_ratio=None if ratio is None else float(ratio),
            flags=flags,
        )


def changes(c, ids, mean):
    vectors = {row[0]: tuple(map(m.num, row[1:])) for row in m.rows(c["vectors"])}
    for _, kind, t, closed in m.theories(c, ids, mean):
        for i, (k, a, x) in enumerate(zip(ids, mean, closed)):
            if kind in ("target", "transfer"):
                imposed = x - a
            else:
                slope = (
                    F(2 * i, len(ids) - 1) - 1
                    if kind == "tilt"
                    else vectors[k][1 if kind == "depletion" else 0]
                )
                imposed = a * t * slope
            net = x - a
            yield dict(
                kind=kind,
                t=str(t),
                id=k,
                imposed=finite_change(imposed),
                closure=finite_change(net - imposed),
                net=finite_change(net),
            )


def partitions(peaks, cut, tolerance):
    # A pooled ID is invalid on (first, last]. Include the group's own RT.
    low, high = cut - tolerance, cut + tolerance
    d.require(
        -1000 <= low <= cut <= high <= 1000,
        "Choose ±RT with both endpoints inside −1000 to 1000.",
    )
    bounds = {}
    for k, (rt, _, parts) in peaks.items():
        times = [rt, *parts.values()]
        bounds[k] = (min(times), max(times))
    events = sorted(
        {x for pair in bounds.values() for x in pair if low <= x < high} | {high}
    )
    left = low
    out = []
    for index, right in enumerate(events):
        invalid = [k for k, (a, b) in bounds.items() if a < right <= b]
        front = [k for k, (_, b) in bounds.items() if b < right]
        flips = [
            k for k in peaks if k not in invalid and (k in front) != (peaks[k][0] < cut)
        ]
        out.append(
            dict(
                left=left,
                right=right,
                left_closed=index == 0,
                front=front,
                flips=flips,
                invalid=invalid,
            )
        )
        left = right
    return out


def sensitivity(parts, ids, name, kind, row):
    values = []
    undefined = []
    overflow = []
    areas = d.as_percent_float(row)
    for i, p in enumerate(parts):
        sr = None
        if not p["invalid"]:
            mask = set(p["front"])
            if not any(x and k in mask for k, x in zip(ids, row)):
                undefined.append(i)
            else:
                try:
                    sr = float(d.scores(areas, areas, [int(k in mask) for k in ids])[0])
                except d.InputError:
                    overflow.append(i)
        values.append(sr)
    finite = [v for v in values if v is not None]
    return dict(
        kind=kind,
        name=name,
        min=min(finite, default=None),
        max=max(finite, default=None),
        undefined=len(undefined),
        zero_front_indices=undefined,
        overflow_indices=overflow,
        values=values,
    )


def report(reference, measured=None, tolerance=0.0, small=1e-6, high=2.0):
    d.require(
        all(math.isfinite(v) and v >= 0 for v in (tolerance, small, high)) and high > 0,
        "Check RT tolerance and flag thresholds.",
    )
    meta, _ = m.unpack(reference)
    c = meta["inputs"]
    ids = meta["ids"]
    ref = m.profiles(c["reference"], ids)
    mean = m.baseline(ref)
    parts = partitions(m.design(c["peaks"]), c["cut"], tolerance)
    ranges = [sensitivity(parts, ids, "Reference", "mean", mean)]
    if measured is not None:
        data, _ = m.unpack(measured)
        d.require(data["revision"] == meta["revision"], "Different frozen revision.")
        for name, row in m.profiles(data["measured"], ids, True).items():
            ranges.append(sensitivity(parts, ids, name, "sample", row))
    return dict(
        version=VERSION,
        model=meta["version"],
        revision=meta["revision"],
        reference_sha256=sha256(reference).hexdigest(),
        measured_sha256=sha256(measured).hexdigest() if measured is not None else None,
        cut=c["cut"],
        tolerance=tolerance,
        small_mean_pct=small,
        high_ratio=high,
        n=len(ref),
        distinct=len(set(ref.values())),
        notes=LIMITS,
        interpretation=guide(),
        loo=loo(ref, mean, meta["front"]),
        peaks=list(support(ids, ref, mean, small, high)),
        changes=list(changes(c, ids, mean)),
        partitions=parts,
        ranges=ranges,
    )
