#!/usr/bin/env python3
"""Add up spend and customers for each campaign idea, across every channel.

  python3 ideas.py spend.csv customers.csv --margin 0.7

spend.csv: spend, and the ID in a column called idea, or inside a name in one of
  the columns ad, ad_group, ad_set, asset_group, campaign, name
customers.csv: idea,customer and optionally revenue
  one row per lead or order. customer is yes or no. Write unknown if there is no ID.

An ID looks like idea014. Use the same start dates in both files, and leave out
leads that are too recent to have bought.
Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import re
import sys
from collections import defaultdict

import growth_common as g
from growth_common import InputError

NAMES = ("ad", "ad_group", "ad_set", "asset_group", "campaign", "name")
ID = re.compile(r"(?<![a-z0-9])idea\d{3,}(?!\d)")
NEARLY = re.compile(r"(?<![a-z])idea[\s_-]*\d+")


def ids(text):
    return sorted(set(ID.findall(text.lower())))


def answer(row, column):
    text = row[column].lower()
    if text in ("yes", "y", "true", "1", "won"):
        return True
    if text in ("no", "n", "false", "0", "", "lost", "open"):
        return False
    raise InputError(f"{row['line']}: {column} must be yes or no, not '{row[column]}'")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("spend", help="CSV: spend, and idea or a name that holds the ID")
    parser.add_argument("customers", help="CSV: idea,customer and optionally revenue")
    parser.add_argument("--margin", type=float, help="gross margin, 0.7 for 70%%. Needs the revenue column")
    args = parser.parse_args()
    try:
        run(args)
    except InputError as error:
        sys.exit(f"Error: {error}")


def run(args):
    if args.margin is not None and not 0 < args.margin <= 1:
        raise InputError("--margin must be above 0 and no more than 1, such as 0.7 for 70%")
    confidence = g.settings()["cpa_range"]
    spend, no_id, odd = defaultdict(float), 0.0, []
    rows, columns = g.read_rows(args.spend, ("spend",), ("idea",) + NAMES)
    places = [c for c in ("idea",) + NAMES if c in columns]
    if not places:
        raise InputError(f"{args.spend}: add a column called idea, or one of {', '.join(NAMES)}")
    for row in rows:
        amount = g.number(row["spend"], f"{row['line']}, spend")
        # The most exact place that holds an ID wins: the ad before the campaign.
        found = next((ids(row[c]) for c in places if ids(row[c])), [])
        if len(found) > 1:
            raise InputError(f"{row['line']}: {' and '.join(found)} in one name. Its spend cannot be split. Use the export by ad")
        if found:
            spend[found[0]] += amount
        else:
            no_id += amount
            odd += [m for c in places for m in NEARLY.findall(row[c].lower())]
    leads, won, revenue = defaultdict(int), defaultdict(int), defaultdict(float)
    rows, columns = g.read_rows(args.customers, ("idea", "customer"), ("revenue",))
    if args.margin and "revenue" not in columns:
        raise InputError(f"{args.customers}: --margin needs a revenue column")
    for row in rows:
        found = ids(row["idea"])
        if len(found) > 1:
            raise InputError(f"{row['line']}: two IDs on one person. Keep the first idea")
        name = found[0] if found else "unknown"
        if not found and row["idea"].lower() not in ("", "unknown"):
            odd.append(row["idea"])
        leads[name] += 1
        if answer(row, "customer"):
            won[name] += 1
            if "revenue" in columns:
                revenue[name] += g.number(row["revenue"], f"{row['line']}, revenue", allow_blank=True) or 0

    names = sorted(set(spend) | set(leads) - {"unknown"})
    if not names:
        raise InputError("no ID like idea014 in either file")
    paid = sorted((n for n in names if spend[n] > 0), key=lambda n: (spend[n] / won[n] if won[n] else float("inf"), -spend[n]))
    free = [n for n in names if spend[n] <= 0]
    print(f"{'Idea':<12}{'Spend':>10}{'Leads':>8}{'Customers':>11}{'Cost each':>11}  {f'{confidence:.0%} range':<18}"
          + ("Profit after spend" if args.margin else ""))
    for name in paid + free:
        cost = g.money(spend[name] / won[name]) if won[name] and spend[name] else "-"
        low, high = g.poisson_range(won[name], confidence)
        span = "" if not spend[name] else (f"{g.money(spend[name] / high)} to {g.money(spend[name] / low)}" if low > 0
                                           else f"at least {g.money(spend[name] / high)}")
        profit = g.money(revenue[name] * args.margin - spend[name]) if args.margin else ""
        print(f"{name:<12}{g.money(spend[name]):>10}{leads[name]:>8}{won[name]:>11}{cost:>11}  {span:<18}{profit}")

    print()
    if len(paid) > 1 and won[paid[0]]:
        best = paid[0]
        for other in paid[1:]:
            p = g.rate_change_p(won[best], spend[best], won[other], spend[other])
            # Several ideas are compared with the best one, so each needs stronger evidence.
            clear = p * (len(paid) - 1) < 1 - confidence
            print(f"{best} against {other}: " + ("a real gap in cost per customer" if clear else "could be chance. Do not stop either on this alone"))
    if free:
        print(f"No spend found for: {', '.join(free)}. Fine for email or social. Otherwise the ID is missing from the ad name.")
    total = sum(spend.values()) + no_id
    if no_id:
        print(f"SPEND WITHOUT AN ID: {g.money(no_id)}, {g.pct(no_id / total, 0)} of the total")
    if leads["unknown"]:
        everyone, sold = sum(leads.values()), sum(won.values())
        print(f"UNKNOWN: {leads['unknown']} of {everyone} leads and {won['unknown']} of {sold} customers have no ID. Do not guess them.")
        if len(paid) > 1 and won[paid[0]]:
            best = spend[paid[0]] / won[paid[0]]
            flips = [n for n in paid[1:] if spend[n] / (won[n] + won["unknown"] or float("inf")) < best]
            if flips:
                print(f"  If they all belonged to one idea, {' or '.join(flips)} could beat {paid[0]}. Fix the gap before you rank them.")
    if odd:
        print(f"NOT READ AS AN ID: {', '.join(sorted(set(odd)))}. Write it like idea014: small letters, three digits, no space.")
    print("An ID shows which idea's link or page a person came through. It does not prove the idea caused the sale.")


if __name__ == "__main__":
    main()
