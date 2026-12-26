"""Pure calculations for synthetic profiles. Areas in percent, fractions in [0,1]."""

import itertools
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import numpy as np


class InputError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InputError(message)


def finite(x):
    x = np.asarray(x, float)
    require(np.isfinite(x).all(), "Complete all numeric fields with finite values.")
    return x


def close(x):
    """Normalize a raw vector once. Keep exact_percent for subsequent exact work."""
    if np.ndim(x) == 1:
        values = finite(x)
        if (
            (values >= 0).all()
            and values.sum() == 100
            and np.asarray(x).dtype.kind in "fiu"
        ):
            return values.copy()
        return as_percent_float(exact_percent(x))
    return float_close(x)


def float_close(x):
    """R4 floating closure for simulated measurements and metric calculations."""
    x = finite(x)
    total = x.sum(axis=-1, keepdims=True)
    require(
        (x >= 0).all() and (total > 0).all() and np.isfinite(total).all(),
        "Each profile needs nonnegative areas and a positive finite total.",
    )
    # Avoid changing a representable area by one ULP on repeated closure.
    return np.where(total == 100, x, x / total * 100)


def scores(ref, x, early):
    a, b = float_close(ref), float_close(x)
    overlap = np.minimum(a, b).sum()
    if early is None:
        return np.nan, overlap
    weights = finite(early)
    subtotal = b @ weights
    if subtotal == 0:
        require(
            not np.any((b > 0) & (weights > 0)),
            "Positive early area is outside the supported numeric range.",
        )
        return np.nan, overlap
    # Converting the scalar to Python float avoids NumPy overflow warnings.
    ratio = 50 / float(subtotal)
    require(
        np.isfinite(ratio),
        "S/R is outside the supported numeric range. The early area is positive. Check the input scale and allocation.",
    )
    return ratio, overlap


