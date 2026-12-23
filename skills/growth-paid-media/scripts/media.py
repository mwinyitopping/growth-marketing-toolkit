#!/usr/bin/env python3
"""Work out what you can pay, which channels the budget can support, and how many ads to test.

Commands (add -h after any of them for its options):
  limit     the most you can pay for a customer or a lead
  step      how many more conversions a raise must bring
  check     what a finished plan does to profit
  split     fund channels properly, and say which ones to leave out
  creative  how many ads this budget can tell apart

CSV for split, one row per channel:
  channel,expected_cost,max_cost and optionally max_spend, evidence, committed
  expected_cost  what one conversion costs you there, or your best estimate
  max_cost       most you can pay for one conversion there (see: limit)
  max_spend      most the channel can absorb a month, such as brand search demand
  evidence       1 to 5, see references/evidence-and-risk.md. Default 1
  committed      monthly spend you cannot change

Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import math
import sys

import growth_common as g
from growth_common import InputError, money, pct


def limit(args, s):
    if not 0 < args.margin <= 1:
        raise InputError("--margin is a share between 0 and 1, so 60% is 0.60")
    if args.monthly and args.order:
        raise InputError("use --order for purchases or --monthly for subscriptions, not both")
    print("WHAT YOU CAN PAY")
    if args.monthly:
        profit = args.monthly * args.margin
        if args.churn is not None and not 0 <= args.churn < 1:
            raise InputError("--churn is the share of customers lost each month, such as 0.03")
        churn = args.churn or 0
        months = args.payback
        kept = sum((1 - churn) ** i for i in range(months))
        ceiling = profit * kept
        print(f"Gross profit: {money(profit)} a month per customer.")
        print(f"Most you can pay per customer to be paid back in {months} months: {money(ceiling)}"
              + (f", after losing {pct(churn)} of customers a month." if churn else "."))
        if args.churn is None:
            print("No --churn given, so this assumes nobody leaves. Real limits are lower.")
    elif args.order:
        first = args.order * args.margin
        print(f"Break-even on the first order: {money(first)} per new customer.")
        print(f"That is a break-even return of {1 / args.margin:.2f} in revenue for each 1 spent.")
        ceiling = first
        if args.orders > 1:
            ceiling = first * args.orders
            print(f"Counting {args.orders:g} orders per customer: {money(ceiling)}. "
                  f"You carry {money(ceiling - first)} per customer until those later orders arrive.")
    else:
        raise InputError("give --order for purchases or --monthly for subscriptions")
    if args.keep:
        if not 0 < args.keep < 1:
            raise InputError("--keep is a share between 0 and 1")
        ceiling *= 1 - args.keep
        print(f"Keeping {pct(args.keep, 0)} of that as profit: {money(ceiling)} per customer.")
    if args.lead_cost and not args.close_rate:
        raise InputError("--lead-cost needs --close-rate")
    if min(args.lead_cost or 0, args.current or 0) < 0:
        raise InputError("costs cannot be negative")
    if args.close_rate:
        if not 0 < args.close_rate <= 1:
            raise InputError("--close-rate is a share between 0 and 1")
        per_lead = ceiling * args.close_rate
        print(f"At {pct(args.close_rate)} of leads becoming customers: {money(per_lead)} per lead.")
        if args.lead_cost:
            per_lead -= args.lead_cost
            print(f"After {money(args.lead_cost)} of sales time on each lead: {money(per_lead)} per lead is left for ads.")
        print("Use the close rate of leads from this kind of channel. Referral leads often close better than cold ones.")
    if args.current:
        against_now(args, ceiling, per_lead if args.close_rate else ceiling, s)
    print("These limits are for extra customers. If ads claim people who would have bought anyway, the true limit on "
          "the reported cost is lower. The growth-measure skill shows how to test that.")


def against_now(args, ceiling, most, s):
    """Compare the limit with today's cost, and give the target to enter."""
    what = "lead" if args.close_rate else "customer"
    full = (args.current + (args.lead_cost or 0)) / (args.close_rate or 1)
    print(f"\nAGAINST WHAT YOU PAY NOW, {money(args.current)} per {what}")
    print(f"Full cost of a customer today: {money(full)}, against a limit of {money(ceiling)}.")
    if args.monthly:
        profit, churn = args.monthly * args.margin, args.churn or 0
        if churn and full >= profit / churn:
            print("It is never earned back, because customers leave first.")
        else:
            months = math.log(1 - full * churn / profit) / math.log(1 - churn) if churn else full / profit
            print(f"It is earned back in about {math.ceil(months - 1e-9)} months.")
    if most <= 0:
        print("VERDICT: STOP. No ad cost is low enough, because handling the leads already costs more than they return.")
    elif args.current <= most:
        print(f"VERDICT: INSIDE THE LIMIT. Enter {money(most)} as the most you accept, and expect the next {what}s to cost more.")
    elif most < args.current / 2:
        print(f"VERDICT: STOP OR REBUILD. The cost would have to fall {pct(1 - most / args.current, 0)}. "
              "A lower target alone will not do that.")
    else:
        steps, now = [], args.current
        while now * (1 - s["max_step"]) > most:
            now *= 1 - s["max_step"]
            steps.append(now)
        steps.append(most)
        print(f"VERDICT: TOO DEAR. The target is {money(most)}. Get there in steps: {', '.join(money(x) for x in steps)}. "
              "Expect fewer conversions at each one.")


