#!/usr/bin/env python3
"""See who leaves, when, and what it costs. For subscriptions and for repeat orders.

  python3 retention.py subs customers.csv --as-of 2026-12-08 --margin 0.7 --by plan
  python3 retention.py orders orders.csv --as-of 2026-12-08 --days 90
  python3 retention.py offer --monthly 60 --margin 0.7 --discount 0.5 --months 3 --stay 8 --extra 0.4

customers.csv: id,started,ended,monthly and optionally reason, plus any column for --by
  one row per customer. ended is empty while they are a customer. monthly is what they pay a month.
  reason  payment (the charge failed) or cancel (they chose to leave)
orders.csv: customer,date,amount, plus any column for --by, read from the first order

Use labels or numbers for customers, never names or emails.
Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import math
import statistics
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import date, timedelta

import growth_common as g
from growth_common import InputError, money, p_text, pct

MONTH = 30.4375
THIN = 30  # house rule: a group smaller than this is only a hint


def month_start(day, back=0):
    index = day.year * 12 + day.month - 1 - back
    return date(index // 12, index % 12 + 1, 1)


def load_subs(path, by, today):
    rows, columns = g.read_rows(path, ("id", "started", "ended", "monthly"), ("reason",))
    if by and by not in columns:
        raise InputError(f"{path}: there is no column '{by}'")
    seen, out, leaving = {}, [], 0
    for row in rows:
        where = row["line"]
        if not row["id"]:
            raise InputError(f"{where}: id is empty")
        if row["id"] in seen:
            raise InputError(f"{where}: '{row['id']}' is already on {seen[row['id']]}. Keep one row per customer, "
                             "from the first start to the last end")
        seen[row["id"]] = where
        start = g.day(row["started"], where + " started")
        end = g.day(row["ended"], where + " ended") if row["ended"] else None
        if start > today:
            raise InputError(f"{where}: started after --as-of")
        if end and end < start:
            raise InputError(f"{where}: ended before it started")
        reason = row.get("reason", "").lower()
        if reason not in ("", "payment", "cancel"):
            raise InputError(f"{where}: reason is payment, cancel or empty")
        if end and end > today:
            end, leaving = None, leaving + 1
        out.append({"start": start, "end": end, "monthly": g.number(row["monthly"], where + " monthly"),
                    "days": ((end or today) - start).days, "reason": reason, "group": (row.get(by) or "(empty)") if by else ""})
    return out, leaving, "reason" in columns


def survival(rows, day):
    """Kaplan-Meier share still here after `day` days, its 90% range, and how many were watched that long."""
    share, spread = 1.0, 0.0
    lengths = sorted(r["days"] for r in rows)
    ends = Counter(r["days"] for r in rows if r["end"])
    for t in sorted(ends):
        if t > day:
            break
        at_risk = len(lengths) - bisect_left(lengths, t)
        share *= 1 - ends[t] / at_risk
        if at_risk > ends[t]:
            spread += ends[t] / (at_risk * (at_risk - ends[t]))
    watched = len(lengths) - bisect_left(lengths, day)
    if not 0 < share < 1:
        return share, None, watched
    width = g.z_value(0.9) * math.sqrt(spread) / math.log(share)
    limits = sorted((share ** math.exp(width), share ** math.exp(-width)))
    return share, limits, watched


def logrank_p(ours, rest):
    a, b = sorted(r["days"] for r in ours), sorted(r["days"] for r in rest)
    ends_a, ends_b = Counter(r["days"] for r in ours if r["end"]), Counter(r["days"] for r in rest if r["end"])
    gap = variance = 0.0
    for t in set(ends_a) | set(ends_b):
        na, nb = len(a) - bisect_left(a, t), len(b) - bisect_left(b, t)
        n, d = na + nb, ends_a[t] + ends_b[t]
        gap += ends_a[t] - d * na / n
        if n > 1:
            variance += d * na * nb * (n - d) / (n * n * (n - 1))
    return g.two_sided_p(gap / math.sqrt(variance)) if variance else 1.0


def subs(args):
    today, by = g.day(args.as_of, "--as-of"), args.by.strip().lower() if args.by else None
    if not 0 < args.margin <= 1:
        raise InputError("--margin is a share between 0 and 1")
    rows, leaving, has_reason = load_subs(args.file, by, today)
    active = [r for r in rows if not r["end"]]
    print("RETENTION")
    print(f"{len(rows):,} customers, {len(active):,} still here, paying {money(sum(r['monthly'] for r in active))} a month.")
    if leaving:
        print(f"{leaving:,} have an end date in the future. They are counted as customers until then.")

    print("\nLAST FULL MONTHS")
    print(f"{'Month':<9}{'At start':>9}{'Lost':>6}{'Share':>7}{'Money lost':>12}{'Share':>7}{'Joined':>8}{'Joined and left':>17}")
    hidden = months = 0
    for back in range(6, 0, -1):
        first, after = month_start(today, back), month_start(today, back - 1)
        there = [r for r in rows if r["start"] < first and (not r["end"] or r["end"] >= first)]
        if not there:
            continue
        lost = [r for r in there if r["end"] and r["end"] < after]
        joined = [r for r in rows if first <= r["start"] < after]
        quick = sum(1 for r in joined if r["end"] and r["end"] < after)
        base, cash = sum(r["monthly"] for r in there), sum(r["monthly"] for r in lost)
        months, hidden = months + 1, hidden + quick
        print(f"{first.strftime('%Y-%m'):<9}{len(there):>9,}{len(lost):>6,}{pct(len(lost) / len(there)):>7}{money(cash):>12}"
              f"{pct(cash / base) if base else '-':>7}{len(joined):>8,}{quick:>17,}")
    if not months:
        print("  No full month with customers in it yet.")
    if hidden:
        print(f"  NOT IN THE USUAL RATE: {hidden:,} joined and left inside one month. A monthly rate never shows them.")

    print("\nHOW MANY ARE STILL HERE AFTER")
    longest = max(r["days"] for r in rows)
    for m in (1, 2, 3, 6, 12, 24):
        if m * MONTH > longest:
            break
        share, limits, watched = survival(rows, m * MONTH)
        text = f" (range {pct(limits[0], 0)} to {pct(limits[1], 0)})" if limits else ""
        print(f"  {m:>2} month{'s' if m > 1 else ' '}: {pct(share, 0):>4}{text}. Based on {watched:,} watched that long"
              + (", thin" if watched < THIN else ""))
    print("  Customers who joined recently count only for the time they have been here.")

    print("\nWHEN THEY LEAVE")
    bands, worst = [(0, 1), (1, 3), (3, 6), (6, 12), (12, None)], []
    for low, high in bands:
        a, b = low * MONTH, high * MONTH if high else math.inf
        time = sum(max(0, min(r["days"], b) - a) for r in rows) / MONTH
        lost = sum(1 for r in rows if r["end"] and a <= r["days"] < b)
        if time < 1:
            continue
        name = f"month {low + 1}" if high == low + 1 else f"months {low + 1} to {high}" if high else f"after month {low}"
        print(f"  {name:<16}{lost:>5,} left, {pct(lost / time)} of customers a month")
        if lost >= 5:
            worst.append((lost / time, name))
    if worst:
        print(f"  FASTEST LOSS: {max(worst)[1]}.")

    lost = [r for r in rows if r["end"] and (today - r["end"]).days <= 182]
    if lost:
        cash = sum(r["monthly"] for r in lost)
        print(f"\nLOST IN THE LAST SIX MONTHS: {len(lost):,} customers, {money(cash)} a month, {money(cash * args.margin)} of it gross profit")
        if has_reason:
            for key, name in (("payment", "charge failed"), ("cancel", "chose to leave"), ("", "reason not known")):
                part = [r for r in lost if r["reason"] == key]
                if part:
                    print(f"  {name}: {len(part):,} ({pct(len(part) / len(lost), 0)}), {money(sum(r['monthly'] for r in part))} a month")
        else:
            print("  No reason column. Ask the billing tool which of these were failed payments. The fix is different.")
        top = max(r["monthly"] for r in lost)
        if len(lost) > 3 and cash and top / cash >= 0.2:
            print(f"  ONE CUSTOMER is {pct(top / cash, 0)} of the money lost. Look at the count as well as the money.")

    if by:
        groups = defaultdict(list)
        for r in rows:
            groups[r["group"]].append(r)
        print(f"\nBY {by.upper()}, still here after {args.at_month} months")
        for name, part in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            share, limits, watched = survival(part, args.at_month * MONTH)
            rest = [r for r in rows if r["group"] != name]
            p = min(1.0, logrank_p(part, rest) * len(groups)) if rest else 1.0
            text = f" (range {pct(limits[0], 0)} to {pct(limits[1], 0)})" if limits else ""
            # Say nothing past the longest time anybody in the group was watched.
            body = f"{pct(share, 0):>4}{text}" if watched else "too early to say"
            sizes = "thin" if watched < THIN else "different from the rest" if p < 0.05 else "no clear difference"
            print(f"  {name[:22]:<23}{len(part):>6,} customers: {body}. {sizes}" + (f" (p = {p_text(p)})" if sizes != "thin" else ""))
        print("  A plan or channel may keep people because of who picks it. This does not show that moving people there would help.")


def orders(args):
    today, by = g.day(args.as_of, "--as-of"), args.by.strip().lower() if args.by else None
    if args.days < 1:
        raise InputError("--days must be at least 1")
    rows, columns = g.read_rows(args.file, ("customer", "date", "amount"))
    if by and by not in columns:
        raise InputError(f"{args.file}: there is no column '{by}'")
    people, merged = defaultdict(dict), 0
    first_row = {}
    for row in rows:
        when = g.day(row["date"], row["line"] + " date")
        if when > today:
            raise InputError(f"{row['line']}: date is after --as-of")
        who = row["customer"]
        if not who:
            raise InputError(f"{row['line']}: customer is empty")
        merged += when in people[who]
        people[who][when] = people[who].get(when, 0) + g.number(row["amount"], row["line"] + " amount")
        if who not in first_row or when < first_row[who][0]:
            first_row[who] = (when, row)
    print("REPEAT ORDERS")
    total = sum(sum(p.values()) for p in people.values())
    again = sum(sum(v for d, v in p.items() if d > min(p)) for p in people.values())
    print(f"{len(people):,} customers, {money(total)} in orders" + (f", {pct(again / total, 0)} of it from second and later orders." if total else "."))
    if merged:
        print(f"{merged:,} orders on the same day as another by the same customer were joined into one.")
    groups, segments, young = defaultdict(list), defaultdict(list), 0
    for who, days in people.items():
        dates = sorted(days)
        if dates[0] + timedelta(args.days) > today:
            young += 1
            continue
        back = len(dates) > 1 and (dates[1] - dates[0]).days <= args.days
        groups[dates[0].strftime("%Y-%m")].append(back)
        if by:
            segments[first_row[who][1].get(by) or "(empty)"].append(back)
    print(f"\nBOUGHT AGAIN within {args.days} days, by month of the first order")
    if young:
        print(f"  {young:,} customers are too new to judge and left out.")
    if not groups:
        print("  Nobody has had that long yet. Use fewer --days.")

    def line(name, hits):
        low, high = g.wilson(sum(hits), len(hits), 0.9)
        print(f"  {name[:22]:<23}{pct(sum(hits) / len(hits), 0):>4} of {len(hits):,} (range {pct(low, 0)} to {pct(high, 0)})"
              + ("  thin" if len(hits) < THIN else ""))
    for name in sorted(groups):
        line(name, groups[name])
    if segments:
        print(f"\nBY {by.upper()} of the first order")
        for name, hits in sorted(segments.items(), key=lambda kv: -len(kv[1])):
            line(name, hits)
        full = {k: v for k, v in segments.items() if len(v) >= THIN}
        if len(full) > 1:
            best, low = (f(full, key=lambda k: sum(full[k]) / len(full[k])) for f in (max, min))
            pairs = len(full) * (len(full) - 1) / 2
            p = min(1.0, g.compare_rates(sum(full[best]), len(full[best]), sum(full[low]), len(full[low])) * pairs)
            print(f"  {best} against {low}: " + (f"a real gap (p = {p_text(p)})." if p < 0.05 else f"could be chance (p = {p_text(p)}).")
                  + " It may come from who buys it, so test before you push it on everyone.")
    gaps = [(b - a).days for p in people.values() for a, b in zip(sorted(p), sorted(p)[1:])]
    if len(gaps) >= 10:
        cuts = statistics.quantiles(gaps, n=10, method="inclusive")
        late = sum(1 for p in people.values() if (today - max(p)).days > cuts[7])
        print(f"\nTIME BETWEEN ORDERS: half come back within {statistics.median(gaps):.0f} days, 8 in 10 within {cuts[7]:.0f}.")
        print(f"  {late:,} of {len(people):,} customers have been quiet for longer than that.")
        print("  This looks only at people who did come back, and recent buyers had less time, so the true gap is longer.")


def offer(args):
    for name in ("margin", "discount", "extra"):
        if not 0 < getattr(args, name) <= 1:
            raise InputError(f"--{name} is a share between 0 and 1")
    if min(args.monthly, args.months, args.stay) <= 0:
        raise InputError("--monthly, --months and --stay must be above zero")
    if args.stay < args.months:
        raise InputError("--stay counts from the offer, so it cannot be shorter than --months")
    cost = args.monthly * args.discount * args.months
    saved = args.monthly * args.margin * args.stay - cost
    print("OFFER TO SOMEONE WHO IS LEAVING")
    print(f"  Discount given to one person: {money(cost)}")
    print(f"  Gross profit from one person who really was leaving and now stays {args.stay:g} months: {money(saved)}")
    if saved <= 0:
        print("\nVERDICT: LOSES MONEY even on people it really saves. Make it smaller or shorter.")
        return
    each = args.extra * saved - (1 - args.extra) * cost
    even = cost / (saved + cost)
    print(f"  Per person who takes it, if {pct(args.extra, 0)} of them would really have left: {money(each)}")
    print(f"\nVERDICT: {'WORTH A TEST' if each > 0 else 'LOSES MONEY'}. It breaks even if {pct(even, 0)} of the people who take it would really have left.")
    print("  Nobody knows that share without a test. Show the offer to a random half of the people who start to cancel.")
    print("  This leaves out people who learn to press cancel to get the discount.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    c = commands.add_parser("subs", help="customers who pay every month or year")
    c.add_argument("file")
    c.add_argument("--as-of", required=True, help="the day the export was made")
    c.add_argument("--margin", type=float, default=1, help="gross margin, 0.70 for 70%%")
    c.add_argument("--by", help="column to split by, such as plan")
    c.add_argument("--at-month", type=int, choices=(1, 2, 3, 6, 12, 24), default=3, help="compare groups after this many months (default 3)")
    c.set_defaults(run=subs)
    c = commands.add_parser("orders", help="customers who buy when they want")
    c.add_argument("file")
    c.add_argument("--as-of", required=True, help="the day the export was made")
    c.add_argument("--days", type=int, default=90, help="time each customer gets to come back (default 90)")
    c.add_argument("--by", help="column to split by, read from the first order")
    c.set_defaults(run=orders)
    c = commands.add_parser("offer", help="is a discount for people who cancel worth it")
    c.add_argument("--monthly", type=float, required=True, help="what they pay a month")
    c.add_argument("--margin", type=float, required=True, help="gross margin, 0.70 for 70%%")
    c.add_argument("--discount", type=float, required=True, help="0.50 for half price")
    c.add_argument("--months", type=float, required=True, help="months the discount lasts")
    c.add_argument("--stay", type=float, required=True, help="months a saved customer stays, counted from the offer")
    c.add_argument("--extra", type=float, default=0.5, help="share of takers who would really have left (assumption, default 0.5)")
    c.set_defaults(run=offer)
    args = parser.parse_args()
    try:
        args.run(args)
    except InputError as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