def partition(mode, manual, middle, merged):
    n = len(manual)
    if mode == "Manual":
        weights = finite(manual)
    elif mode == "Count halves":
        require(not merged, "Use manual fractions or DS assignment for merged peaks.")
        weights = (np.arange(n) < n // 2).astype(float)
        if n % 2:
            require(middle in ("Early", "Late"), "Assign the middle peak.")
            weights[n // 2] = float(middle == "Early")
    else:
        return None
    require(((weights >= 0) & (weights <= 1)).all(), "Early fractions must be 0 to 1.")
    return weights


def trace(x, rt, width, resolution):
    centers = finite(rt) * resolution
    w = finite(width)
    require((w > 0).all() and resolution > 0, "Use positive widths and resolution.")
    grid = np.unique(
        np.concatenate(
            [np.linspace(c - 9 * s, c + 9 * s, 361) for c, s in zip(centers, w)]
        )
    )
    # Overlapping grids introduce unequal quadrature weights. Preserve unit
    # area for each sampled Gaussian before adding its contribution.
    signal = np.zeros_like(grid)
    for a, c, s in zip(x, centers, w):
        density = np.exp(-0.5 * ((grid - c) / s) ** 2) / (s * np.sqrt(2 * np.pi))
        signal += a * density / np.trapezoid(density, grid)
    return grid, signal


def draw(x, rsd, n, rng):
    cv = finite(rsd) / 100
    require((cv >= 0).all() and (cv <= 1).all(), "Use target RSD from 0 to 100%.")
    sigma = np.sqrt(np.log1p(cv**2))
    return float_close(
        float_close(x) * rng.lognormal(-(sigma**2) / 2, sigma, (n, len(x)))
    )


def summary(rows):
    rows = np.asarray(rows)
    mean = rows.mean(0)
    sd = (
        rows.std(0, ddof=1)
        if len(rows) > 1
        else np.full_like(mean, np.nan, dtype=float)
    )
    return dict(
        mean=mean,
        SD=sd,
        RSD=np.divide(100 * sd, mean, out=np.full_like(sd, np.nan), where=mean != 0),
        minimum=rows.min(0),
        maximum=rows.max(0),
    )


def number(value):
    """Bound input size before constructing integers from decimal exponents."""
    if isinstance(value, Fraction):
        return value
    text = str(value).strip()
    # Decimal weights have at most 128 digits and exponent magnitude 400.
    # Aligning 64 of them needs <=930 digits, hence <2048 for a signed ratio.
    limit = 2048 if "/" in text else 128
    require(len(text) <= limit, f"Use at most {limit} characters per number.")
    try:
        if "/" in text:
            return Fraction(text)
        decimal = Decimal(text)
        require(
            decimal.is_finite() and abs(decimal.as_tuple().exponent) <= 400,
            "Use finite decimals with exponent between -400 and 400.",
        )
        return Fraction(decimal)
    except (InvalidOperation, ZeroDivisionError, ValueError):
        raise InputError(
            "Enter a finite decimal or integer fraction with nonzero denominator."
        ) from None


def exact_percent(raw):
    weights = tuple(map(number, raw))
    total = sum(weights)
    require(
        total > 0 and min(weights) >= 0,
        "Require nonnegative areas and a positive total.",
    )
    return tuple(100 * w / total for w in weights)


def as_percent_float(areas):
    require(all(x >= 0 for x in areas), "Transfer exceeds available area.")
    out = np.array(areas, dtype=float)
    require(
        all(x == 0 or f > 0 for x, f in zip(areas, out)),
        "Residual below floating-point range.",
    )
    return out


def transfer(percent, changes, t):
    require(
        len(percent) == len(changes) and sum(changes) == 0,
        "Transfer coefficients must sum to zero.",
    )
    step = number(t)
    return as_percent_float([x + step * k for x, k in zip(percent, changes)])


def perturb(ref, mode, v, t):
    if mode == "Transfer / compensate":
        # Numeric callers can supply already closed, representable percentages.
        # The UI uses exact_percent on the original text, before any float cast.
        if np.asarray(ref).dtype.kind in "fiu" and finite(ref).sum() == 100:
            percent = tuple(map(number, ref))
        else:
            percent = exact_percent(ref)
        return transfer(percent, tuple(map(number, v)), t)
    a = float_close(ref)
    v = finite(v)
    if mode == "Direct target":
        require(0 <= t <= 1, "Use 0 to 1 for interpolation.")
        return float_close((1 - t) * a + t * float_close(v))
    if mode == "Global tilt":
        v = np.linspace(-1, 1, len(a))
    factors = 1 + t * v
    require((factors >= 0).all(), "Negative factor. Reduce amplitude.")
    return float_close(a * factors)


def transfer_steps(start, end, step):
    start, end, step = map(number, (start, end, step))
    require(
        step > 0 and end >= start and (end - start) // step < 100,
        "Use increasing bounds, positive step and at most 100 scenarios.",
    )
    return [start + i * step for i in range(1 + (end - start) // step)]


def amplitudes(start, end, step):
    require(
        step > 0 and start <= end and (end - start) / step <= 99,
        "Use increasing bounds, positive step and at most 100 scenarios.",
    )
    return [
        round(start + i * step, 12)
        for i in range(int(np.floor((end - start) / step + 1e-10)) + 1)
    ]


def states(n):
    require(1 <= n <= 10, "Use 1 to 10 sites.")
    return ["".join(s) for s in itertools.product("RS", repeat=n)]


def chemistry(ref, p, delta, t, mapping, model):
    """Mapping rows in elution order: state, peak index, early fraction."""
    p = finite(p)
    q = p + t * finite(delta)
    require(
        ((p > 0) & (p < 1)).all() and ((q >= 0) & (q <= 1)).all(),
        "Initial Rp must be interior and shifted Rp in [0,1].",
    )
    names, ix, early = zip(*mapping)
    require(
        sorted(names) == states(len(p)) and set(ix) == set(range(len(ref))),
        "Map every DS exactly once and cover every peak.",
    )
    e = finite(early)
    require(((e >= 0) & (e <= 1)).all(), "Invalid DS early fractions.")
    bits = np.array([list(s) for s in names]) == "R"

    def mass(r):
        return np.prod(np.where(bits, r, 1 - r), axis=1)

    def pool(w):
        return np.bincount(ix, weights=w, minlength=len(ref))

    prior = mass(p)
    require((pool(prior) > 0).all(), "Initial site probabilities too extreme.")
    predicted = float_close(pool(prior))
    weights = pool(prior * e) / pool(prior)
    shifted = mass(q)
    if model != "Independent":
        # Conditional hypotheses scale DS masses within each observed peak.
        h = prior if model == "Prior split" else np.ones(len(ix))
        initial = float_close(ref)[list(ix)] * h / pool(h)[list(ix)]
        weights = pool(h * e) / pool(h)
        shifted = initial * shifted / prior
    return float_close(pool(shifted)), predicted, weights


def scenarios(profiles, enabled, rsd, seed, actual=None):
    rng = np.random.default_rng(seed)
    for i, x in enumerate(profiles):
        yield i, 0, x
        if enabled:
            if actual is None:
                rows = draw(x, rsd, 6, rng)
            else:
                mean = actual.mean(0)
                require(
                    np.all((mean > 0) | (x == 0)),
                    "Cannot infer variability for an unobserved peak.",
                )
                indices = rng.integers(len(actual), size=6)
                selected = actual[indices]
                compatible = np.any((selected > 0) & (np.asarray(x) > 0), axis=1)
                if not compatible.all():
                    first = int(np.flatnonzero(~compatible)[0])
                    raise InputError(
                        f"Scenario {i+1}, draw {first+1}: selected replicate row {indices[first]+1} "
                        "is incompatible with the theoretical profile. No peak is positive in both. "
                        "Check peak IDs and replicate coverage, or disable variation for theory only. "
                        "No replacement draw was made."
                    )
                rows = float_close(x * selected / np.where(mean, mean, 1))
            for j, row in enumerate(rows, 1):
                yield i, j, row