def step(args, s):
    """Judge a raise on what the extra money buys. The average hides it."""
    if min(args.spend, args.won, args.max_cost) <= 0 or args.to <= args.spend:
        raise InputError("--spend, --won and --max-cost must be above zero, and --to must be more than --spend")
    more = args.to - args.spend
    need = more / args.max_cost
    print("WHAT A RAISE MUST BRING")
    print(f"Now: {money(args.spend)} for {args.won:,.0f}, so {money(args.spend / args.won)} each.")
    print(f"The extra {money(more)} must bring at least {need:,.1f} more, or {args.won + need:,.0f} in total.")
    print(f"Go back a step if the channel's average goes above {money(args.to / (args.won + need))}. At that point the extra ones "
          f"cost {money(args.max_cost)} each.")


def check(args, s):
    """Profit now, and after each planned change, if the extra customers cost more than the average."""
    rows, _ = g.read_rows(args.file, ("channel", "spend", "won", "worth", "plan"), ("target",))
    print("WHAT THE PLAN DOES TO PROFIT")
    print("Extra customers are priced at 1, 1.5 and 2 times today's cost. Those are scenarios, not forecasts.\n")
    print(f"{'Channel':<20}{'Spend':>9}{'Plan':>9}{'Cost each':>11}{'Worth':>8}{'Profit now':>12}{'At 1x':>10}{'At 1.5x':>10}{'At 2x':>10}")
    totals, notes = [0.0] * 6, []
    for row in rows:
        where, name = row["line"], row["channel"]
        spend, won, worth, plan = (g.number(row[k], f"{where} {k}") for k in ("spend", "won", "worth", "plan"))
        target = g.number(row.get("target", ""), where + " target", allow_blank=True)
        if worth <= 0:
            raise InputError(f"{where}: worth is the gross profit from one customer, above zero")
        now = won * worth - spend
        if not spend or not won:
            notes.append(f"{name}: no history to price it, so it is counted as if it sells nothing. The plan risks {money(plan)}. "
                         f"{plan / worth:,.1f} customers would pay it back.")
            after, each = [won * worth - plan] * 3, None
        else:
            each = spend / won
            if plan >= spend:
                after = [now + (plan - spend) / (each * k) * worth - (plan - spend) for k in (1, 1.5, 2)]
            else:
                after = [now * plan / spend] * 3
            if each > worth:
                notes.append(f"{name}: LOSES MONEY. Each one costs {money(each)} and brings {money(worth)}.")
            elif target and each > target:
                notes.append(f"{name}: over the {money(target)} target, but under the {money(worth)} break-even. "
                             "It makes some profit, less than you want.")
            elif target:
                notes.append(f"{name}: inside the {money(target)} target.")
            if plan > spend:
                more = plan - spend
                notes.append(f"{name}: the extra {money(more)} pays only if each extra customer costs under {money(worth)}, "
                             f"which is {worth / each:.1f} times today's average. It must bring at least {more / worth:,.1f} more"
                             + (f", or {more / target:,.1f} to meet the target." if target else "."))
        print(f"{name[:19]:<20}{money(spend):>9}{money(plan):>9}{money(each) if each else 'none':>11}{money(worth):>8}{money(now):>12}"
              + "".join(f"{money(v):>10}" for v in after))
        for i, v in enumerate((spend, plan, now, *after)):
            totals[i] += v
    print(f"{'Total':<20}{money(totals[0]):>9}{money(totals[1]):>9}{'':>19}" + f"{money(totals[2]):>12}"
          + "".join(f"{money(v):>10}" for v in totals[3:]))
    print()
    for note in notes:
        print(f"  - {note}")
    if totals[1] > totals[0] and totals[5] < totals[2]:
        print("  Spending more could LOWER total profit. Say this to whoever set the budget.")


