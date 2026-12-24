#!/usr/bin/env python3
"""Plan outbound, read what it brought, and check a contact list before anyone is contacted.

  python3 outbound.py plan --meetings 12 --rate 0.015 --accounts 900 --minutes 6 --hour-cost 45
  python3 outbound.py read results.csv --hour-cost 45 --value 9000 --margin 0.7 --close 0.2
  python3 outbound.py list contacts.csv --stop stop.csv --customers customers.csv --out ready.csv

results.csv, one row per list or message:
  name,contacted,replies,positive,meetings and optionally bounced,optouts,complaints,hours,spend
  contacted  people, not emails sent. meetings  held, not booked
contacts.csv: id,domain,country,reason,source and optionally basis
  id       a record number from the CRM, never an email address or a name
  country  two letter code, where the person is
  reason   why this company, and why now
  source   where the contact came from        basis   for example: consent, published address, customer
stop.csv: id or domain, or both. Everyone who asked not to be contacted. A row with only a
  domain stops the whole company.
customers.csv: domain

Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import csv
import math
import sys
from collections import Counter, defaultdict

import growth_common as g
from growth_common import InputError, money, pct

WORKDAYS = 21
BOUNCE = 0.02      # house rule
PER_COMPANY = 3    # house rule
BOUGHT = ("bought", "purchase", "scrape", "rented", "data vendor")


def share(value, name):
    if not 0 < value <= 1:
        raise InputError(f"--{name} is a share between 0 and 1")


def positive(args, *names):
    for name in names:
        value = getattr(args, name)
        if value is not None and value <= 0:
            raise InputError(f"--{name.replace('_', '-')} must be above zero")


def plan(args):
    share(args.rate, "rate")
    positive(args, "meetings", "accounts", "people", "minutes", "value")
    if args.hour_cost < 0 or args.tools < 0:
        raise InputError("--hour-cost and --tools cannot be negative")
    contacts = args.meetings / args.rate
    companies = contacts / args.people
    hours = contacts * args.minutes / 60
    cost = hours * args.hour_cost + args.tools
    print("OUTBOUND PLAN, per month")
    print(f"  {args.meetings:g} meetings held at {pct(args.rate)} of people contacted")
    print(f"  = {contacts:,.0f} new people, {contacts / WORKDAYS:,.0f} each working day")
    print(f"  = {companies:,.0f} companies, at {args.people:g} people each")
    print(f"  = {hours:,.0f} hours at {args.minutes:g} minutes a person, about {hours / 120:.1f} full time people")
    print(f"  Cost: {money(cost)}, or {money(cost / args.meetings)} for each meeting held")
    if args.accounts:
        months = args.accounts / companies
        print(f"\n  MARKET: {args.accounts:,.0f} companies fit. At this pace you have contacted all of them in {months:.1f} months."
              + (" Too fast. Contact fewer, better." if months < 6 else ""))
    print(f"\n  FIRST TEST: contact {math.ceil(3 / args.rate):,} people before you judge. With no meeting by then, "
          f"the true rate is very likely below {pct(args.rate)}.")
    if args.value is not None:
        if args.close is None or args.margin is None:
            raise InputError("--value also needs --margin and --close")
        share(args.close, "close"), share(args.margin, "margin")
        worth = args.value * args.margin * args.close
        print(f"\n  A meeting is worth {money(worth)} in gross profit ({money(args.value)} x {pct(args.margin, 0)} margin x {pct(args.close, 0)} close).")
        lowest = cost / args.meetings * args.rate / worth
        print(f"  VERDICT: {'COVERS ITS COST' if worth > cost / args.meetings else 'DOES NOT COVER ITS COST'} at this rate. "
              f"It breaks even at {pct(lowest, 2)} of people contacted.")


def read(args):
    needed = ("name", "contacted", "replies", "positive", "meetings")
    extra = ("bounced", "optouts", "complaints", "hours", "spend")
    raw, columns = g.read_rows(args.file, needed, extra)
    if args.hour_cost < 0:
        raise InputError("--hour-cost cannot be negative")
    rows = []
    for row in raw:
        r = {f: g.number(row.get(f, ""), f"{row['line']} {f}", allow_blank=f in extra) or 0 for f in (*needed[1:], *extra)}
        r["name"], where = row["name"], row["line"]
        if not r["contacted"]:
            raise InputError(f"{where}: contacted is zero")
        if any(r[f] > r["contacted"] for f in ("replies", "bounced", "optouts", "complaints", "meetings")):
            raise InputError(f"{where}: a count is higher than contacted. Count people, not emails")
        if r["positive"] > r["replies"]:
            raise InputError(f"{where}: more positive replies than replies")
        r["cost"] = r["hours"] * args.hour_cost + r["spend"]
        rows.append(r)
    total = {f: sum(r[f] for r in rows) for f in (*needed[1:], *extra, "cost")}
    print("OUTBOUND RESULTS")
    print(f"{total['contacted']:,.0f} people contacted, {total['meetings']:,.0f} meetings held\n")
    print(f"{'List or message':<28}{'People':>8}{'Replies':>9}{'Positive':>10}{'Meetings':>10}{'Rate':>7}{'Range':>15}{'Cost each':>11}")
    ranked = sorted(rows, key=lambda r: -r["meetings"] / r["contacted"])
    for r in ranked:
        low, high = g.wilson(r["meetings"], r["contacted"], 0.9)
        each = money(r["cost"] / r["meetings"]) if r["cost"] and r["meetings"] else "-"
        limits = f"{pct(low)} to {pct(high)}"
        print(f"{r['name'][:27]:<28}{r['contacted']:>8,.0f}{pct(r['replies'] / r['contacted']):>9}{pct(r['positive'] / r['contacted']):>10}"
              f"{r['meetings']:>10,.0f}{pct(r['meetings'] / r['contacted']):>7}{limits:>15}{each:>11}")
    if len(rows) > 1:
        best, pairs = ranked[0], len(rows) - 1
        clear, unclear = [], []
        for r in ranked[1:]:
            p = g.compare_rates(best["meetings"], best["contacted"], r["meetings"], r["contacted"]) * pairs
            (clear if p < 0.05 else unclear).append(r["name"])
        if clear:
            print(f"\n  {best['name']} clearly brings more meetings than: {', '.join(clear)}.")
        if unclear:
            print(f"\n  TOO CLOSE TO CALL against {best['name']}: {', '.join(unclear)}.")
        loud = max(rows, key=lambda r: r["replies"] / r["contacted"])
        if loud is not best and loud["replies"]:
            print(f"  MOST REPLIES IS NOT MOST MEETINGS: {loud['name']} gets the most replies, "
                  f"and {pct(1 - loud['positive'] / loud['replies'], 0)} of them are not positive.")
        print("  Lists that differ in who is on them and in what was said cannot tell you which of the two made the difference.")
    s = g.settings()
    print("\nHARM")
    found = False
    for r in rows:
        if "bounced" in columns and r["bounced"] / r["contacted"] > BOUNCE:
            found = True
            print(f"  STOP {r['name']}: {pct(r['bounced'] / r['contacted'])} bounced. The addresses are old or guessed. Check them before you send more.")
        rate = r["complaints"] / r["contacted"]
        if rate >= s["spam_target"]:
            found = True
            print(f"  {'STOP' if rate >= s['spam_limit'] else 'WATCH'} {r['name']}: {pct(rate, 2)} pressed spam. "
                  f"Google says stay under {pct(s['spam_target'], 1)} and never reach {pct(s['spam_limit'], 1)}.")
    print("  " + ("" if found else "Nothing over the limits in this file. ")
          + "Your email tool may not see Gmail complaints. Check Google Postmaster Tools.")
    if "optouts" in columns:
        print(f"  {total['optouts']:,.0f} people asked to stop. Check that every one of them is on the stop list.")
    if args.value is not None:
        if args.close is None or args.margin is None:
            raise InputError("--value also needs --margin and --close")
        positive(args, "value"), share(args.close, "close"), share(args.margin, "margin")
        worth = args.value * args.margin * args.close
        print(f"\nMONEY: a meeting is worth {money(worth)} in gross profit.")
        if not total["cost"]:
            print("  No cost in the file. Add hours and --hour-cost, or spend.")
        for r in ranked if total["cost"] else []:
            low, high = (n * r["contacted"] * worth - r["cost"] for n in g.wilson(r["meetings"], r["contacted"], 0.9))
            verdict = "earns its cost" if low > 0 else "loses money" if high < 0 else "could go either way"
            print(f"  {r['name']}: {verdict}. {money(r['meetings'] * worth - r['cost'])} after its cost, range {money(low)} to {money(high)}")
        print("  The range covers luck in the number of meetings. The close rate is your assumption.")


def clean(domain):
    text = domain.strip().lower()
    for start in ("https://", "http://", "www."):
        text = text[len(start):] if text.startswith(start) else text
    return text.split("/")[0]


def stops(path):
    ids, domains = set(), set()
    try:
        rows, columns = g.read_rows(path, ())
    except InputError as error:
        if "no data rows" in str(error):
            return ids, domains
        raise
    if not columns & {"id", "domain"}:
        raise InputError(f"{path}: needs a column called id or domain")
    for row in rows:
        name, site = row.get("id", ""), clean(row.get("domain", ""))
        if not name and not site:
            raise InputError(f"{row['line']}: id and domain are both empty")
        # A row with an id stops that person. A row with only a domain stops the whole company.
        ids.add(name.lower()) if name else domains.add(site)
    return ids, domains


def check_list(args):
    rows, _ = g.read_rows(args.file, ("id", "domain", "country", "reason", "source"), ("basis",))
    ids, blocked = stops(args.stop) if args.stop else (set(), set())
    own = {clean(r["domain"]) for r in g.read_rows(args.customers, ("domain",))[0]} - {""} if args.customers else set()
    private = [r["line"] for r in rows if "@" in r["id"]]
    if private:
        raise InputError(f"{private[0]}: use a record number as the id, not an email address ({len(private)} rows)")
    remove, hold, ready, seen, per = defaultdict(list), defaultdict(list), [], set(), Counter()
    reasons = Counter(" ".join(r["reason"].lower().split()) for r in rows if r["reason"])
    for row in rows:
        number, name, site = row["line"].rsplit(" ", 1)[1], row["id"].lower(), clean(row["domain"])
        country = row["country"].upper()
        country = "GB" if country == "UK" else country
        if not name or not site:
            raise InputError(f"{row['line']}: id and domain are both needed")
        if name in ids or site in blocked:
            remove["asked not to be contacted"].append(number)
        elif site in own:
            remove["already a customer"].append(number)
        elif name in seen:
            remove["on the list twice"].append(number)
        elif any(word in row["source"].lower() for word in BOUGHT):
            hold["bought or scraped address"].append(number)
        elif not row["source"]:
            hold["no source, so nobody can say where the contact came from"].append(number)
        elif not (len(country) == 2 and country.isalpha()):
            hold["no country, so nobody can check the rules"].append(number)
        elif country == "CA" and not row.get("basis"):
            hold["Canada: email needs consent, stated or implied. Fill in basis"].append(number)
        elif not row["reason"]:
            hold["no reason to contact them"].append(number)
        elif reasons[" ".join(row["reason"].lower().split())] > args.same_reason:
            hold[f"same reason as more than {args.same_reason} others, so it is not a reason"].append(number)
        elif per[site] >= PER_COMPANY:
            hold[f"more than {PER_COMPANY} people at one company"].append(number)
        else:
            per[site] += 1
            ready.append((row, country))
        seen.add(name)
    print("CONTACT LIST")
    print(f"{len(rows):,} rows: {len(ready):,} ready for a person to read, {sum(map(len, hold.values())):,} on hold, {sum(map(len, remove.values())):,} to remove")
    for title, groups in (("REMOVE", remove), ("HOLD until fixed", hold)):
        if groups:
            print(f"\n{title}")
            for why, lines in sorted(groups.items(), key=lambda kv: -len(kv[1])):
                print(f"  {len(lines):>4} {why}: line {', '.join(lines[:8])}" + (f" and {len(lines) - 8} more" if len(lines) > 8 else ""))
    if not args.stop:
        print("\nNO STOP LIST was given. Do not contact anyone before you check one.")
    if ready:
        print("\nREADY, by country: " + ", ".join(f"{c} {n}" for c, n in Counter(c for _, c in ready).most_common()))
        print("  Ready means nothing was missing. It does not mean that contacting them is legal. Rules differ by country and by channel.")
    if args.out:
        fields = [k for k in rows[0] if k != "line"]
        with open(args.out, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(r for r, _ in ready)
        print(f"  Wrote {len(ready):,} rows to {args.out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    c = commands.add_parser("plan", help="how many people, hours and how much money a goal takes")
    c.add_argument("--meetings", type=float, required=True, help="meetings held you want in a month")
    c.add_argument("--rate", type=float, required=True, help="meetings held per person contacted, 0.015 for 1.5%%. Your own number, or a guess you say out loud")
    c.add_argument("--people", type=float, default=2, help="people contacted per company (default 2)")
    c.add_argument("--accounts", type=float, help="companies that fit")
    c.add_argument("--minutes", type=float, default=10, help="work per person: research, writing, follow-up (default 10)")
    c.add_argument("--hour-cost", type=float, default=0)
    c.add_argument("--tools", type=float, default=0, help="tools and data per month")
    c.add_argument("--value", type=float, help="first year revenue from one customer")
    c.add_argument("--margin", type=float)
    c.add_argument("--close", type=float, help="share of meetings held that become customers")
    c.set_defaults(run=plan)
    c = commands.add_parser("read", help="which list or message brought meetings, and at what cost")
    c.add_argument("file")
    c.add_argument("--hour-cost", type=float, default=0)
    c.add_argument("--value", type=float, help="first year revenue from one customer")
    c.add_argument("--margin", type=float)
    c.add_argument("--close", type=float, help="share of meetings held that become customers")
    c.set_defaults(run=read)
    c = commands.add_parser("list", help="check a contact list")
    c.add_argument("file")
    c.add_argument("--stop", help="CSV with everyone who asked not to be contacted: id, domain or both")
    c.add_argument("--customers", help="CSV with the domains of your customers")
    c.add_argument("--same-reason", type=int, default=10, help="hold rows if more than this many share one reason (house rule, default 10)")
    c.add_argument("--out", help="write the ready rows to this file")
    c.set_defaults(run=check_list)
    args = parser.parse_args()
    try:
        args.run(args)
    except (InputError, OSError) as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
