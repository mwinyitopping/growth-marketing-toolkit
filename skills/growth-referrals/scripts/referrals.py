#!/usr/bin/env python3
"""Work out what you can pay for a referral, and whether a program brings customers you would not have won.

Commands (add -h after any of them for its options):
  afford  the most you can give away per referral, both sides together
  read    judge a running program from monthly numbers
  abuse   find referrals that look like people rewarding themselves

CSV for read, one row per month:
  month,new_customers,referred and optionally rewards_paid
  month          as 2027-01-01
  new_customers  all new customers that month, referred or not
  referred       new customers credited to the program. 0 before launch

CSV for abuse, one row per referred order:
  order,referrer,customer,date,refunded and optionally match
  refunded  yes or no
  match     yes if both share an address, card or device. Do not put the details in the file

Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import math
import sys
from collections import Counter, defaultdict

import growth_common as g
from growth_common import InputError, money, pct


def afford(args, s):
    if not 0 < args.margin <= 1 or not 0 < args.extra <= 1 or not 0 <= args.fraud < 1:
        raise InputError("--margin and --extra are shares above 0 and up to 1, and --fraud is a share below 1")
    profit = args.value * args.margin
    real = args.extra * (1 - args.fraud)
    top = profit * real
    print("WHAT CAN YOU GIVE AWAY?")
    print(f"Gross profit from a new customer: {money(profit)}")
    print(f"Share of rewarded referrals that are truly extra: {pct(real, 0)}")
    print(f"Break-even reward, both sides together: {money(top)}")
    if args.paid_cost:
        # At this reward an extra customer costs reward / real, the same as buying one with ads.
        same = args.paid_cost * real
        print(f"To beat the {money(args.paid_cost)} you pay per customer elsewhere, stay under {money(min(same, top))}.")
        top = min(top, same)
    suggested = top * 0.5
    print(f"\nSTART AT: {money(suggested)} in total, half of the most you could pay. "
          "That leaves room for a wrong guess about extra customers.")
    if args.reward:
        each = args.reward / real
        print(f"\nYour planned {money(args.reward)} reward really costs {money(each)} per extra customer, "
              f"and leaves {money(profit - each)} of gross profit on each.")
        print("VERDICT: " + ("It loses money." if each > profit else "It pays, but buying customers elsewhere is cheaper."
                             if args.paid_cost and each > args.paid_cost else "It pays."))
    print(f"\nThe result depends most on --extra. If only {pct(real / 2, 0)} were extra, break-even would be {money(profit * real / 2)}.")
    print("Pay after the refund window closes. Store credit costs you less than its face value, cash does not.")
    print("In B2B, check that the referrer is allowed to accept a personal reward. Many employers forbid it.")


def read(args, s):
    rows, columns = g.read_rows(args.file, ("month", "new_customers", "referred"), ("rewards_paid",))
    launch = g.day(args.launch, "--launch")
    months = []
    for row in rows:
        when, where = g.day(row["month"], row["line"]), row["line"]
        new, referred = g.number(row["new_customers"], where), g.number(row["referred"], where)
        if referred > new:
            raise InputError(f"{where}: more referred than new customers")
        paid = g.number(row.get("rewards_paid", ""), where, allow_blank=True) or 0
        months.append((when, new, referred, paid))
    months.sort()
    if len({m[0] for m in months}) != len(months):
        raise InputError("a month appears twice")
    before, after = [m for m in months if m[0] < launch], [m for m in months if m[0] >= launch]
    if len(before) < 3 or len(after) < 2:
        raise InputError("needs at least 3 months before launch and 2 after")
    base, now = sum(m[1] for m in before) / len(before), sum(m[1] for m in after) / len(after)
    credited, paid = sum(m[2] for m in after), sum(m[3] for m in after)
    others = sum(m[1] - m[2] for m in after) / len(after)
    # Month to month swings before launch are the yardstick for what is normal.
    spread = max(math.sqrt(sum((m[1] - base) ** 2 for m in before) / (len(before) - 1)), math.sqrt(max(base, 1)))
    wobble = spread * math.sqrt(1 / len(before) + 1 / len(after))
    t = [6.31, 2.92, 2.35, 2.13, 2.02, 1.94, 1.89, 1.86, 1.83, 1.81, 1.80][min(len(before) - 2, 10)]
    extra = (now - base) * len(after)
    low, high = extra - t * wobble * len(after), extra + t * wobble * len(after)
    print("IS THE REFERRAL PROGRAM ADDING CUSTOMERS?")
    print(f"Before: {base:,.0f} new customers a month over {len(before)} months")
    print(f"After:  {now:,.0f} a month over {len(after)} months, of which {credited / len(after):,.0f} credited to referrals")
    print(f"Customers from everywhere else: {base:,.0f} before, {others:,.0f} after")
    if credited and base - others > 0.5 * credited / len(after):
        print("  Everyone else fell by about as much as referrals rose. That is what it looks like when people who were "
              "coming anyway use a referral link.")
    print(f"\nCredited to the program: {credited:,.0f}")
    print(f"Actual rise in new customers: {extra:,.0f}   90% range: {low:,.0f} to {high:,.0f}")
    if paid:
        print(f"Reward per credited customer: {money(paid / credited) if credited else 'none'}")
        print(f"Reward per extra customer: {money(paid / extra) if extra > 0 else 'none found'}"
              + (f"   range: {money(paid / high)} to " + (money(paid / low) if low > 0 else "no upper limit") if high > 0 else ""))
    print()
    if low > credited:
        print("VERDICT: GROWTH, BUT NOT FROM THIS\nNew customers rose by more than the program could explain. "
              "Something else changed too, so this data cannot credit the program.")
    elif low > 0 and extra >= credited * 0.5:
        print("VERDICT: IT PROBABLY ADDS CUSTOMERS")
    elif high < credited * 0.5:
        print("VERDICT: MOSTLY REWARDING PEOPLE WHO WOULD HAVE COME ANYWAY\nEven the best case is under half of what is credited. "
              "Lower the reward, or limit it to customers you can show are new to you.")
    else:
        print("VERDICT: NOT CLEAR\nThe rise is inside normal month to month swings, or much smaller than the credit. Do not raise the reward yet.")
    print("Before and after is weak evidence, level 3 at best. Season, price and ad spend also move new customers. "
          "For a real answer, offer the program to a random half of customers and compare. growth-measure reads that test.")


def abuse(args, s):
    rows, columns = g.read_rows(args.file, ("order", "referrer", "customer", "date", "refunded"), ("match",))
    flags, by_referrer = defaultdict(set), Counter()
    first = {}
    for row in sorted(rows, key=lambda r: g.day(r["date"], r["line"])):
        by_referrer[row["referrer"]] += 1
        for field in ("refunded", "match"):
            if row.get(field, "").lower() not in ("yes", "no", ""):
                raise InputError(f"{row['line']}: {field} is yes or no")
        if row["referrer"].lower() == row["customer"].lower():
            flags[row["order"]].add("referred themselves")
        if row.get("match", "").lower() == "yes":
            flags[row["order"]].add("shares an address, card or device with the referrer")
        if row["refunded"].lower() == "yes":
            flags[row["order"]].add("order was refunded")
        if row["customer"].lower() in first:
            flags[row["order"]].add(f"customer was already referred in order {first[row['customer'].lower()]}")
        first.setdefault(row["customer"].lower(), row["order"])
    print("REFERRALS TO HOLD BEFORE PAYING")
    print(f"{len(flags)} of {len(rows)} orders ({pct(len(flags) / len(rows), 0)}).")
    for row in rows:
        if row["order"] in flags:
            print(f"  {row['order']} by {row['referrer']}: {'; '.join(sorted(flags[row['order']]))}")
    total = sum(by_referrer.values())
    heavy = [(n, c) for n, c in by_referrer.most_common(3) if c >= 5 and c / total > 0.1]
    for name, count in heavy:
        print(f"  Look at {name}: {count} referrals, {pct(count / total, 0)} of the program. That may be a coupon site, or your best fan.")
    print("A flag is a reason to look, not proof. People who live together share addresses. Ask before you refuse a reward.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    c = commands.add_parser("afford", help="how much to give away")
    c.add_argument("--value", type=float, required=True, help="revenue from a new customer over the time you are willing to wait")
    c.add_argument("--margin", type=float, required=True, help="gross margin, 0.60 for 60%%")
    c.add_argument("--extra", type=float, required=True, help="share of referred customers you would not have won anyway")
    c.add_argument("--fraud", type=float, default=0.0, help="share of rewards that go to abuse")
    c.add_argument("--paid-cost", type=float, help="what an extra customer costs you elsewhere")
    c.add_argument("--reward", type=float, help="planned reward, both sides together")
    c.set_defaults(run=afford)
    c = commands.add_parser("read", help="judge a running program")
    c.add_argument("file")
    c.add_argument("--launch", required=True, help="first month of the program, as 2027-01-01")
    c.set_defaults(run=read)
    c = commands.add_parser("abuse", help="find suspicious referrals")
    c.add_argument("file")
    c.set_defaults(run=abuse)
    args = parser.parse_args()
    try:
        for name in ("value", "paid_cost", "reward"):
            if getattr(args, name, None) is not None and getattr(args, name) <= 0:
                raise InputError(f"--{name.replace('_', '-')} must be above zero")
        args.run(args, g.settings())
    except InputError as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