def split(args, s):
    rows, _ = g.read_rows(args.file, ("channel", "expected_cost", "max_cost"), ("max_spend", "evidence", "committed"))
    if args.budget <= 0:
        raise InputError("--budget must be above zero")
    channels, seen = [], set()
    for row in rows:
        where = row["line"]
        if row["channel"].lower() in seen:
            raise InputError(f"{where}: {row['channel']} appears twice")
        seen.add(row["channel"].lower())
        cost, most = g.number(row["expected_cost"], where + " expected_cost"), g.number(row["max_cost"], where + " max_cost")
        if cost <= 0 or most <= 0:
            raise InputError(f"{where}: costs must be above zero")
        level = g.number(row.get("evidence", ""), where + " evidence", allow_blank=True)
        if level is not None and level not in (1, 2, 3, 4, 5):
            raise InputError(f"{where}: evidence is 1 to 5")
        channels.append({"name": row["channel"], "cost": cost, "most": most, "level": int(level or 1),
                         "cap": g.number(row.get("max_spend", ""), where + " max_spend", allow_blank=True),
                         "floor": g.number(row.get("committed", ""), where + " committed", allow_blank=True) or 0,
                         "give": 0.0, "why": ""})
    need = s["readable_conversions"]
    print("CHANNEL BUDGET")
    print(f"Budget {money(args.budget)} a month. A channel needs about {need:g} conversions a month before you can read it.\n")
    left = args.budget
    for c in channels:
        c["minimum"] = need * c["cost"]
        c["give"] = c["floor"]
        left -= c["floor"]
        if c["floor"]:
            c["why"] = "committed"
    if left < 0:
        raise InputError("committed spend is already more than the budget")

    def order(c):
        return -(c["most"] / c["cost"])

    good = sorted((c for c in channels if c["cost"] <= c["most"]), key=order)
    proven = [c for c in good if c["level"] >= 2]
    unproven = [c for c in good if c["level"] == 1]
    # Hold back trial money only if it can buy a readable trial.
    trial = min(left, args.budget * s["trial_share"]) if proven else left
    if not any(max(0, c["minimum"] - c["floor"]) <= trial for c in unproven):
        trial = 0
    main_pot = left - trial

    def fund(c, pot, ceiling=None):
        """Give a channel its readable minimum, or nothing."""
        top = min(x for x in (c["cap"], ceiling, math.inf) if x is not None)
        want = max(0.0, min(c["minimum"], top) - c["give"])
        small = top < c["minimum"]
        if want > pot + 1e-9:
            return pot
        c["give"] += want
        c["why"] = ("demand ceiling, and too small to judge on its own" if small else "readable minimum")
        return pot - want

    # Channels big enough to read come first, then the small ones that only have a little demand.
    for small in (False, True):
        for c in proven:
            if (c["cap"] is not None and c["cap"] < c["minimum"]) == small and main_pot > 0:
                main_pot = fund(c, main_pot)
    # Room left goes to the proven channels in order, up to what each can absorb.
    for c in proven:
        if c["give"] <= 0 or main_pot <= 0:
            continue
        room = (c["cap"] if c["cap"] is not None else math.inf) - c["give"]
        extra = min(main_pot, max(0.0, room))
        if extra:
            c["give"] += extra
            main_pot -= extra
            c["why"] = "best value, up to its ceiling" if c["cap"] is not None and extra == room else "best value with room"
    trial += main_pot
    for c in unproven:
        if trial > 0:
            before = trial
            trial = fund(c, trial, c["minimum"])
            if trial < before:
                c["why"] = "trial, unproven for you"
    print(f"{'Channel':<22}{'Give':>10}{'Share':>7}{'Expect':>8}{'Minimum':>10}  Why")
    for c in sorted(channels, key=lambda c: -c["give"]):
        if not c["why"]:
            c["why"] = ("LEAVE OUT: expected cost is over the limit" if c["cost"] > c["most"] else
                        f"LEAVE OUT: needs {money(c['minimum'])} to be readable, and that is not there")
        print(f"{c['name'][:21]:<22}{money(c['give']):>10}{pct(c['give'] / args.budget, 0):>7}"
              f"{c['give'] / c['cost']:>8,.0f}{money(c['minimum']):>10}  {c['why']}")
    spent = sum(c["give"] for c in channels)
    funded = [c for c in channels if c["give"] > 0]
    print(f"\nUsed {money(spent)} of {money(args.budget)}. Expect about {sum(c['give'] / c['cost'] for c in funded):,.0f} "
          "conversions if every cost holds.")
    if args.budget - spent > 0.01 * args.budget:
        print(f"{money(args.budget - spent)} is unspent. Nothing here can use it well. Hold it, or add a channel with evidence.")
    for c in funded:
        if c["cap"] is None and c["give"] > 2 * c["minimum"] and c["level"] >= 2:
            print(f"Warning: {c['name']} has no max_spend. Costs rise as spend grows, so raise it in steps of "
                  f"{pct(s['max_step'], 0)} and watch the cost of the extra conversions.")
    over = [c for c in channels if c["floor"] and c["cost"] > c["most"]]
    for c in over:
        print(f"Warning: {c['name']} is committed but costs more than its limit. Raise it when the commitment ends.")
    print("Budgets need a named person to approve them. Log each one before it goes live.")


