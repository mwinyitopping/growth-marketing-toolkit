#!/usr/bin/env python3
"""Plan and read growth tests, and check whether tracked numbers can be trusted.

Commands (add -h after any of them for its options):
  plan      sample size and length for an A/B test, or why you are too small for one
  read      read a finished A/B test
  holdout   read a holdout test, with cost per extra conversion
  market-plan  smallest effect a market test could detect, from past data
  market-read  read a market test
  trust     compare what platforms claim with what the business recorded

Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import itertools
import math
import random
import sys
from collections import defaultdict
from datetime import timedelta
from statistics import NormalDist, median, stdev

import growth_common as g
from growth_common import InputError, money, p_text, pct

MAX_GROUPINGS = 5000


# Planning an A/B test

def plan(args, s):
    if not 0 < args.rate < 1:
        raise InputError("--rate is a share between 0 and 1, so 3% is 0.03")
    if args.weekly <= 0 or args.lift <= 0 or args.versions < 2:
        raise InputError("--weekly and --lift must be above zero, and --versions at least 2")
    alpha = s["alpha"] / (args.versions - 1)
    need = g.sample_size(args.rate, args.lift, alpha, s["power"])
    per_week = args.weekly / args.versions
    exact = need / per_week
    weeks = max(int(s["min_weeks"]), math.ceil(exact))
    limit = int(s["max_weeks"])
    possible = g.smallest_lift(args.rate, per_week * limit, alpha, s["power"])

    print("A/B TEST PLAN")
    print(f"Current rate {pct(args.rate, 2)}. Smallest lift worth finding: {pct(args.lift)}, "
          f"so {pct(args.rate * (1 + args.lift), 2)}.")
    print(f"Needed: {need:,} people per version, {need * args.versions:,} in total.")
    print(f"At {args.weekly:,.0f} people a week: {exact:.1f} weeks of traffic.")
    if exact <= limit:
        print(f"\nVERDICT: You can run this. Run it for {weeks} whole weeks.")
        if exact < s["min_weeks"]:
            print(f"The sample arrives sooner, but run at least {int(s['min_weeks'])} weeks so every weekday counts twice.")
    else:
        print(f"\nVERDICT: Too small for this test. It would take {math.ceil(exact)} weeks; the limit is {limit}.")
        if possible:
            print(f"In {limit} weeks you could only catch a lift of about {pct(possible)} or more.")
        else:
            print(f"In {limit} weeks you could not reliably catch any lift.")
        print("Better options, in order:")
        print("  1. Test a step with more conversions, such as add to cart or demo page views, if it leads to sales.")
        print("  2. Test a bigger change, one that could plausibly reach the lift above.")
        print("  3. Ship it as a judgment call, log it, and compare against a cap and an end date.")
    print(f"\nSettings: {pct(s['power'], 0)} chance of catching a real lift this big, "
          f"{pct(s['alpha'], 0)} chance of a false alarm"
          + (f", shared across {args.versions - 1} comparisons." if args.versions > 2 else "."))
    print("Count each person once. In B2B, if a whole company sees the same version, count companies.")
    print("Do not stop when it first looks like a win. Read it once, at the end.")


# Reading an A/B test

def split_check(counts, shares):
    total = sum(counts)
    statistic = sum((n - total * share) ** 2 / (total * share) for n, share in zip(counts, shares))
    return g.chi2_p(statistic, len(counts) - 1)


def parse_split(text, size):
    if not text:
        return [1 / size] * size
    try:
        parts = [float(p) for p in text.split("/")]
    except ValueError:
        raise InputError("--split looks like 50/50 or 90/10")
    if len(parts) != size or min(parts) <= 0:
        raise InputError(f"--split needs {size} positive parts, in the order of the file")
    return [p / sum(parts) for p in parts]


def load_test(path):
    rows, _ = g.read_rows(path, ("version", "people", "conversions"))
    if len(rows) < 2:
        raise InputError(f"{path}: needs at least two versions. The first row is the control.")
    out, seen = [], set()
    for row in rows:
        people = g.number(row["people"], row["line"] + " people")
        wins = g.number(row["conversions"], row["line"] + " conversions")
        if people <= 0 or people % 1 or wins % 1 or wins > people:
            raise InputError(f"{row['line']}: people and conversions must be whole numbers, "
                             "with conversions no higher than people")
        if row["version"].lower() in seen:
            raise InputError(f"{row['line']}: {row['version']} appears twice")
        seen.add(row["version"].lower())
        out.append((row["version"], int(people), int(wins)))
    return out


def judge(p, alpha, span, worth):
    """Return a verdict for one comparison. span is the relative lift range."""
    if span and p < alpha and span[0] > 0:
        if worth and span[0] < worth:
            return "WIN, SIZE UNSURE", ("The lift is probably real, but it could be smaller than the "
                                        f"{pct(worth)} you said is worth having.")
        return "WIN", "A lift this large is unlikely from chance alone."
    if span and p < alpha and span[1] < 0:
        return "LOSS", "The new version is probably worse. Keep the control."
    if span and worth and -worth < span[0] and span[1] < worth:
        return "NO USEFUL DIFFERENCE", f"Any real difference is probably smaller than {pct(worth)}. Pick the cheaper one."
    return "NOT CLEAR", ("The test cannot tell. This does not show the versions are equal. "
                         "Do not ship it as a win or bury it as a loss.")


def read_test(args, s):
    arms = load_test(args.file)
    comparisons = len(arms) - 1
    alpha = s["alpha"] / comparisons
    shares = parse_split(args.split, len(arms))
    name0, n0, x0 = arms[0]

    print("A/B TEST RESULT")
    print(f"{'Version':<20}{'People':>12}{'Conversions':>13}{'Rate':>9}")
    for name, n, x in arms:
        print(f"{name[:19]:<20}{n:>12,}{x:>13,}{pct(x / n, 2):>9}")

    broken = split_check([a[1] for a in arms], shares)
    print(f"\nSplit check: p = {p_text(broken)}", end="")
    if broken < s["srm_alpha"]:
        print(". FAILED")
        print("\nVERDICT: DO NOT USE THIS RESULT")
        print("The groups are not the size the split should give. People are being lost or counted "
              "differently in one version, and those people are rarely typical.")
        print("Look for redirects, bots, late tracking on one version, or a split changed mid test. "
              "Fix it, then run again.")
        if len(arms) == 2:
            fair = [n / s2 for (_, n, _), s2 in zip(arms, shares)]
            short = 0 if fair[0] < fair[1] else 1
            missing = round((max(fair) - min(fair)) * shares[short])
            moved = [(n + (missing if i == short else 0), x) for i, (_, n, x) in enumerate(arms)]
            (n0b, x0b), (n1b, x1b) = moved
            if x0b and x0:
                print(f"\nWhy it matters: about {missing:,} people are missing from {arms[short][0]}. If none of them would have converted, "
                      f"the lift goes from {arms[1][2] / arms[1][1] / (x0 / n0) - 1:+.1%} to {x1b / n1b / (x0b / n0b) - 1:+.1%}, "
                      f"p-value {p_text(g.compare_rates(x1b, n1b, x0b, n0b))}.")
        return
    print(". Passed")

    early = []
    if args.planned and min(a[1] for a in arms) < args.planned * 0.99:
        early.append(f"{min(a[1] for a in arms):,} people in the smallest group, of {args.planned:,} planned")
    if args.days is not None and args.days < 7 * s["min_weeks"]:
        early.append(f"{args.days} days, under the {int(7 * s['min_weeks'])} day minimum")

    for name, n, x in arms[1:]:
        p = g.compare_rates(x, n, x0, n0)
        span = g.ratio_range(x, n, x0, n0, 1 - alpha)
        low, high = g.difference_range(x, n, x0, n0, 1 - alpha)
        print(f"\n{name} against {name0}")
        if x0:
            print(f"  Lift: {(x / n) / (x0 / n0) - 1:+.1%}", end="")
            print(f"   {pct(1 - alpha, 1 if comparisons > 1 else 0)} range: {span[0]:+.1%} to {span[1]:+.1%}" if span else "")
        print(f"  In points: {(x / n - x0 / n0) * 100:+.2f}   range: {low * 100:+.2f} to {high * 100:+.2f}")
        print(f"  p-value: {p_text(p)}" + (f" (needs to be under {alpha:.4f} with {comparisons} comparisons)"
                                         if comparisons > 1 else ""))
        if early:
            print("  VERDICT: TOO EARLY TO CALL")
            print("  Stopped at " + " and ".join(early) + ".")
            print("  Results that look like wins early on often fade. Keep running to the plan, then read once.")
            if span and p < alpha and span[1] < 0:
                print("  It looks harmful so far. Stopping to limit damage is fine. Calling it proven is not.")
            continue
        verdict, meaning = judge(p, alpha, span, args.worth)
        print(f"  VERDICT: {verdict}")
        print(f"  {meaning}")
        if args.value and args.monthly:
            gain = args.monthly * args.value
            print(f"  Worth per month at {args.monthly:,.0f} people: {money(gain * (x / n - x0 / n0))}, "
                  f"range {money(gain * low)} to {money(gain * high)}")

    if not args.planned:
        needed = g.sample_size(x0 / n0, args.worth, alpha, s["power"]) if args.worth and 0 < x0 < n0 \
            and x0 / n0 * (1 + args.worth) < 1 else None
        print("\nNo planned sample was given, so this assumes the end date was fixed before launch. "
              "If it was stopped because it looked good, treat a win as unproven.")
        if needed and min(a[1] for a in arms) < needed:
            print(f"Reliably catching a {pct(args.worth)} lift needs about {needed:,} people per version. "
                  "This test had fewer.")


# Reading a holdout

def holdout(args, s):
    n1, x1, n0, x0 = args.reached, args.reached_conversions, args.held, args.held_conversions
    if min(n1, n0) <= 0 or x1 > n1 or x0 > n0 or min(x1, x0) < 0:
        raise InputError("group sizes must be above zero and no smaller than their conversions")
    confidence = 1 - s["alpha"]
    p = g.compare_rates(x1, n1, x0, n0)
    low, high = g.difference_range(x1, n1, x0, n0, confidence)
    extra, extra_low, extra_high = (x1 / n1 - x0 / n0) * n1, low * n1, high * n1
    print("HOLDOUT RESULT")
    print(f"Reached:  {x1:,} of {n1:,} converted ({pct(x1 / n1, 2)})")
    print(f"Held out: {x0:,} of {n0:,} converted ({pct(x0 / n0, 2)})")
    if args.split:
        broken = split_check([n1, n0], parse_split(args.split, 2))
        print(f"Split check: p = {p_text(broken)}. {'FAILED' if broken < s['srm_alpha'] else 'Passed'}")
        if broken < s["srm_alpha"]:
            print("\nVERDICT: DO NOT USE THIS RESULT\nThe group sizes do not match the split you set. Find out why first.")
            return
    print(f"Would have converted anyway: {n1 * x0 / n0:,.0f} of the {x1:,}")
    print(f"Extra conversions caused: {extra:,.0f}   {pct(confidence, 0)} range: {extra_low:,.0f} to {extra_high:,.0f}")
    print(f"p-value: {p_text(p)}")
    clear = p < s["alpha"] and (low > 0 or high < 0)
    if args.claimed is not None:
        print(f"The platform claims {args.claimed:,.0f}.", end=" ")
        print(f"That is {args.claimed / extra:.1f} claimed for each extra one found."
              if extra > 0 else "The test found no extra ones.")
    if args.cost:
        print(f"Cost per extra conversion: {money(args.cost / extra) if extra > 0 else 'none found'}", end="")
        if low > 0:
            print(f"   range: {money(args.cost / extra_high)} to {money(args.cost / extra_low)}")
        elif high > 0:
            print(f"   at best {money(args.cost / extra_high)}, with no upper limit")
        else:
            print()
    print()
    if not clear:
        print("VERDICT: NOT CLEAR")
        print("The test cannot separate the effect from chance. This does not prove the spend does nothing.")
        if args.cost and args.max_cost and high > 0 and args.cost / extra_high > args.max_cost:
            print(f"But even the best case costs more than your {money(args.max_cost)} limit, so it does not pay either way.")
    elif high < 0:
        print("VERDICT: HARMFUL\nPeople who were reached converted less. Stop, and check the setup before blaming the message.")
    elif args.cost and args.max_cost:
        best, worst = args.cost / extra_high, args.cost / extra_low
        if worst <= args.max_cost:
            print(f"VERDICT: IT PAYS\nEven the worst case is inside your {money(args.max_cost)} limit.")
        elif best > args.max_cost:
            print(f"VERDICT: IT WORKS BUT COSTS TOO MUCH\nEven the best case is above your {money(args.max_cost)} limit.")
        else:
            print(f"VERDICT: IT WORKS, PAYBACK UNSURE\nThe range crosses your {money(args.max_cost)} limit. "
                  "Hold spend where it is and test longer before scaling.")
    else:
        print("VERDICT: IT CAUSES EXTRA CONVERSIONS\nAdd --cost and --max-cost to see whether it pays.")
    print("Only valid if people were put in each group at random, and the held out group was never reached.")


# Market tests. Method: difference in differences on log totals, with a randomization test.

def group_sums(data, names):
    return sum(data[n][0] for n in names), sum(data[n][1] for n in names)


def log_effect(data, exposed, withheld):
    (a0, a1), (b0, b1) = group_sums(data, exposed), group_sums(data, withheld)
    if min(a0, a1, b0, b1) <= 0:
        return None
    return math.log(a1 / a0) - math.log(b1 / b0)


def groupings(names, size):
    names = sorted(names)
    if math.comb(len(names), size) <= MAX_GROUPINGS:
        return [frozenset(c) for c in itertools.combinations(names, size)], True
    rng = random.Random(7)
    return [frozenset(rng.sample(names, size)) for _ in range(MAX_GROUPINGS)], False


def randomization_p(data, exposed, picks, exact, assumed=0.0):
    """p-value if the true lift were 'assumed'. Removes that lift, then regroups."""
    shifted = {n: (pre, post / (1 + assumed) if n in exposed else post) for n, (pre, post) in data.items()}
    names = set(data)
    seen = log_effect(shifted, exposed, names - set(exposed))
    hits = 0
    for pick in picks:
        value = log_effect(shifted, pick, names - pick)
        hits += value is None or abs(value) >= abs(seen) - 1e-12
    return hits / len(picks) if exact else (hits + 1) / (len(picks) + 1)


def lift_range(data, exposed, picks, exact, lift, alpha):
    """Every lift the data cannot rule out at this level. None means no limit found."""
    def keep(value):
        return randomization_p(data, exposed, picks, exact, value) > alpha

    ends = []
    for direction in (-1, 1):
        inside, step, outside = lift, 0.01, None
        while step < 20:
            trial = (1 + lift) * math.exp(direction * step) - 1
            if keep(trial):
                inside = trial
                step *= 1.5
            else:
                outside = trial
                break
        if outside is None:
            ends.append(None)
            continue
        for _ in range(16):
            middle = (inside + outside) / 2
            if keep(middle):
                inside = middle
            else:
                outside = middle
        ends.append(outside)
    return ends


def market_read(args, s):
    rows, columns = g.read_rows(args.file, ("market", "group", "period", "conversions"), ("extra_cost",))
    group, data, seen, cost = {}, defaultdict(lambda: [0.0, 0.0]), defaultdict(set), 0.0
    for row in rows:
        name, side, period = row["market"], row["group"].lower(), row["period"].lower()
        if side not in ("exposed", "withheld") or period not in ("before", "during"):
            raise InputError(f"{row['line']}: group is exposed or withheld, period is before or during")
        if group.setdefault(name, side) != side:
            raise InputError(f"{row['line']}: {name} is in both groups")
        data[name][period == "during"] += g.number(row["conversions"], row["line"] + " conversions")
        seen[name].add(period)
        if "extra_cost" in columns:
            amount = g.number(row["extra_cost"], row["line"] + " extra_cost", allow_blank=True) or 0
            if amount and (side, period) != ("exposed", "during"):
                raise InputError(f"{row['line']}: extra_cost belongs only on exposed markets during the test")
            cost += amount
    for name in seen:
        if len(seen[name]) < 2:
            raise InputError(f"{name}: needs rows for both before and during")
    exposed = frozenset(n for n in group if group[n] == "exposed")
    withheld = frozenset(group) - exposed
    if len(exposed) < 2 or len(withheld) < 2:
        raise InputError("needs at least 2 markets in each group, and 4 or more is far better")
    effect = log_effect(data, exposed, withheld)
    if effect is None:
        raise InputError("both groups need conversions in both periods")
    lift = math.exp(effect) - 1
    actual = group_sums(data, exposed)[1]
    expected = actual / (1 + lift)
    picks, exact = groupings(group, len(exposed))
    p = randomization_p(data, exposed, picks, exact)
    low, high = lift_range(data, exposed, picks, exact, lift, s["market_alpha"])

    def extra_at(value):
        return actual - actual / (1 + value)

    print("MARKET TEST RESULT")
    print(f"Markets with the ads: {len(exposed)}   Without: {len(withheld)}")
    print(f"Expected without the ads: {expected:,.0f}   Actual: {actual:,.0f}")
    print(f"Extra conversions: {actual - expected:,.0f}   Lift: {lift:+.1%}")
    print(f"{pct(1 - s['market_alpha'], 0)} range for lift: {'no lower limit' if low is None else f'{low:+.1%}'} "
          f"to {'no upper limit' if high is None else f'{high:+.1%}'}")
    print(f"p-value: {p:.3f} from {len(picks):,} possible groupings")
    without = []
    for name in sorted(group):
        a, b = exposed - {name}, withheld - {name}
        value = log_effect(data, a, b)
        if value is not None:
            without.append((math.exp(value) - 1, name))
    weakest, strongest = min(without), max(without)
    print(f"Leaving out one market moves the lift between {weakest[0]:+.1%} (no {weakest[1]}) "
          f"and {strongest[0]:+.1%} (no {strongest[1]})")
    if cost:
        print(f"Cost per extra conversion: {money(cost / (actual - expected)) if lift > 0 else 'none found'}", end="")
        if low is not None and low > 0:
            print("   range: " + (money(cost / extra_at(high)) if high is not None else "no lower limit")
                  + f" to {money(cost / extra_at(low))}")
        else:
            print("   no upper limit, because the range includes zero")
    print()
    if p > s["market_alpha"] or low is None or high is None or low <= 0 <= high:
        print("VERDICT: NOT CLEAR\nThis does not prove the ads do nothing. Run longer, or with more markets.")
    elif (weakest[0] > 0) != (strongest[0] > 0):
        print("VERDICT: NOT CLEAR\nThe answer depends on a single market. Check that market for a local event.")
    elif lift < 0:
        print("VERDICT: LOWER WITH THE ADS\nThis is often a market problem. Check local events before acting.")
    elif cost and args.max_cost:
        worst = cost / extra_at(low)
        best = cost / extra_at(high)
        if worst <= args.max_cost:
            print(f"VERDICT: IT PAYS\nEven the worst case is inside your {money(args.max_cost)} limit.")
        elif best > args.max_cost:
            print(f"VERDICT: IT WORKS BUT COSTS TOO MUCH\nEven the best case is above your {money(args.max_cost)} limit.")
        else:
            print(f"VERDICT: IT WORKS, PAYBACK UNSURE\nThe cost range crosses your {money(args.max_cost)} limit.")
    else:
        print("VERDICT: THE ADS CAUSE EXTRA CONVERSIONS\nTo see whether they pay, use --max-cost with an extra_cost column in the file.")
    print("Only valid if markets were put in groups at random. If you picked them by hand, treat it as a hint.")


def market_plan(args, s):
    rows, _ = g.read_rows(args.file, ("market", "week", "conversions"))
    series = defaultdict(dict)
    for row in rows:
        when = g.day(row["week"], row["line"])
        if when in series[row["market"]]:
            raise InputError(f"{row['line']}: {row['market']} has two rows for {when}")
        series[row["market"]][when] = g.number(row["conversions"], row["line"] + " conversions")
    weeks = sorted({w for values in series.values() for w in values})
    names = sorted(series)
    for name in names:
        gaps = [w for w in weeks if w not in series[name]]
        if gaps:
            raise InputError(f"{name}: no row for week {gaps[0]}. Use 0 if there were none.")
    if len(names) < 4:
        raise InputError("a market test needs at least 4 markets")
    before, during = args.before, args.weeks
    if len(weeks) < before + during:
        raise InputError(f"{len(weeks)} weeks of history, but {before} before plus {during} during needs {before + during}")
    order = sorted(names, key=lambda n: -sum(series[n].values()))
    rng = random.Random(args.seed)
    exposed, withheld = [], []
    for i in range(0, len(order) - 1, 2):
        pair = [order[i], order[i + 1]]
        rng.shuffle(pair)
        exposed.append(pair[0])
        withheld.append(pair[1])
    spare = order[-1:] if len(order) % 2 else []
    # Pretend a test ran in every past window, with many random paired splits and no real effect.
    effects = []
    for start in range(len(weeks) - before - during + 1):
        data = {n: (sum(series[n][w] for w in weeks[start:start + before]),
                    sum(series[n][w] for w in weeks[start + before:start + before + during])) for n in names}
        for _ in range(300):
            a, b = [], []
            for i in range(0, len(order) - 1, 2):
                flip = rng.random() < 0.5
                a.append(order[i + flip])
                b.append(order[i + 1 - flip])
            value = log_effect(data, a, b)
            if value is not None:
                effects.append(value)
    if len(effects) < 100:
        raise InputError("too many zero weeks to plan a test from this history")
    noise = math.sqrt(sum(e * e for e in effects) / len(effects))
    reach = (NormalDist().inv_cdf(1 - s["market_alpha"] / 2) + NormalDist().inv_cdf(s["power"])) * noise
    detectable = math.exp(reach) - 1
    print("MARKET TEST PLAN")
    print(f"{len(names)} markets, {len(weeks)} weeks of history, {before} weeks before and {during} weeks during.")
    print(f"With no ads change, groups like these still drift apart by about {pct(math.exp(noise) - 1)}.")
    print(f"Smallest lift this test could reliably catch: about {pct(detectable)}.")
    if args.lift:
        if detectable <= args.lift:
            print(f"\nVERDICT: You can run this. It should catch the {pct(args.lift)} lift you expect.")
        else:
            print(f"\nVERDICT: Too noisy. You expect {pct(args.lift)}, and this test would probably miss it.")
            print("Run it longer, add markets, make a bigger spend change, or count a more frequent conversion.")
    print("\nRandom groups, paired by size:")
    print("  With the ads: " + ", ".join(sorted(exposed)))
    print("  Without:      " + ", ".join(sorted(withheld)))
    if spare:
        print(f"  Left out:     {spare[0]} (odd number of markets)")
    if len(exposed) < 4:
        smallest = 2 / math.comb(2 * len(exposed), len(exposed))
        print(f"Warning: with {len(exposed)} per group the p-value cannot go below {smallest:.2f}, "
              "so the reader may never give a clear answer. Use 4 or more per group.")
    print("This is an estimate from past weeks. Fewer than about 20 weeks of history makes it rough.")


# Can the tracked numbers be trusted?

def runs_of_zero(days, spend, claims):
    """Stretches where money was spent, nothing was tracked, and that is very unlikely by chance."""
    active = [d for d in days if spend[d] > 0]
    found, current = [], []
    for d in active + [None]:
        if d is not None and claims[d] == 0:
            current.append(d)
            continue
        if current:
            rest = [x for x in active if x not in current]
            cost = sum(spend[x] for x in rest)
            rate = sum(claims[x] for x in rest) / cost if cost else 0
            missed = rate * sum(spend[x] for x in current)
            if missed >= 7:  # chance of seeing zero is under 1 in 1,000
                found.append((current[0], current[-1], missed))
        current = []
    return found


def level_shift(days, spend, claims, skip):
    """The day claims per dollar changed most, by a Poisson likelihood ratio."""
    days = [d for d in days if spend[d] > 0 and d not in skip]
    best = None
    for i in range(7, len(days) - 6):
        x0, x1 = (sum(claims[d] for d in part) for part in (days[:i], days[i:]))
        m0, m1 = (sum(spend[d] for d in part) for part in (days[:i], days[i:]))
        if not x0 or not x1:
            continue
        pooled = (x0 + x1) / (m0 + m1)
        score = 2 * (x0 * math.log(x0 / m0 / pooled) + x1 * math.log(x1 / m1 / pooled))
        if best is None or score > best[0]:
            best = (score, days[i], (x1 / m1) / (x0 / m0), i)
    return best and best + (days,)


def trust(args, s):
    claimed_rows, _ = g.read_rows(args.claimed, ("date", "channel", "spend", "conversions"), ("campaign",))
    actual_rows, _ = g.read_rows(args.actual, ("date", "conversions"))
    spend, claims = defaultdict(lambda: defaultdict(float)), defaultdict(lambda: defaultdict(float))
    seen, problems, notes = {}, [], []
    for row in claimed_rows:
        when, name = g.day(row["date"], row["line"]), row["channel"]
        cost = g.number(row["spend"], row["line"] + " spend")
        wins = g.number(row["conversions"], row["line"] + " conversions")
        part = row.get("campaign", "")
        if (when, name, part) in seen:
            same = seen[when, name, part] == (cost, wins)
            problems.append(f"{name} has two rows for {when}" + (", with identical numbers. Likely exported twice. "
                            "The copy is ignored here." if same else ". Both are added up. Check the export."))
            if same:
                continue
        seen[when, name, part] = (cost, wins)
        spend[name][when] += cost
        claims[name][when] += wins
    actual = defaultdict(float)
    for row in actual_rows:
        when = g.day(row["date"], row["line"])
        if when in actual:
            problems.append(f"The actual file has two rows for {when}. Both are added up.")
        actual[when] += g.number(row["conversions"], row["line"] + " conversions")
    first = max(min(actual), min(d for c in spend.values() for d in c))
    last = min(max(actual), max(d for c in spend.values() for d in c))
    if first > last:
        raise InputError("the two files do not cover the same dates")
    days = [first + timedelta(i) for i in range((last - first).days + 1)]
    gaps = [d for d in days if d not in actual]
    if gaps:
        problems.append(f"The actual file is missing {len(gaps)} days, first {gaps[0]}")

    print("CAN YOU TRUST THESE NUMBERS?")
    print(f"{first} to {last}, {len(days)} days in both files\n")
    print(f"{'Channel':<22}{'Spend':>12}{'Claimed':>10}{'Cost each':>11}")
    total_claimed = 0.0
    for name in sorted(spend):
        inside = [d for d in days if d in spend[name]]
        missing = [d for d in days if d not in spend[name] and min(spend[name]) < d < max(spend[name])]
        if missing:
            problems.append(f"{name} has no row for {len(missing)} days between its first and last, first {missing[0]}")
        cost, wins = sum(spend[name][d] for d in inside), sum(claims[name][d] for d in inside)
        total_claimed += wins
        print(f"{name[:21]:<22}{money(cost):>12}{wins:>10,.0f}{(money(cost / wins) if wins else 'none'):>11}")
        skip = set()
        for start, end, missed in runs_of_zero(inside, spend[name], claims[name]):
            problems.append(f"{name} tracked nothing from {start} to {end} while spending. "
                            f"About {missed:,.0f} conversions would be normal. Tracking probably broke.")
            skip |= {d for d in inside if start <= d <= end}
        shift = level_shift(inside, spend[name], claims[name], skip)
        # 20 is strict on purpose: many days are tried and real counts vary more than Poisson.
        if shift and shift[0] > 20 and not 1 / s["break_ratio"] < shift[2] < s["break_ratio"]:
            _, when, ratio, i, used = shift
            old, new = used[:i], used[i:]
            real = (sum(actual[d] for d in new) / len(new)) / max(1e-9, sum(actual[d] for d in old) / len(old))
            claims_move = (sum(claims[name][d] for d in new) / len(new)) / (sum(claims[name][d] for d in old) / len(old))
            text = (f"{name} claims per dollar changed {ratio:.1f}x around {when}. Its claims per day went {claims_move:.1f}x, "
                    f"while actual conversions went {real:.1f}x.")
            if 0.75 < claims_move < 1.33:
                notes.append(f"{name} spend changed around {when} but its claims barely moved. That looks like "
                             "extra spend reaching the same buyers, not a tracking fault.")
                continue
            expected_real = 1 + (claims_move - 1) * sum(claims[name][d] for d in old) / max(1e-9, sum(actual[d] for d in old))
            if abs(expected_real - 1) >= 0.05 and abs(real - 1) >= 0.5 * abs(expected_real - 1) \
                    and (real > 1) == (expected_real > 1):
                notes.append(text + " Actual moved too, so this may be a real change.")
            elif abs(expected_real - 1) < 0.05:
                notes.append(text + " The channel is too small to see in the total. Check its tag.")
            else:
                problems.append(text + " Actual did not follow, so suspect the tracking: a tag firing twice, a new "
                                "conversion action, or a changed attribution setting.")
    real_total = sum(actual[d] for d in days)
    over = total_claimed / real_total - 1 if real_total else None
    print(f"\nPlatforms claim {total_claimed:,.0f}. The business recorded {real_total:,.0f}.", end=" ")
    if over is None:
        problems.append("The business recorded no conversions, so nothing can be compared")
        print()
    elif over > 0:
        print(f"They claim {pct(over, 0)} more than exist.")
        print(f"At least {total_claimed - real_total:,.0f} claims are counted twice or not real, "
              "before asking whether any ad caused the sale.")
    else:
        print(f"{pct(-over, 0)} of recorded conversions are not claimed by any platform.")
    blended = sum(spend[n][d] for n in spend for d in days if d in spend[n])
    if real_total:
        print(f"Blended cost per actual conversion: {money(blended / real_total)}")

    print("\nProblems:" if problems else "\nNo tracking breaks, gaps or duplicates found.")
    for item in problems:
        print(f"  - {item}")
    if notes:
        print("Worth a look:")
        for item in notes:
            print(f"  - {item}")
    if problems:
        rating, use = "LOW", "Fix the problems above before moving any budget on these numbers."
    elif over > s["overclaim_medium"]:
        rating, use = "MEDIUM", ("Use the actual total for budgets. Use platform numbers only to compare one "
                                 "channel with itself over time.")
    else:
        rating, use = "HIGH", "Fine for budget totals and trends."
    print(f"\nTRUST: {rating}\n{use}")
    print("No rating here says which ads caused sales. Only a holdout or market test shows that.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    c = commands.add_parser("plan", help="size an A/B test")
    c.add_argument("--rate", type=float, required=True, help="current conversion rate, 0.03 for 3%%")
    c.add_argument("--weekly", type=float, required=True, help="people a week who would enter the test, all versions")
    c.add_argument("--lift", type=float, required=True, help="smallest relative lift worth having, 0.10 for 10%%")
    c.add_argument("--versions", type=int, default=2, help="versions including the control")
    c.set_defaults(run=plan)

    c = commands.add_parser("read", help="read an A/B test")
    c.add_argument("file", help="CSV: version,people,conversions with the control first")
    c.add_argument("--planned", type=int, help="people per version the plan asked for")
    c.add_argument("--days", type=int, help="days the test ran")
    c.add_argument("--split", help="intended split, such as 50/50 or 90/10")
    c.add_argument("--worth", type=float, help="smallest relative lift worth having, 0.10 for 10%%")
    c.add_argument("--value", type=float, help="profit per conversion")
    c.add_argument("--monthly", type=float, help="people a month who would see the winner")
    c.set_defaults(run=read_test)

    c = commands.add_parser("holdout", help="read a holdout test")
    c.add_argument("--reached", type=int, required=True, help="people who could get the ads or emails")
    c.add_argument("--reached-conversions", type=int, required=True)
    c.add_argument("--held", type=int, required=True, help="people held out")
    c.add_argument("--held-conversions", type=int, required=True)
    c.add_argument("--split", help="intended split, reached first, such as 90/10")
    c.add_argument("--cost", type=float, help="what reaching them cost")
    c.add_argument("--max-cost", type=float, help="most you can pay per extra conversion")
    c.add_argument("--claimed", type=float, help="conversions the platform claims")
    c.set_defaults(run=holdout)

    c = commands.add_parser("market-plan", help="plan a market test")
    c.add_argument("file", help="CSV: market,week,conversions with one row per market and week")
    c.add_argument("--weeks", type=int, default=4, help="test length in weeks")
    c.add_argument("--before", type=int, default=12, help="weeks before the test to compare with")
    c.add_argument("--lift", type=float, help="lift you expect, 0.10 for 10%%")
    c.add_argument("--seed", type=int, default=1, help="change for a different random split")
    c.set_defaults(run=market_plan)

    c = commands.add_parser("market-read", help="read a market test")
    c.add_argument("file", help="CSV: market,group,period,conversions and optional extra_cost")
    c.add_argument("--max-cost", type=float, help="most you can pay per extra conversion")
    c.set_defaults(run=market_read)

    c = commands.add_parser("trust", help="check tracked numbers against actual ones")
    c.add_argument("claimed", help="CSV: date,channel,spend,conversions from the ad platforms")
    c.add_argument("actual", help="CSV: date,conversions from the CRM, store or billing system")
    c.set_defaults(run=trust)

    args = parser.parse_args()
    try:
        if args.command in ("market-plan",) and (args.weeks < 1 or args.before < 1):
            raise InputError("--weeks and --before must be at least 1")
        args.run(args, g.settings())
    except InputError as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
