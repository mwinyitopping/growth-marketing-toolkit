#!/usr/bin/env python3
"""Find the page, device or form field that costs you the most, and whether you can test a fix.

Commands (add -h after any of them for its options):
  pages  rank pages and devices by what closing the gap is worth
  form   find the field where people give up

CSV for pages, one row per page and device:
  page,type,device,visitors,conversions and optionally value
  type        pages with the same job, such as product, landing, pricing, demo
  value       worth of one conversion on that page. Or use --value for all

CSV for form, fields in order:
  field,reached,completed and optionally errors
  reached     people who got to the field
  completed   people who filled it in and moved on
  errors      people who saw an error message there

Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import math
import sys
from collections import defaultdict

import growth_common as g
from growth_common import InputError, money, p_text, pct


def load_pages(path, value):
    rows, columns = g.read_rows(path, ("page", "type", "device", "visitors", "conversions"), ("value",))
    if "value" not in columns and value is None:
        raise InputError("add a value column, or --value for the worth of one conversion")
    out, seen = [], set()
    for row in rows:
        where, key = row["line"], (row["page"], row["device"].lower())
        if key in seen:
            raise InputError(f"{where}: {row['page']} on {row['device']} appears twice")
        seen.add(key)
        n, x = g.number(row["visitors"], where + " visitors"), g.number(row["conversions"], where + " conversions")
        if n % 1 or x % 1 or x > n:
            raise InputError(f"{where}: use whole people, with conversions no higher than visitors")
        if not n:
            continue
        worth = g.number(row.get("value", ""), where + " value", allow_blank=True)
        if worth is None:
            worth = value
        if worth is None:
            raise InputError(f"{where}: no value")
        out.append({"page": row["page"], "type": row["type"].lower(), "device": row["device"].lower(),
                    "n": int(n), "x": int(x), "value": worth})
    return out


def pages(args, s):
    rows = load_pages(args.file, args.value)
    if args.weeks <= 0:
        raise InputError("--weeks must be above zero")
    level = s["alpha"] / len(rows)
    print("WHERE PAGES LOSE MONEY")
    print(f"{len(rows)} page and device rows over {args.weeks:g} weeks. Each is compared with your own similar pages, "
          "not with an industry average.\n")

    # A device gap on one page, compared with the gap the same devices show on other pages
    by_page = defaultdict(dict)
    for r in rows:
        by_page[r["page"]][r["device"]] = r
    broken, flagged = [], set()
    for page, devices in by_page.items():
        for name, r in devices.items():
            for other, base in devices.items():
                if name == other or not base["x"]:
                    continue
                peers = [d for p, d in by_page.items() if p != page and name in d and other in d]
                mine = sum(d[name]["x"] for d in peers), sum(d[name]["n"] for d in peers)
                theirs = sum(d[other]["x"] for d in peers), sum(d[other]["n"] for d in peers)
                if len(peers) < 2 or not mine[0] or not theirs[0]:
                    continue
                usual = (mine[0] / mine[1]) / (theirs[0] / theirs[1])
                expected = base["x"] / base["n"] * usual
                if expected >= 1 or r["x"] / r["n"] > 0.6 * expected:
                    continue
                error = math.sqrt(1 / max(r["x"], 0.5) + 1 / base["x"] + 1 / mine[0] + 1 / theirs[0])
                p = g.two_sided_p(math.log(max(r["x"], 0.5) / r["n"] / expected) / error)
                if p < level:
                    broken.append((r["n"] * (expected - r["x"] / r["n"]) * r["value"] / args.weeks, r, other, expected, p))
    broken.sort(key=lambda b: -b[0])
    done = set()
    for loss, r, other, expected, p in broken:
        if (r["page"], r["device"]) in done:
            continue
        done.add((r["page"], r["device"]))
        flagged.add((r["page"], r["device"]))
        if len(done) == 1:
            print("LIKELY BROKEN. Fix these now, no test needed")
        print(f"  {r['page']} on {r['device']}: {pct(r['x'] / r['n'], 2)}. Its {other} rate and your other pages point to "
              f"{pct(expected, 2)} (p {p_text(p)}).\n    Costs about {money(loss)} a week. Open it on a real {r['device']} and "
              "complete the whole journey before changing any words.")
    if done:
        print()

    groups = defaultdict(list)
    for r in rows:
        groups[r["type"], r["device"]].append(r)
    gaps, alone, chance = [], [], []
    for r in rows:
        if (r["page"], r["device"]) in flagged:
            continue
        peers = [p for p in groups[r["type"], r["device"]] if p is not r and (p["page"], p["device"]) not in flagged]
        if len(peers) < 2:
            alone.append(r)
            continue
        px, pn = sum(p["x"] for p in peers), sum(p["n"] for p in peers)
        if px / pn <= r["x"] / r["n"]:
            continue
        p = g.compare_rates(r["x"], r["n"], px, pn)
        gain = r["n"] * (px / pn - r["x"] / r["n"]) * r["value"] / args.weeks
        (gaps if p < level else chance).append((gain, r, px / pn, p))
    gaps.sort(key=lambda x: -x[0])
    print("BELOW YOUR OWN SIMILAR PAGES, by what closing the gap is worth")
    if not gaps:
        print("  None beyond chance.")
    for i, (gain, r, peer, p) in enumerate(gaps[:8], 1):
        rate, weekly = r["x"] / r["n"], r["n"] / args.weeks
        print(f"  {i}. {r['page']} on {r['device']}: {pct(rate, 2)} against {pct(peer, 2)}. "
              f"Up to {money(gain)} a week (p {p_text(p)}).")
        print("     " + test_advice(rate, weekly, s))
    print("  This is a ceiling. Pages get different visitors, so check the traffic source and the search intent before blaming the page.")
    worst = max(chance, key=lambda x: x[2] / max(1e-9, x[1]["x"] / x[1]["n"]), default=None)
    if worst:
        r = worst[1]
        print(f"\nDo not chase: {len(chance)} more are lower, but could be chance. The lowest looking is {r['page']} on {r['device']}, "
              f"{pct(r['x'] / r['n'], 2)} from only {r['x']} conversions.")
    if alone:
        print(f"Not compared, because fewer than 3 pages share their type and device: {', '.join(sorted({r['page'] for r in alone})[:5])}")


def test_advice(rate, weekly, s):
    if not rate:
        return "No conversions, so there is no rate to test against. Fix the obvious problem or change the offer."
    reach = g.smallest_lift(rate, weekly * s["max_weeks"] / 2, s["alpha"], s["power"])
    if reach is None or reach > 0.5:
        return ("TOO SMALL TO TEST" + (f": in {int(s['max_weeks'])} weeks you would only see a {pct(reach, 0)} lift" if reach else "")
                + ". Watch 5 people use it, make one bold fix, and log it as a judgment call.")
    return (f"TESTABLE: in {int(s['max_weeks'])} weeks you could catch a lift of {pct(reach, 0)} or more. "
            "Size the exact test with growth-measure.")


def form(args, s):
    rows, columns = g.read_rows(args.file, ("field", "reached", "completed"), ("errors",))
    if len(rows) < 2:
        raise InputError("needs at least 2 fields")
    fields = []
    for row in rows:
        reached, completed = (g.number(row[k], f"{row['line']} {k}") for k in ("reached", "completed"))
        errors = g.number(row.get("errors", ""), row["line"] + " errors", allow_blank=True) or 0
        if not reached or completed > reached or errors > reached:
            raise InputError(f"{row['line']}: completed and errors cannot be higher than reached, and reached cannot be zero")
        fields.append((row["field"], reached, completed, errors))
    for a, b in zip(fields, fields[1:]):
        if b[1] > a[1]:
            raise InputError(f"{b[0]} was reached by more people than {a[0]}. Put fields in the order people see them")
    start, end = fields[0][1], fields[-1][2]
    if not end:
        raise InputError("nobody finished the form, so it is probably broken. Try it yourself first")
    print("WHERE THE FORM LOSES PEOPLE")
    print(f"{start:,.0f} started, {end:,.0f} finished ({pct(end / start)}).\n")
    print(f"{'Field':<24}{'Reached':>9}{'Quit here':>11}{'Quit rate':>11}{'Errors':>8}{'If halved':>12}")
    table = []
    for i, (name, reached, completed, errors) in enumerate(fields):
        onward = fields[i + 1][1] if i + 1 < len(fields) else completed
        quit_rate = 1 - onward / reached
        gain = end * ((1 - quit_rate / 2) / (1 - quit_rate) - 1) if quit_rate < 1 else 0
        table.append((gain, name, reached, reached - onward, quit_rate, errors / reached))
        print(f"{name[:23]:<24}{reached:>9,.0f}{reached - onward:>11,.0f}{pct(quit_rate):>11}{pct(errors / reached, 0):>8}{gain:>+12,.0f}")
    top = sorted(table, reverse=True)
    gain, name, reached, lost, quit_rate, errors = top[0]
    print(f"\nStart with: {name}. Halving its quit rate would bring about {gain:,.0f} more finished forms"
          + (f", worth {money(gain * args.value)}." if args.value else "."))
    if errors >= 0.1:
        print(f"{pct(errors, 0)} of people see an error there. That points to a broken or fussy rule. Fix the rule before removing the field.")
    if len(top) > 1 and top[1][0] > 0:
        second = top[1]
        print(f"Next: {second[1]}. {second[3]:,.0f} people quit there ({pct(second[4])}). Halving that would bring about {second[0]:,.0f} more.")
    else:
        print("Few people see an error there, so they are choosing to stop. Ask later, make it optional, or say why you need it.")
    print("Before you remove a field, ask who uses the answer. If sales qualifies leads with it, count qualified leads, not forms.")
    print("People who quit at a later field already cleared the earlier ones, so do not compare a long form with a short one from this table.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    c = commands.add_parser("pages", help="rank pages and devices")
    c.add_argument("file")
    c.add_argument("--weeks", type=float, required=True, help="weeks the data covers")
    c.add_argument("--value", type=float, help="gross profit of one conversion")
    c.set_defaults(run=pages)
    c = commands.add_parser("form", help="find the field where people quit")
    c.add_argument("file")
    c.add_argument("--value", type=float, help="worth of one finished form")
    c.set_defaults(run=form)
    args = parser.parse_args()
    try:
        args.run(args, g.settings())
    except InputError as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