def creative(args, s):
    if min(args.budget, args.cost, args.clicks_cost) <= 0:
        raise InputError("--budget, --cost and --clicks-cost must be above zero")
    rate = args.clicks_cost / args.cost
    if rate >= 1:
        raise InputError("--clicks-cost must be lower than --cost, because not every click converts")
    people = args.budget / args.clicks_cost
    print("HOW MANY ADS CAN YOU TEST?")
    print(f"{money(args.budget)} buys about {people:,.0f} clicks and {args.budget / args.cost:,.0f} conversions.")
    best = 1
    for ads in range(2, 21):
        need = g.sample_size(rate, args.lift, s["alpha"] / (ads - 1), s["power"])
        if need * ads <= people:
            best = ads
    if best == 1:
        reach = g.smallest_lift(rate, people / 2, s["alpha"], s["power"])
        print(f"VERDICT: You cannot tell even 2 ads apart by conversions at a {pct(args.lift, 0)} difference.")
        if reach:
            print(f"With 2 ads you would only see a difference of about {pct(reach, 0)} or more.")
        print("Test ideas that are truly different, judge on an earlier step such as add to cart or booked calls, "
              "or run it longer.")
    else:
        print(f"VERDICT: Up to {best} ads, if you want to catch a {pct(args.lift, 0)} difference in conversion rate.")
        print("Fewer, more different ads beat many small variations.")
    print("Most ad platforms choose who sees each ad, so ads in one ad set are not a fair test. "
          "Use the platform's own A/B test tool to split people at random.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    c = commands.add_parser("limit", help="the most you can pay")
    c.add_argument("--order", type=float, help="average order value after discounts, or first contract value")
    c.add_argument("--orders", type=float, default=1, help="orders per customer you are willing to wait for")
    c.add_argument("--monthly", type=float, help="monthly revenue per customer, for subscriptions")
    c.add_argument("--payback", type=int, default=12, help="months to be paid back in")
    c.add_argument("--churn", type=float, help="share of customers lost each month")
    c.add_argument("--margin", type=float, required=True, help="gross margin after shipping and fees, 0.60 for 60%%")
    c.add_argument("--keep", type=float, help="share of the gross profit you want to keep")
    c.add_argument("--close-rate", type=float, help="share of leads that become customers")
    c.add_argument("--lead-cost", type=float, help="sales time and other costs for each lead, on top of ads")
    c.add_argument("--current", type=float, help="what a lead costs in ads now, or a customer if there is no close rate")
    c.set_defaults(run=limit)
    c = commands.add_parser("step", help="how many more conversions a raise must bring")
    c.add_argument("--spend", type=float, required=True, help="spend now")
    c.add_argument("--won", type=float, required=True, help="customers or leads it brings now")
    c.add_argument("--to", type=float, required=True, help="spend after the raise")
    c.add_argument("--max-cost", type=float, required=True, help="the most you can pay for one")
    c.set_defaults(run=step)
    c = commands.add_parser("check", help="what a plan does to profit")
    c.add_argument("file", help="channel,spend,won,worth,plan and optionally target, one row per channel")
    c.set_defaults(run=check)
    c = commands.add_parser("split", help="which channels to fund")
    c.add_argument("file")
    c.add_argument("--budget", type=float, required=True, help="monthly media budget")
    c.set_defaults(run=split)
    c = commands.add_parser("creative", help="how many ads to test")
    c.add_argument("--budget", type=float, required=True, help="budget for the test")
    c.add_argument("--cost", type=float, required=True, help="cost per conversion")
    c.add_argument("--clicks-cost", type=float, required=True, help="cost per click")
    c.add_argument("--lift", type=float, default=0.3, help="difference worth finding, 0.30 for 30%%")
    c.set_defaults(run=creative)
    args = parser.parse_args()
    try:
        args.run(args, g.settings())
    except InputError as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
