#!/usr/bin/env python3
"""Find the first-weeks step that loses new customers, and the step that goes with staying.

Usage: python3 onboarding.py signups.csv --steps connected,first_audit,invited --as-of 2026-12-08

signups.csv, one row per new customer. In B2B that is a company, not a person:
  id          a label or number, never a name or an email
  signed_up   date, as 2026-10-31
  one column per step, with the date it was first done, or empty
  left        optional: the date they cancelled or stopped, or empty if they are still here
  any other column can be used with --by, such as plan or channel

A step counts only if it was done within --days of signing up, so every signup gets the same
time. Signups too recent to have had that time are left out.
Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import statistics
import sys
from collections import defaultdict
from datetime import timedelta

import growth_common as g
from growth_common import InputError, money, p_text, pct

THIN = 30  # house rule: a group smaller than this is only a hint


def load(path, steps, by, today):
    rows, columns = g.read_rows(path, ("id", "signed_up", *steps), ("left",))
    if by and by not in columns:
        raise InputError(f"{path}: there is no column '{by}'")
    seen, out = {}, []
    for row in rows:
        where = row["line"]
        if not row["id"]:
            raise InputError(f"{where}: id is empty")
        if row["id"] in seen:
            raise InputError(f"{where}: '{row['id']}' is already on {seen[row['id']]}. Keep one row per customer")
        seen[row["id"]] = where
        start = g.day(row["signed_up"], where + " signed_up")
        if start > today:
            raise InputError(f"{where}: signed up after --as-of")
        item = {"start": start, "done": {}, "group": (row.get(by) or "(empty)") if by else ""}
        for name in (*steps, "left"):
            if not row.get(name):
                continue
            when = g.day(row[name], f"{where} {name}")
            if when < start:
                raise InputError(f"{where}: {name} is before signed_up")
            if when > today:
                if name == "left":
                    continue  # still a customer today
                raise InputError(f"{where}: {name} is after --as-of")
            if name == "left":
                item["left"] = when
            else:
                item["done"][name] = (when - start).days
        out.append(item)
    return out, "left" in columns


def did(item, step, days):
    return step in item["done"] and item["done"][step] <= days


def span(x, n):
    low, high = g.wilson(x, n, 0.9)
    return f"{pct(low, 0)} to {pct(high, 0)}"


def steps_report(ready, steps, days):
    print(f"\nSTEPS, done within {days} days of signing up")
    print(f"{'Step':<24}{'Did it':>8}{'Share':>8}{'Lost here':>11}{'Usual day':>11}")
    print(f"{'signed up':<24}{len(ready):>8,}{'100%':>8}")
    before, losses, loose = ready, [], []
    for step in steps:
        those = [r for r in ready if did(r, step, days)]
        kept = [r for r in before if did(r, step, days)]
        lost = len(before) - len(kept)
        losses.append((lost, step, len(before)))
        if those and before is not ready and (len(those) - len(kept)) / len(those) > 0.1:
            loose.append(step)
        usual = f"{statistics.median(r['done'][step] for r in those):.0f}" if those else "-"
        print(f"{step[:23]:<24}{len(those):>8,}{pct(len(those) / len(ready), 0):>8}{lost:>11,}{usual:>11}")
        before = kept
    print("  Lost here: did every step before this one, but not this one. Usual day: half are done by then.")
    worst = max(losses, key=lambda x: x[0])
    if worst[0]:
        print(f"  BIGGEST LOSS: {worst[1]}. {worst[0]:,} of {worst[2]:,} who got that far stop there ({pct(worst[0] / worst[2], 0)}).")
    if loose:
        print(f"  ORDER NOT FIXED: many people do {', '.join(loose)} without the step before it. Read the Share column there, not Lost here.")
    late = [(sum(1 for r in ready if s in r["done"] and not did(r, s, days)), s) for s in steps]
    for count, step in late:
        if count >= 0.1 * len(ready):
            print(f"  LATE: {count:,} do {step} after day {days}. They are counted as not done.")


def months_report(ready, steps, days):
    months = defaultdict(list)
    for r in ready:
        months[r["start"].strftime("%Y-%m")].append(r)
    names = sorted(months)
    if len(names) < 2:
        return
    print("\nBY SIGNUP MONTH: share of those who did the step before that also did this one")
    print("  " + f"{'':<9}{'Signups':>8}" + "".join(f"{s[:17]:>19}" for s in steps))
    table = {}
    for month in names:
        before, cells = months[month], []
        for step in steps:
            kept = [r for r in before if did(r, step, days)]
            cells.append((len(kept), len(before)))
            before = kept
        table[month] = cells
        print(f"  {month:<9}{len(months[month]):>8,}" + "".join(f"{pct(x / n, 0) if n else '-':>19}" for x, n in cells))
    # Try every place to cut the months in two, for every step, and correct the p-value for having looked that often.
    looks, found = len(steps) * (len(names) - 1), []
    for k, step in enumerate(steps):
        best = None
        for i in range(1, len(names)):
            x0, n0 = (sum(table[m][k][j] for m in names[:i]) for j in (0, 1))
            x1, n1 = (sum(table[m][k][j] for m in names[i:]) for j in (0, 1))
            if min(n0, n1) < THIN:
                continue
            p = g.compare_rates(x1, n1, x0, n0) * looks
            if p < 0.05 and (best is None or p < best[0]):
                best = (p, names[i], x0 / n0, x1 / n1)
        if best:
            found.append((step, best))
    for step, (p, month, old, new) in found:
        print(f"  CHANGED: {step}, from about {month}. {pct(old, 0)} before, {pct(new, 0)} since (p = {p_text(p)}). "
              "Ask what changed then: the product, the form, or who signs up.")
    if not found:
        print("  No clear change between months.")


def groups_report(ready, by, last, days):
    groups = defaultdict(list)
    for r in ready:
        groups[r["group"]].append(r)
    print(f"\nBY {by.upper()}: share that did {last} within {days} days")
    for name, rows in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        hits = sum(did(r, last, days) for r in rows)
        print(f"  {name[:24]:<25}{pct(hits / len(rows), 0):>5} of {len(rows):,} (range {span(hits, len(rows))})" + ("  thin" if len(rows) < THIN else ""))


def staying_report(people, steps, days, keep, today, value):
    known = [r for r in people if r["start"] + timedelta(keep) <= today]
    gone = [r for r in known if "left" in r and (r["left"] - r["start"]).days <= days]
    rest = [r for r in known if not ("left" in r and (r["left"] - r["start"]).days <= days)]
    print(f"\nSTAYING: still here {keep} days after signing up")
    if not known:
        print(f"  Too early. No signup is {keep} days old yet.")
        return
    stay = lambda r: "left" not in r or (r["left"] - r["start"]).days > keep
    total = sum(map(stay, known))
    print(f"  {pct(total / len(known), 0)} of {len(known):,} (range {span(total, len(known))})")
    if gone:
        print(f"  {len(gone):,} left in the first {days} days. They had less time to do any step, so they are not in the table below.")
    if not rest:
        return
    print(f"  {'Step':<24}{'Did it, stayed':>18}{'Did not, stayed':>18}{'Gap':>7}{'Range of the gap':>20}")
    clear = []
    for step in steps:
        yes, no = [r for r in rest if did(r, step, days)], [r for r in rest if not did(r, step, days)]
        if not yes or not no:
            print(f"  {step[:23]:<24}  everyone did the same, so it cannot be compared")
            continue
        x1, x0 = sum(map(stay, yes)), sum(map(stay, no))
        low, high = g.difference_range(x1, len(yes), x0, len(no), 1 - 0.1 / len(steps))
        gap = x1 / len(yes) - x0 / len(no)
        thin = min(len(yes), len(no)) < THIN
        a, b = f"{pct(x1 / len(yes), 0)} of {len(yes):,}", f"{pct(x0 / len(no), 0)} of {len(no):,}"
        limits = f"{low * 100:+.0f} to {high * 100:+.0f}"
        print(f"  {step[:23]:<24}{a:>18}{b:>18}{gap * 100:>+7.0f}{limits:>20}" + ("  thin" if thin else ""))
        if low > 0 and not thin:
            clear.append((gap, len(no), step))
    print("  Gap is in percentage points.")
    if not clear:
        print("  No step clearly goes with staying.")
        return
    gap, missed, step = max(clear)
    print(f"  STRONGEST SIGN: {step}. This does not show that it makes people stay. Keen customers do more of everything.")
    print("  Test it: help a random half of new customers do it, and compare how many stay.")
    if value is not None:
        print(f"  At the very most, if the step were the whole reason: {missed:,} people skipped it x {gap * 100:.0f} points x {money(value)} "
              f"= {money(missed * gap * value)}. Expect much less.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file")
    parser.add_argument("--steps", required=True, help="step columns in the usual order, with commas")
    parser.add_argument("--as-of", required=True, help="the day the export was made")
    parser.add_argument("--days", type=int, default=14, help="time each signup gets to do the steps (default 14)")
    parser.add_argument("--stay-days", type=int, default=60, help="call it staying after this many days (default 60)")
    parser.add_argument("--by", help="column to split by, such as plan")
    parser.add_argument("--value", type=float, help="gross profit from one customer who stays")
    args = parser.parse_args()
    try:
        steps = [s.strip().lower() for s in args.steps.split(",") if s.strip()]
        if not steps or len(set(steps)) != len(steps) or set(steps) & {"id", "signed_up", "left"}:
            raise InputError("--steps needs the names of the step columns, each once")
        if not 1 <= args.days < args.stay_days:
            raise InputError("--days must be at least 1 and shorter than --stay-days")
        if args.value is not None and args.value <= 0:
            raise InputError("--value must be above zero")
        today, by = g.day(args.as_of, "--as-of"), args.by.strip().lower() if args.by else None
        people, has_left = load(args.file, steps, by, today)
        ready = [r for r in people if r["start"] + timedelta(args.days) <= today]
        print("ONBOARDING")
        print(f"{len(people):,} signups. {len(ready):,} have had their full {args.days} days, {len(people) - len(ready):,} are too recent and left out.")
        if not ready:
            raise InputError(f"no signup is {args.days} days old yet")
        steps_report(ready, steps, args.days)
        months_report(ready, steps, args.days)
        if by:
            groups_report(ready, by, steps[-1], args.days)
        if has_left:
            staying_report(people, steps, args.days, args.stay_days, today, args.value)
        else:
            print("\nNo 'left' column, so this cannot say which step goes with staying.")
    except InputError as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
