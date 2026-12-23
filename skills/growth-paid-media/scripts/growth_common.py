"""Shared settings, file reading and statistics for the growth toolkit.

Standard library only. Edit the copy in shared/, then run ./sync-shared.sh.
"""
import csv
import json
import math
import os
from datetime import date
from statistics import NormalDist

SETTINGS_FILE = "growth-settings.json"

# Every value here is a rule of thumb, except where the comment says otherwise.
# To change one, put a growth-settings.json file in the folder you work in,
# for example {"pace_act": 0.15}.
DEFAULTS = {
    "alpha": 0.05,             # chance of a false win you accept (common convention)
    "power": 0.80,             # chance of catching a real effect (common convention)
    "min_weeks": 2,            # shortest A/B test, in whole weeks
    "max_weeks": 8,            # longest A/B test worth waiting for
    "srm_alpha": 0.001,        # split check: below this, treat the split as broken
    "market_alpha": 0.10,      # market tests have few units, so use 90% ranges
    "overclaim_medium": 0.10,  # platforms claim this much more than actual
    "break_ratio": 1.5,        # claims per dollar jump or fall by this factor
    "pace_watch": 0.05,        # forecast this far from budget: watch
    "pace_act": 0.10,          # forecast this far from budget: act
    "cpa_range": 0.90,         # confidence level for cost per conversion ranges
    "mix_min": 0.03,           # smallest relative fall in a rate worth explaining
    "max_step": 0.20,          # largest single budget change for one channel
    "readable_conversions": 30,  # monthly conversions before a channel can be judged
    "trial_share": 0.15,       # share of budget for unproven channels
    "min_impressions": 100,    # search queries below this are too thin to judge
    "spam_target": 0.001,      # Google rule: stay under this. See references/facts.md
    "spam_limit": 0.003,       # Google rule: never reach this. Yahoo uses the same limit
}


class InputError(ValueError):
    """A problem with the user's file or options, shown without a traceback."""


def settings():
    values = dict(DEFAULTS)
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as handle:
                custom = json.load(handle)
        except json.JSONDecodeError as error:
            raise InputError(f"{SETTINGS_FILE} is not valid JSON: {error}")
        if not isinstance(custom, dict):
            raise InputError(f"{SETTINGS_FILE} must hold one JSON object")
        unknown = sorted(set(custom) - set(DEFAULTS))
        if unknown:
            raise InputError(f"{SETTINGS_FILE} has unknown settings: {', '.join(unknown)}")
        for key, value in custom.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
                raise InputError(f"{SETTINGS_FILE}: {key} must be a number above zero")
            if key in ("alpha", "power", "srm_alpha", "market_alpha", "cpa_range", "max_step",
                       "trial_share", "spam_target", "spam_limit") and value >= 1:
                raise InputError(f"{SETTINGS_FILE}: {key} must be below 1")
        values.update(custom)
        print(f"Using your settings from {SETTINGS_FILE}: "
              + ", ".join(f"{k}={v}" for k, v in sorted(custom.items())))
    return values


def number(raw, where, allow_blank=False, allow_negative=False):
    text = str(raw if raw is not None else "").strip()
    if not text:
        if allow_blank:
            return None
        raise InputError(f"{where}: empty, expected a number")
    cleaned = text.replace(",", "").replace("$", "").replace("£", "").replace("€", "").strip()
    try:
        value = float(cleaned)
    except ValueError:
        raise InputError(f"{where}: '{text}' is not a number")
    if not math.isfinite(value) or (value < 0 and not allow_negative):
        raise InputError(f"{where}: '{text}' must be zero or more")
    return value


def day(raw, where):
    try:
        return date.fromisoformat(str(raw).strip())
    except ValueError:
        raise InputError(f"{where}: '{raw}' is not a date like 2027-01-31")


