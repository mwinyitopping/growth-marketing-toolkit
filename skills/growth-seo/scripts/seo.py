#!/usr/bin/env python3
"""Find which search queries and pages are worth work, using your own click rates.

Usage:
  python3 seo.py read search.csv --brand "acme,acme co"
  python3 seo.py read search.csv --brand acme --values page-values.csv
  python3 seo.py compare search.csv --brand acme

search.csv       query,page,clicks,impressions,position and, for compare, period
                 (previous or current). Position is the average position.
page-values.csv  page,value_per_click. What an average search click on that page is worth

Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import math
import re
import sys
from collections import defaultdict
from statistics import median

import growth_common as g
from growth_common import InputError, money, pct


def load(path, need_period):
    required = ("query", "page", "clicks", "impressions", "position") + (("period",) if need_period else ())
    rows, _ = g.read_rows(path, required, () if need_period else ("period",))
    out, seen = [], set()
    for row in rows:
        where = row["line"]
        period = row.get("period", "").lower() or "current"
        if period not in ("previous", "current"):
            raise InputError(f"{where}: period is previous or current")
        key = (period, row["query"].lower(), row["page"])
        if key in seen:
            raise InputError(f"{where}: this query and page appear twice")
        seen.add(key)
        clicks, views = g.number(row["clicks"], where + " clicks"), g.number(row["impressions"], where + " impressions")
        position = g.number(row["position"], where + " position")
        if clicks > views:
            raise InputError(f"{where}: more clicks than impressions")
        if views and position < 1:
            raise InputError(f"{where}: position starts at 1")
        if views:
            out.append({"period": period, "query": row["query"].lower(), "page": row["page"],
                        "clicks": clicks, "views": views, "position": position})
    return out


def brand_test(text):
    terms = [t.strip().lower() for t in (text or "").split(",") if t.strip()]
    if not terms:
        return lambda query: False
    pattern = re.compile(r"(?<!\w)(" + "|".join(re.escape(t) for t in terms) + r")(?!\w)")
    return lambda query: bool(pattern.search(query))


def click_curve(rows):
    """Your own click rate at each position, forced to fall as position gets worse."""
    pools = defaultdict(lambda: [0.0, 0.0])
    # One huge query should not decide what is normal, so none counts for more than twice the median.
    most = 2 * median(r["views"] for r in rows)
    for r in rows:
        spot = min(20, max(1, round(r["position"])))
        share = min(1.0, most / r["views"])
        pools[spot][0] += r["clicks"] * share
        pools[spot][1] += r["views"] * share
    blocks = []
    for spot in sorted(pools):
        blocks.append([pools[spot][0], pools[spot][1], [spot]])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] < blocks[-1][0] / blocks[-1][1]:
            clicks, views, spots = blocks.pop()
            blocks[-1][0] += clicks
            blocks[-1][1] += views
            blocks[-1][2] += spots
    known = {spot: c / v for c, v, spots in blocks for spot in spots}

    def rate(position):
        position = max(1.0, min(20.0, position))
        below = [k for k in known if k <= position]
        above = [k for k in known if k >= position]
        if not below:
            return known[min(known)]
        if not above:
            return known[max(known)]
        a, b = max(below), min(above)
        return known[a] if a == b else known[a] + (known[b] - known[a]) * (position - a) / (b - a)

    return rate, known, pools


def merge(rows):
    """One line per query: total clicks, and views and position from its best page."""
    groups = defaultdict(list)
    for r in rows:
        groups[r["query"]].append(r)
    out = {}
    for query, items in groups.items():
        top = max(items, key=lambda r: (r["clicks"], r["views"]))
        out[query] = {"clicks": sum(r["clicks"] for r in items), "views": max(r["views"] for r in items),
                      "position": top["position"], "page": top["page"], "items": items}
    return out


def read(args, s):
    rows = [r for r in load(args.file, False) if r["period"] == "current"]
    if not rows:
        raise InputError("no current rows")
    is_brand = brand_test(args.brand)
    brand = [r for r in rows if is_brand(r["query"])]
    other = [r for r in rows if not is_brand(r["query"])]
    values = {}
    if args.values:
        for row in g.read_rows(args.values, ("page", "value_per_click"))[0]:
            values[row["page"]] = g.number(row["value_per_click"], row["line"] + " value_per_click")
    total_clicks = sum(r["clicks"] for r in rows)
    print("SEARCH OPPORTUNITIES")
    print(f"{len(rows):,} query and page rows, {total_clicks:,.0f} clicks.", end=" ")
    if args.brand and total_clicks:
        print(f"{pct(sum(r['clicks'] for r in brand) / total_clicks, 0)} of clicks are searches for your brand. "
              "They are left out below, because those people already know you.")
    else:
        print("\nNo --brand given. Brand searches have very high click rates and will distort everything below.")
    if not other or not sum(r["clicks"] for r in other):
        raise InputError("no clicks outside brand searches, so there is nothing to compare against")
    everyone, known, pools = click_curve(other)
    print("\nYour own click rate by position: " + ", ".join(
        f"{spot}: {pct(known[spot])}" for spot in (1, 2, 3, 5, 8, 10, 15) if spot in known))
    thin = [k for k in (1, 2, 3) if pools[k][1] < 1000] if any(k in pools for k in (1, 2, 3)) else [1, 2, 3]
    if len(thin) == 3:
        print("You have little data in positions 1 to 3, so the gains below are rough.")

    found = []
    for query, q in merge(other).items():
        if q["views"] < s["min_impressions"]:
            continue
        # Judge each query against the others, not against itself.
        rest = [r for r in other if r["query"] != query]
        curve = click_curve(rest)[0] if sum(r["clicks"] for r in rest) else everyone
        now, here = q["clicks"] / q["views"], curve(q["position"])
        worth = values.get(q["page"], 0.0 if values else 1.0)
        if q["position"] <= 10.5:
            _, top = g.wilson(min(q["clicks"], q["views"]), q["views"], 0.95)
            if top < here * 0.75:
                found.append((q["views"] * (here - now) * worth, q["views"] * (here - now), "SNIPPET", query, q,
                              f"clicked {pct(now)}, your normal at position {q['position']:.0f} is {pct(here)}"))
                continue
        if 3.5 < q["position"] <= 20:
            goal = 3 if q["position"] <= 10.5 else 8
            gain = q["views"] * max(0.0, curve(goal) - max(now, here))
            found.append((gain * worth, gain, "CLIMB", query, q,
                          f"position {q['position']:.0f}, sized as if it reached {goal}"))
    found.sort(key=lambda f: -f[0])
    unit = "value" if values else "clicks"
    print(f"\nWORTH THE MOST, by extra {unit} in the same length of time")
    if not found:
        print("  Nothing stands out.")
    for i, (score, gain, kind, query, q, why) in enumerate(found[:args.top], 1):
        if score <= 0:
            break
        amount = f"{money(score)} ({gain:,.0f} clicks)" if values else f"{gain:,.0f} clicks"
        print(f"  {i}. {kind}  \"{query}\"  up to {amount}\n     {q['page']}: {why}")
    print("  SNIPPET: people see it and pass. Check the title, the intent, and what else is on the results page. "
          "An AI answer or a map can take the clicks, and then no title will fix it.")
    print("  CLIMB: people want this and you are close. Improve the page, or link to it from related pages.")
    print("  These are ceilings, not forecasts. Google also shows more searches to pages that rank better.")
    if values:
        missing = sorted({q["page"] for _, _, _, _, q, _ in found if q["page"] not in values})
        if missing:
            print(f"  No value given for {len(missing)} pages, so they count as zero: {', '.join(missing[:3])}")
        by_clicks = max(found, key=lambda f: f[1], default=None)
        if by_clicks and by_clicks is not found[0]:
            print(f"  By clicks alone, \"{by_clicks[3]}\" would come first. It is worth less because of where it lands.")

    print("\nTWO PAGES, SAME SEARCH")
    shown = 0
    for query, q in sorted(merge(other).items(), key=lambda kv: -kv[1]["views"]):
        top = max(r["views"] for r in q["items"])
        rivals = [r for r in q["items"] if r["views"] >= 0.3 * top and r["views"] >= s["min_impressions"]]
        if len(rivals) > 1 and min(r["position"] for r in rivals) > 3:
            shown += 1
            print(f"  \"{query}\": " + ", ".join(f"{r['page']} (position {r['position']:.0f})" for r in rivals))
        if shown == 8:
            break
    print("  Decide which page should win, then merge or link the other to it. Leave it alone if both serve different needs."
          if shown else "  None that hurt.")
    print("\nA Search Console table shows at most 1,000 rows and leaves out rare searches, so totals here are lower than your real ones.")


def compare(args, s):
    rows = load(args.file, True)
    is_brand = brand_test(args.brand)
    sides = {p: [r for r in rows if r["period"] == p] for p in ("previous", "current")}
    if not all(sides.values()):
        raise InputError("compare needs both previous and current rows")
    print("WHAT CHANGED IN SEARCH")
    print("Both periods must be the same length. Compare with the same weeks last year if your demand is seasonal.\n")
    for label, wanted in (("Brand searches", True), ("Everything else", False)):
        old = merge([r for r in sides["previous"] if is_brand(r["query"]) == wanted])
        new = merge([r for r in sides["current"] if is_brand(r["query"]) == wanted])
        if not old and not new:
            continue
        before, after = sum(q["clicks"] for q in old.values()), sum(q["clicks"] for q in new.values())
        print(f"{label}: {before:,.0f} to {after:,.0f} clicks" + (f" ({after / before - 1:+.0%})" if before else ""))
        if wanted:
            continue
        curve, _, _ = click_curve([r for r in sides["previous"] if not is_brand(r["query"])])
        parts = {"demand": 0.0, "rank": 0.0, "clicks": 0.0}
        lost = sum(q["clicks"] for k, q in old.items() if k not in new)
        gained = sum(q["clicks"] for k, q in new.items() if k not in old)
        unsplit, moves = 0.0, []
        for query in old.keys() & new.keys():
            a, b = old[query], new[query]
            if not a["clicks"] or not b["clicks"]:
                unsplit += b["clicks"] - a["clicks"]
                continue
            weight = a["clicks"] if a["clicks"] == b["clicks"] else (
                (b["clicks"] - a["clicks"]) / math.log(b["clicks"] / a["clicks"]))
            demand = weight * math.log(b["views"] / a["views"])
            rank = weight * math.log(max(curve(b["position"]), 1e-9) / max(curve(a["position"]), 1e-9))
            rest = b["clicks"] - a["clicks"] - demand - rank
            parts["demand"] += demand
            parts["rank"] += rank
            parts["clicks"] += rest
            moves.append((b["clicks"] - a["clicks"], query, a, b, demand, rank, rest))
        rows_out = [("Shown more or less often", parts["demand"]), ("Ranking moved", parts["rank"]),
                    ("Clicked more or less at the same rank", parts["clicks"]),
                    ("Searches that appeared", gained), ("Searches that disappeared", -lost),
                    ("Too few clicks to split", unsplit)]
        for name, amount in rows_out:
            if abs(amount) >= 0.5:
                print(f"  {name:<40}{amount:>+10,.0f}")
        print(f"  {'Total':<40}{after - before:>+10,.0f}")
        falls = [r for r in rows_out if r[1] < 0]
        if after < before and falls:
            cause = min(falls, key=lambda r: r[1])[0]
            print("\nMAIN CAUSE: " + {
                "Shown more or less often": "people saw these results less often. If rank held, that is demand, so rewriting pages will not fix it. "
                                            "Check the season and the market first.",
                "Ranking moved": "you lost rank. Look at what changed on the pages below and who passed you.",
                "Clicked more or less at the same rank": "same rank, fewer clicks. Look at the results page itself for an AI answer, ads or a new "
                                                         "feature, then at your titles.",
            }.get(cause, "searches dropped out of the export. The 1,000 row limit can cause this, so check before acting."))
        moves.sort()
        print("\nBiggest falls")
        for diff, query, a, b, demand, rank, rest in moves[:6]:
            if diff >= 0:
                break
            why = min((("shown less", demand), ("rank", rank), ("clicked less", rest)), key=lambda x: x[1])[0]
            print(f"  \"{query}\" {diff:+,.0f} clicks, mostly {why} (position {a['position']:.1f} to {b['position']:.1f}, "
                  f"views {a['views']:,.0f} to {b['views']:,.0f})")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    c = commands.add_parser("read", help="rank opportunities")
    c.add_argument("file")
    c.add_argument("--brand", help="your brand names and misspellings, separated by commas")
    c.add_argument("--values", help="CSV: page,value_per_click")
    c.add_argument("--top", type=int, default=10)
    c.set_defaults(run=read)
    c = commands.add_parser("compare", help="explain a change in clicks")
    c.add_argument("file")
    c.add_argument("--brand", help="your brand names and misspellings, separated by commas")
    c.set_defaults(run=compare)
    args = parser.parse_args()
    try:
        args.run(args, g.settings())
    except InputError as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
