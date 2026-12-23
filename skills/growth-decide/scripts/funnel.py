#!/usr/bin/env python3
"""Find what changed revenue between two periods, and which drop is worth fixing first.

Commands (add -h after any of them for its options):
  read   split the revenue change by funnel step and segment
  worth  check whether a move is worth its cost

CSV for read, one row per period, segment and stage, stages in funnel order:
  period,stage,count and optionally segment, revenue, days_to_next
  period        previous or current. If the lengths differ, add --days
  revenue       on the last stage only: revenue from that stage's customers
  days_to_next  usual days from this stage to the next, for slow sales cycles

Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import math
import sys
from datetime import timedelta

import growth_common as g
from growth_common import InputError, money, p_text, pct


def log_mean(a, b):
    return a if abs(a - b) < 1e-12 * max(a, b) else (a - b) / math.log(a / b)


def load(path):
    rows, columns = g.read_rows(path, ("period", "stage", "count"), ("segment", "revenue", "days_to_next"))
    stages, segments, counts, revenue, delay = [], [], {}, {}, {}
    for row in rows:
        period = row["period"].lower()
        if period not in ("previous", "current"):
            raise InputError(f"{row['line']}: period must be previous or current")
        stage, segment = row["stage"], row.get("segment", "") or "All"
        if stage not in stages:
            stages.append(stage)
        if segment not in segments:
            segments.append(segment)
        key = (segment, period, stage)
        if key in counts:
            raise InputError(f"{row['line']}: a second row for {segment}, {period}, {stage}")
        counts[key] = g.number(row["count"], row["line"] + " count")
        amount = g.number(row.get("revenue", ""), row["line"] + " revenue", allow_blank=True)
        if amount is not None:
            revenue[key] = amount
        wait = g.number(row.get("days_to_next", ""), row["line"] + " days_to_next", allow_blank=True)
        if wait is not None:
            delay[stage] = max(wait, delay.get(stage, 0))
    if len(stages) < 2:
        raise InputError("needs at least two stages")
    if len(segments) > 1 and any(s.lower() in ("all", "total", "overall") for s in segments):
        raise InputError("remove the total rows. The segments are added up for you")
    for segment in segments:
        for period in ("previous", "current"):
            for stage in stages:
                if (segment, period, stage) not in counts:
                    raise InputError(f"no {period} row for {segment}, {stage}")
    for (segment, period, stage) in revenue:
        if stage != stages[-1]:
            raise InputError(f"revenue belongs only on the last stage, {stages[-1]}")
    if revenue and len(revenue) != 2 * len(segments):
        raise InputError("revenue is filled in for some segments or periods but not all")
    return stages, segments, counts, revenue, delay


def read(args, s):
    stages, segments, counts, revenue, delay = load(args.file)
    last = stages[-1]
    per_customer = args.value
    if not revenue and not per_customer:
        raise InputError("add a revenue column on the last stage, or --value for the average value of one")
    steps = list(zip(stages, stages[1:]))

    def total(period, stage):
        return sum(counts[seg, period, stage] for seg in segments)

    def sales(seg, period):
        return revenue[seg, period, last] if revenue else counts[seg, period, last] * per_customer

    unit = "revenue"
    if args.margin:
        unit = "gross profit"
    keep = args.margin or 1
    before = sum(sales(x, "previous") for x in segments) * keep
    after = sum(sales(x, "current") for x in segments) * keep

    print("FUNNEL READ")
    print(f"{'Stage':<26}{'Previous':>12}{'Current':>12}{'Change':>9}   Rate from the stage before")
    for i, stage in enumerate(stages):
        a, b = total("previous", stage), total("current", stage)
        rate = ""
        if i:
            pa, pb = total("previous", stages[i - 1]), total("current", stages[i - 1])
            rate = f"{pct(a / pa, 2)} to {pct(b / pb, 2)}" if pa and pb else "no rate"
        print(f"{stage[:25]:<26}{a:>12,.0f}{b:>12,.0f}{(f'{b / a - 1:+.0%}' if a else 'new'):>9}   {rate}")
    print(f"{unit.capitalize():<26}{money(before):>12}{money(after):>12}{(f'{after / before - 1:+.0%}' if before else ''):>9}")

    if args.days:
        try:
            d0, d1 = (int(x) for x in args.days.split(","))
        except ValueError:
            raise InputError("--days is two numbers, previous then current, such as 28,31")
        if min(d0, d1) < 1:
            raise InputError("--days must be above zero")
        top0, top1 = total("previous", stages[0]), total("current", stages[0])
        print(f"\nPER DAY, because the periods are {d0} and {d1} days long: {stages[0]} {top1 / d1 / (top0 / d0) - 1:+.0%}, "
              f"{last} {total('current', last) / d1 / (total('previous', last) / d0) - 1:+.0%}, "
              f"{unit} {after / d1 / (before / d0) - 1:+.0%}." if top0 and before and total("previous", last) else "")
        print("The totals and the split below are not adjusted for length. The rates do not need it.")

    # Steps whose newest leads have not had time to move on
    unripe = set()
    if delay:
        if not (args.period_end and args.as_of):
            raise InputError("days_to_next is filled in, so add --period-end and --as-of dates")
        end, as_of = g.day(args.period_end, "--period-end"), g.day(args.as_of, "--as-of")
        if as_of < end:
            raise InputError("--as-of is before --period-end")
        for a, b in steps:
            if delay.get(a, 0) > (as_of - end).days:
                unripe.add((a, b))
        if unripe:
            print("\nTOO SOON TO JUDGE")
            for a, b in steps:
                if (a, b) in unripe:
                    ready = end + timedelta(math.ceil(delay[a]))
                    print(f"  {a} to {b}: takes about {delay[a]:.0f} days, and the period ended "
                          f"{(as_of - end).days} days ago. Judge it from {ready}.")
            print("  Current counts after these steps will still grow, so the revenue change is provisional.")
            print("  A fair early check: compare both periods at the same age, for example deals won within 30 days.")

    # Exact split of the change: log mean Divisia index, one factor per step
    parts, blocked = {}, []
    for seg in segments:
        chain = {}
        for period in ("previous", "current"):
            c = [counts[seg, period, stage] for stage in stages]
            value = sales(seg, period) * keep
            chain[period] = None if min(c) <= 0 or value <= 0 else (
                [c[0]] + [c[i + 1] / c[i] for i in range(len(c) - 1)] + [value / c[-1]])
        if None in chain.values():
            blocked.append(seg)
            continue
        weight = log_mean(sales(seg, "current") * keep, sales(seg, "previous") * keep)
        for i, (old, new) in enumerate(zip(chain["previous"], chain["current"])):
            parts[seg, i] = weight * math.log(new / old)
    labels = [f"More or fewer {stages[0]}"] + [f"{a} to {b}" for a, b in steps] + [f"Value per {last}"]
    usable = [x for x in segments if x not in blocked]
    print(f"\nWHERE THE {unit.upper()} CHANGE CAME FROM")
    if usable:
        wide = len(usable) > 1
        print(f"{'':<34}" + ("".join(f"{x[:13]:>15}" for x in usable) if wide else "") + f"{'Total':>15}")
        for i, label in enumerate(labels):
            row = [parts[x, i] for x in usable]
            mark = " *" if 0 < i <= len(steps) and steps[i - 1] in unripe else ""
            print(f"{(label[:31] + mark):<34}" + ("".join(f"{money(v):>15}" for v in row) if wide else "")
                  + f"{money(sum(row)):>15}")
        change = [sum(parts[x, i] for i in range(len(labels))) for x in usable]
        print(f"{'Total change':<34}" + ("".join(f"{money(v):>15}" for v in change) if wide else "")
              + f"{money(sum(change)):>15}")
        if unripe:
            print("* too soon to judge")
    for seg in blocked:
        diff = (sales(seg, "current") - sales(seg, "previous")) * keep
        print(f"{seg}: a stage is zero, so it cannot be split. Its {unit} changed by {money(diff)}. "
              "Merge it with a similar segment.")

    # Did the rate really fall, or did the mix of segments change?
    if len(segments) > 1:
        ta, tb = total("previous", stages[0]), total("current", stages[0])
        if ta and tb:
            old, new = total("previous", last) / ta, total("current", last) / tb
            inside = {}
            for seg in segments:
                ca, cb = counts[seg, "previous", stages[0]], counts[seg, "current", stages[0]]
                if ca and cb:
                    inside[seg] = (ca / ta + cb / tb) / 2 * (counts[seg, "current", last] / cb - counts[seg, "previous", last] / ca)
            print(f"\nWHY {stages[0].upper()} TO {last.upper()} WENT FROM {pct(old, 2)} TO {pct(new, 2)}")
            print(f"  A different mix of segments: {round((new - old - sum(inside.values())) * 100, 2) + 0.0:+.2f} points")
            for seg, move in sorted(inside.items(), key=lambda kv: kv[1]):
                print(f"  {seg} itself converting differently: {round(move * 100, 2) + 0.0:+.2f} points")
            if unripe:
                print("  Provisional, because some steps are too soon to judge.")
        shown = False
        for a, b in steps:
            ta, tb = total("previous", a), total("current", a)
            if not ta or not tb:
                continue
            overall = total("current", b) / tb - total("previous", b) / ta
            within = 0.0
            for seg in segments:
                ca, cb = counts[seg, "previous", a], counts[seg, "current", a]
                if ca and cb:
                    within += (ca / ta + cb / tb) / 2 * (counts[seg, "current", b] / cb - counts[seg, "previous", b] / ca)
            mix = overall - within
            if -overall >= s["mix_min"] * total("previous", b) / ta and mix / overall >= 0.5:
                if not shown:
                    print("\nMIX, NOT PERFORMANCE")
                    shown = True
                print(f"  {a} to {b} fell {abs(overall) * 100:.2f} points overall, but {min(1, mix / overall):.0%} of that is "
                      "a shift toward segments that always convert lower. The step itself is mostly unchanged.")

    # Drops that are larger than chance
    tests = [(seg, i) for seg in segments for i in range(len(steps)) if steps[i] not in unripe]
    level = s["alpha"] / max(1, len(tests))
    drops, small = [], []
    for seg, i in tests:
        a, b = steps[i]
        na, xa = counts[seg, "previous", a], counts[seg, "previous", b]
        nb, xb = counts[seg, "current", a], counts[seg, "current", b]
        if not na or not nb or xa / na <= xb / nb:
            continue
        if xa > na or xb > nb or any(v % 1 for v in (na, xa, nb, xb)):
            print(f"\nNote: {seg}, {a} to {b} is not a simple share of people, so chance cannot be checked.")
            continue
        p = g.compare_rates(xb, nb, xa, na)
        gain = sales(seg, "current") * keep * ((xa / na) / (xb / nb) - 1) if xb else 0
        if p < 0.2:
            (drops if p < level else small).append((gain, seg, a, b, xa / na, xb / nb, p))
    drops.sort(reverse=True)
    print("\nDROPS LARGER THAN CHANCE, BY WHAT RECOVERY IS WORTH")
    if not drops:
        print("  None.")
    for rank, (gain, seg, a, b, old, new, p) in enumerate(drops, 1):
        name = f"{seg}: " if len(segments) > 1 else ""
        print(f"  {rank}. {name}{a} to {b}, {pct(old, 2)} to {pct(new, 2)} (p {p_text(p)}). "
              f"Getting back to {pct(old, 2)} is worth {money(gain)} a period.")
    if small:
        print("  Could be chance, so do not act on these alone:")
        for gain, seg, a, b, old, new, p in sorted(small, reverse=True)[:4]:
            name = f"{seg}: " if len(segments) > 1 else ""
            print(f"  - {name}{a} to {b}, {pct(old, 2)} to {pct(new, 2)} (p {p_text(p)})")
    first_old, first_new = total("previous", stages[0]), total("current", stages[0])
    if first_new < first_old * 0.95:
        print(f"  Volume: {stages[0]} fell {1 - first_new / first_old:.0%}. That is a demand or budget question, not a conversion one.")
    if min(total("previous", last), total("current", last)) < 30:
        print(f"  Fewer than 30 {last} in a period, so a change in value per {last} may be one or two large deals.")

    print("\nBEFORE YOU PICK THE LOWEST RATE")
    print(f"  A 10% better rate is worth the same at every step: about {money(after * 0.1)} {unit} a period.")
    print("  So choose by what dropped, what you can change cheaply, and what you can test. Not by which rate looks low.")


def worth(args, s):
    if min(args.gain, args.months, args.cost) <= 0:
        raise InputError("--gain, --months and --cost must be above zero")
    total = args.gain * args.months
    needed = args.cost / total
    print("IS THE MOVE WORTH IT?")
    print(f"Best case: {money(args.gain)} a month for {args.months:g} months is {money(total)}. Cost: {money(args.cost)}.")
    if needed >= 1:
        print("VERDICT: No. Even if it fully works, it does not pay for itself in that time.")
        return
    print(f"It has to work at least {needed:.0%} of the time to break even.")
    print("VERDICT: " + ("Low bar. Worth doing if you can test it." if needed <= 0.2 else
                         "Fair bar. Do it if you have evidence beyond opinion." if needed <= 0.5 else
                         "High bar. Shrink the cost or find stronger evidence first."))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    c = commands.add_parser("read", help="split a revenue change by step and segment")
    c.add_argument("file")
    c.add_argument("--value", type=float, help="average value of one customer, if there is no revenue column")
    c.add_argument("--margin", type=float, help="gross margin as a share, 0.70 for 70%%")
    c.add_argument("--days", help="length of each period in days if they differ, previous then current, such as 28,31")
    c.add_argument("--period-end", help="last day of the current period")
    c.add_argument("--as-of", help="day the data was exported")
    c.set_defaults(run=read)
    c = commands.add_parser("worth", help="check a move against its cost")
    c.add_argument("--gain", type=float, required=True, help="gross profit a month if it fully works")
    c.add_argument("--months", type=float, required=True, help="months the gain should last")
    c.add_argument("--cost", type=float, required=True, help="money and time, in money")
    c.set_defaults(run=worth)
    args = parser.parse_args()
    try:
        if getattr(args, "margin", None) is not None and not 0 < args.margin <= 1:
            raise InputError("--margin is a share between 0 and 1")
        args.run(args, g.settings())
    except InputError as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