def read_rows(path, required, optional=()):
    """Return (rows, columns). Each row carries its line number under 'line'."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            names = [(n or "").strip().lower() for n in (reader.fieldnames or [])]
            missing = [c for c in required if c not in names]
            if missing:
                raise InputError(f"{path}: missing columns: {', '.join(missing)}. "
                                 f"Needed: {', '.join(required)}. "
                                 f"Optional: {', '.join(optional) or 'none'}.")
            reader.fieldnames = names
            rows = []
            for row in reader:
                if not any((v or "").strip() for k, v in row.items() if k is not None and v is not None):
                    continue
                if None in row:
                    raise InputError(f"{path} line {reader.line_num}: more values than columns. "
                                     "Put quotes around numbers with commas.")
                row = {k: (v or "").strip() for k, v in row.items()}
                row["line"] = f"{path} line {reader.line_num}"
                rows.append(row)
    except (OSError, UnicodeDecodeError) as error:
        raise InputError(f"cannot read {path}: {error}")
    if not rows:
        raise InputError(f"{path}: no data rows")
    return rows, set(names)


# Statistics

def z_value(confidence):
    return NormalDist().inv_cdf(0.5 + confidence / 2)


def two_sided_p(z):
    return math.erfc(abs(z) / math.sqrt(2))


def gamma_q(a, x):
    """Upper regularized incomplete gamma function."""
    if x <= 0:
        return 1.0
    front = math.exp(-x + a * math.log(x) - math.lgamma(a))
    if x < a + 1:
        term = total = 1 / a
        n = a
        while abs(term) > abs(total) * 1e-15:
            n += 1
            term *= x / n
            total += term
        return max(0.0, 1 - total * front)
    tiny = 1e-300
    b = x + 1 - a
    c, d = 1 / tiny, 1 / b
    h = d
    for i in range(1, 100000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1 / (d if abs(d) > tiny else tiny)
        c = b + an / c
        c = c if abs(c) > tiny else tiny
        step = d * c
        h *= step
        if abs(step - 1) < 1e-15:
            break
    return min(1.0, front * h)


def chi2_p(statistic, degrees):
    return gamma_q(degrees / 2, statistic / 2)


def bisect(function, low, high, steps=200):
    """Root of a function that changes sign between low and high."""
    sign = function(low) > 0
    for _ in range(steps):
        middle = (low + high) / 2
        if (function(middle) > 0) == sign:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def poisson_range(count, confidence):
    """Exact (Garwood) range for a count."""
    tail = (1 - confidence) / 2
    top = count + 20 * math.sqrt(count + 1) + 20
    low = 0.0 if count == 0 else bisect(lambda m: (1 - gamma_q(count, m)) - tail, 0, count)
    high = bisect(lambda m: gamma_q(count + 1, m) - tail, count, top)
    return low, high


def wilson(successes, trials, confidence):
    z = z_value(confidence)
    p = successes / trials
    centre = (p + z * z / (2 * trials)) / (1 + z * z / trials)
    half = z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials ** 2)) / (1 + z * z / trials)
    return max(0.0, centre - half), min(1.0, centre + half)


def difference_range(x1, n1, x0, n0, confidence):
    """Newcombe range for rate 1 minus rate 0."""
    p1, p0 = x1 / n1, x0 / n0
    low1, high1 = wilson(x1, n1, confidence)
    low0, high0 = wilson(x0, n0, confidence)
    gap = p1 - p0
    return (gap - math.hypot(p1 - low1, high0 - p0), gap + math.hypot(high1 - p1, p0 - low0))


def ratio_range(x1, n1, x0, n0, confidence):
    """Range for relative lift, from the log of the rate ratio."""
    if x1 == 0 or x0 == 0:
        return None
    spread = z_value(confidence) * math.sqrt(1 / x1 - 1 / n1 + 1 / x0 - 1 / n0)
    ratio = (x1 / n1) / (x0 / n0)
    return ratio * math.exp(-spread) - 1, ratio * math.exp(spread) - 1


def rate_change_p(wins_a, spend_a, wins_b, spend_b):
    """Chance of a gap this big in conversions per unit of spend, if nothing changed. Exact, two sided."""
    n, share = int(round(wins_a + wins_b)), spend_a / (spend_a + spend_b)
    odds = [math.exp(math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
                     + k * math.log(share) + (n - k) * math.log(1 - share)) for k in range(n + 1)]
    seen = odds[int(round(wins_a))]
    return min(1.0, sum(o for o in odds if o <= seen * (1 + 1e-9)))


def fisher_p(x1, n1, x0, n0):
    """Two-sided Fisher exact test."""
    total, hits = n1 + n0, x1 + x0

    def log_choose(n, k):
        return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)

    base = log_choose(total, hits)

    def chance(k):
        return math.exp(log_choose(n1, k) + log_choose(n0, hits - k) - base)

    seen = chance(x1)
    return min(1.0, sum(p for p in (chance(k) for k in range(max(0, hits - n0), min(hits, n1) + 1))
                        if p <= seen * (1 + 1e-7)))


def compare_rates(x1, n1, x0, n0):
    """p-value for two rates: exact when counts are small, otherwise a z-test."""
    pooled = (x1 + x0) / (n1 + n0)
    if pooled in (0, 1):
        return 1.0
    if min(n1, n0) * min(pooled, 1 - pooled) < 5:
        return fisher_p(int(x1), int(n1), int(x0), int(n0))
    error = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n0))
    return two_sided_p((x1 / n1 - x0 / n0) / error)


def sample_size(base, lift, alpha, power):
    """People needed per version for a two-sided test of two rates."""
    p0, p1 = base, base * (1 + lift)
    if not 0 < p1 < 1:
        raise InputError("that lift would push the conversion rate to 100% or more")
    z_a = NormalDist().inv_cdf(1 - alpha / 2)
    z_b = NormalDist().inv_cdf(power)
    middle = (p0 + p1) / 2
    top = (z_a * math.sqrt(2 * middle * (1 - middle))
           + z_b * math.sqrt(p0 * (1 - p0) + p1 * (1 - p1))) ** 2
    return math.ceil(top / (p1 - p0) ** 2)


def smallest_lift(base, per_version, alpha, power):
    """Smallest relative lift a given sample could reliably catch, or None."""
    ceiling = (1 - 1e-9) / base - 1
    if sample_size(base, ceiling, alpha, power) > per_version:
        return None
    return bisect(lambda lift: sample_size(base, lift, alpha, power) - per_version, 1e-6, ceiling, 80)


def pct(value, places=1):
    return f"{value:.{places}%}"


def money(value):
    sign = "-" if value < 0 else ""
    value = abs(value)
    return f"{sign}{value:,.0f}" if value >= 100 or value == 0 else f"{sign}{value:,.2f}"


def p_text(p):
    return "below 0.001" if p < 0.001 else f"{p:.3f}"
