#!/usr/bin/env python3
"""Judge emails by money and list health instead of opens.

Usage: python3 email_check.py sends.csv --margin 0.6 --subscriber-value 8

sends.csv, one row per email, or per email and audience:
  name,kind,delivered,clicks,conversions,unsubscribes,complaints
  and optionally audience, opens, bounces, revenue
  kind        flow (sent by a trigger, such as a welcome) or campaign (sent to a list)
  audience    who got it, such as active or lapsed
  complaints  people who pressed spam
  revenue     in money. Without it, use --value for the worth of one conversion

Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import sys
from collections import defaultdict

import growth_common as g
from growth_common import InputError, money, pct


def load(path, value):
    rows, columns = g.read_rows(path, ("name", "kind", "delivered", "clicks", "conversions", "unsubscribes", "complaints"),
                                ("audience", "opens", "bounces", "revenue"))
    if "revenue" not in columns and value is None:
        raise InputError("add a revenue column, or --value for the worth of one conversion")
    out = []
    for row in rows:
        kind = row["kind"].lower()
        if kind not in ("flow", "campaign"):
            raise InputError(f"{row['line']}: kind is flow or campaign")
        item = {"name": row["name"], "kind": kind, "audience": row.get("audience", "")}
        for field in ("delivered", "clicks", "conversions", "unsubscribes", "complaints", "opens", "bounces"):
            item[field] = g.number(row.get(field, ""), f"{row['line']} {field}",
                                   allow_blank=field in ("opens", "bounces")) or 0
        if not item["delivered"]:
            raise InputError(f"{row['line']}: delivered is zero")
        if any(item[f] > item["delivered"] for f in ("conversions", "unsubscribes", "complaints", "opens")):
            raise InputError(f"{row['line']}: a count is higher than delivered. Use unique people, not totals")
        money_in = g.number(row.get("revenue", ""), row["line"] + " revenue", allow_blank=True)
        item["revenue"] = money_in if money_in is not None else item["conversions"] * (value or 0)
        out.append(item)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file")
    parser.add_argument("--margin", type=float, default=1, help="gross margin, 0.60 for 60%%")
    parser.add_argument("--value", type=float, help="worth of one conversion, if there is no revenue column")
    parser.add_argument("--subscriber-value", type=float,
                        help="future gross profit you expect from one subscriber who stays")
    args = parser.parse_args()
    try:
        if not 0 < args.margin <= 1:
            raise InputError("--margin is a share between 0 and 1")
        run(args, g.settings())
    except InputError as error:
        sys.exit(f"Error: {error}")


def run(args, s):
    rows = load(args.file, args.value)
    lose = args.subscriber_value or 0

    def net(r):
        return r["revenue"] * args.margin - lose * (r["unsubscribes"] + r["complaints"])

    def label(r):
        return r["name"] + (f" ({r['audience']})" if r["audience"] else "")

    target, limit = s["spam_target"], s["spam_limit"]
    sent, spam = sum(r["delivered"] for r in rows), sum(r["complaints"] for r in rows)
    print("EMAIL CHECK")
    print(f"{len(rows)} rows, {sent:,.0f} delivered, {money(sum(r['revenue'] for r in rows))} revenue\n")

    rate = spam / sent
    print("LIST HEALTH")
    state = "OVER THE LIMIT" if rate >= limit else "WARNING" if rate >= target else "Fine"
    print(f"  Spam complaints: {pct(rate, 3)}. {state}. Google says stay under {pct(target, 2)} and never reach {pct(limit, 2)}.")
    worst = sorted((r for r in rows if g.poisson_range(r["complaints"], 0.9)[0] / r["delivered"] > target),
                   key=lambda r: -r["complaints"])
    for r in worst[:4]:
        print(f"  - {label(r)}: {pct(r['complaints'] / r['delivered'], 2)}, and {pct(r['complaints'] / spam, 0)} of all complaints "
              f"from {pct(r['delivered'] / sent, 0)} of email.")
    if worst:
        names = {id(r) for r in worst}
        rest = [r for r in rows if id(r) not in names]
        if rest:
            clean = sum(r["complaints"] for r in rest) / sum(r["delivered"] for r in rest)
            print(f"    Without {'it' if len(worst) == 1 else 'these'}, your rate would be {pct(clean, 3)}.")
    print("  Your email tool may not see Gmail complaints. Check Google Postmaster Tools for the rate Gmail uses.")
    bounced = sum(r["bounces"] for r in rows)
    if bounced:
        share = bounced / (sent + bounced)
        print(f"  Bounces: {pct(share)}." + (" High. Clean the list, and check where new addresses come from." if share > 0.02 else ""))

    print("\nWHAT EACH EMAIL IS WORTH, per 1,000 delivered")
    print(f"{'Email':<34}{'Kind':<10}{'Clicks':>7}{'Orders':>8}{'Range':>14}{'Leave':>7}{'Spam rate':>11}{'Net':>9}{'Net total':>11}")
    ranked = sorted(rows, key=lambda r: -net(r) / r["delivered"])
    for r in ranked:
        k = 1000 / r["delivered"]
        low, high = g.poisson_range(r["conversions"], 0.9)
        leave = r["unsubscribes"] + r["complaints"]
        print(f"{label(r)[:33]:<34}{r['kind']:<10}{r['clicks'] * k:>7.1f}{r['conversions'] * k:>8.1f}"
              f"{f'{low * k:.1f} to {high * k:.1f}':>14}{leave * k:>7.1f}{pct(r['complaints'] / r['delivered'], 2):>11}{money(net(r) * k):>9}{money(net(r)):>11}")
    print("  Net is gross profit" + (f" minus {money(lose)} for each person who left." if lose else
          ". Add --subscriber-value to count what people leaving costs you."))
    if lose:
        thin = [(lose * (r["unsubscribes"] + r["complaints"]) / (r["revenue"] * args.margin), r)
                for r in rows if net(r) > 0 and r["revenue"]]
        if thin:
            print("  Share of its credited sales that the email must really cause to pay for the people who left:")
            for share, r in sorted(thin, key=lambda x: -x[0])[:4]:
                print(f"  - {label(r)}: {pct(share, 0)}")
    bad, close = [], []
    for r in ranked:
        if net(r) < 0:
            # Would it still lose money if its few conversions had been a lucky or unlucky draw?
            high = g.poisson_range(r["conversions"], 0.9)[1] / r["conversions"] if r["conversions"] else 0
            (close if high and net(r) + r["revenue"] * args.margin * (high - 1) > 0 else bad).append(r)
    if bad:
        print("  LOSES MONEY once you count people leaving:")
        for r in bad:
            even = r["revenue"] * args.margin / (r["unsubscribes"] + r["complaints"])
            print(f"  - {label(r)}: still loses if a person who left is worth more than {money(even)}")
        print("    Lapsed people are worth less than active ones, so compare that number with your guess for them.")
    if close:
        print("  ABOUT BREAK-EVEN, too few conversions to say: " + "; ".join(label(r) for r in close))

    kinds = defaultdict(lambda: [0.0, 0.0, 0])
    for r in rows:
        kinds[r["kind"]][0] += r["delivered"]
        kinds[r["kind"]][1] += net(r)
        kinds[r["kind"]][2] += 1
    if len(kinds) == 2:
        flow, blast = kinds["flow"], kinds["campaign"]
        everything = flow[1] + blast[1]
        if everything > 0 and blast[1] > 0:
            print(f"\nFlows are {pct(flow[0] / sent, 0)} of email and {pct(flow[1] / everything, 0)} of net profit. "
                  f"Per email they earn {flow[1] / flow[0] / (blast[1] / blast[0]):.1f} times what campaigns do.")
        print("  Some of that is timing: flows reach people who were about to buy. Hold out a random 10% to see what they add.")

    opened = [r for r in rows if r["opens"]]
    if len(opened) > 2:
        by_opens = max(opened, key=lambda r: r["opens"] / r["delivered"])
        place = ranked.index(by_opens) + 1
        print(f"\nBest open rate: {label(by_opens)}, {pct(by_opens['opens'] / by_opens['delivered'], 0)}. "
              f"It ranks {place} of {len(ranked)} on net profit.")
        print("  Do not pick winners on opens. Apple Mail loads images in the background whether or not a person opens the email.")


if __name__ == "__main__":
    main()
