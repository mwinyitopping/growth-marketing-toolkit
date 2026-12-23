#!/usr/bin/env python3
"""Forecast where spend will land against budget, judge each channel, and suggest moves.

Usage:
  python3 pace.py spend.csv plan.csv --start 2027-01-01 --end 2027-01-31

spend.csv  date,channel,spend and optionally conversions, revenue
           One row per channel per day, including days with zero spend.
           With a campaign column, one row per campaign per day.
           To make this file from a platform export, use convert.py
           Include 4 or more weeks before the period if you have them.
plan.csv   channel,budget and optionally max_cost, min_roas, locked, start, end
           max_cost   most you can pay for one conversion and still be happy
           min_roas   lowest revenue per 1 of spend, used if there is no max_cost
           locked     yes for channels in a running test or a fixed deal
           start,end  for channels that do not run the whole period

Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import difflib
import math
import sys
from collections import defaultdict
from datetime import timedelta
from statistics import median

import growth_common as g
from growth_common import InputError, money, pct

WINDOW = 28  # days used to judge cost per conversion
HALF = 14    # days on each side when checking what extra spend brought


def dates(first, last):
    return [first + timedelta(i) for i in range((last - first).days + 1)]


def load_spend(path):
    rows, columns = g.read_rows(path, ("date", "channel", "spend"), ("campaign", "conversions", "revenue"))
    data, names, seen, warnings = defaultdict(dict), {}, {}, []
    for row in rows:
        when, key = g.day(row["date"], row["line"]), row["channel"].lower()
        names.setdefault(key, row["channel"])
        values = [g.number(row["spend"], row["line"] + " spend")]
        for field in ("conversions", "revenue"):
            values.append(g.number(row.get(field, ""), f"{row['line']} {field}", allow_blank=True) or 0)
        part = row.get("campaign", "").lower()
        if (key, when, part) in seen:
            if seen[key, when, part] == values:
                warnings.append(f"{names[key]} has the same row twice for {when}. The copy is ignored.")
                continue
            warnings.append(f"{names[key]} has two different rows for {when}. Both are added up.")
        seen[key, when, part] = values
        old = data[key].get(when, (0, 0, 0))
        data[key][when] = tuple(a + b for a, b in zip(old, values))
    return data, names, warnings, columns


def load_plan(path, start, end):
    rows, _ = g.read_rows(path, ("channel", "budget"), ("max_cost", "min_roas", "locked", "start", "end"))
    plan = {}
    for row in rows:
        key = row["channel"].lower()
        if key in plan:
            raise InputError(f"{row['line']}: {row['channel']} appears twice")
        if key in ("total", "all"):
            raise InputError(f"{row['line']}: remove the total row. Budgets are added up for you")
        lock = row.get("locked", "").lower()
        if lock not in ("", "yes", "no"):
            raise InputError(f"{row['line']}: locked is yes or no")
        first = g.day(row["start"], row["line"]) if row.get("start") else start
        last = g.day(row["end"], row["line"]) if row.get("end") else end
        if first < start or last > end or last < first:
            raise InputError(f"{row['line']}: channel dates must sit inside the period")
        plan[key] = {
            "name": row["channel"], "budget": g.number(row["budget"], row["line"] + " budget"),
            "max_cost": g.number(row.get("max_cost", ""), row["line"] + " max_cost", allow_blank=True),
            "min_roas": g.number(row.get("min_roas", ""), row["line"] + " min_roas", allow_blank=True),
            "locked": lock == "yes", "first": first, "last": last}
    return plan


def total(days, history, field):
    return sum(history[d][field] for d in days if d in history)


def shape(history, as_of):
    """How each weekday compares with an average day, from the last 2 to 4 full weeks. None without them."""
    ratios = defaultdict(list)
    for week in range(4):
        days = [d for d in dates(as_of - timedelta(7 * week + 6), as_of - timedelta(7 * week)) if d in history]
        mean = sum(history[d][0] for d in days) / 7
        if len(days) < 7 or not mean:
            break
        for d in days:
            ratios[d.weekday()].append(history[d][0] / mean)
    if len(ratios) < 7 or len(ratios[0]) < 2:
        return None
    return {k: median(v) for k, v in ratios.items()}


def forecast(history, as_of, first, last):
    """Spend on each day left: the usual level of the last 7 days, times what is normal for that weekday."""
    left = dates(max(as_of + timedelta(1), first), last) if last > as_of else []
    recent = [d for d in dates(as_of - timedelta(6), as_of) if d in history]
    if not recent:
        return {d: 0.0 for d in left}
    pattern = shape({d: v for d, v in history.items() if d >= first}, as_of) or shape(history, as_of)
    if pattern and all(pattern.values()):
        # The middle value, so one odd weekend does not run through the rest of the month.
        level = median(history[d][0] / pattern[d.weekday()] for d in recent)
        return {d: level * pattern[d.weekday()] for d in left}
    if len(recent) == 7:
        weekday = {d.weekday(): history[d][0] for d in recent}
        return {d: weekday[d.weekday()] for d in left}
    average = sum(history[d][0] for d in recent) / len(recent)
    return {d: average for d in left}


def odd_days(history, as_of):
    """Days in the last 2 weeks far from what is normal, and which have ended."""
    pattern = shape(history, as_of)
    if not pattern or not all(pattern.values()):
        return []
    days = [d for d in dates(as_of - timedelta(13), as_of) if d in history]
    level = median(history[d][0] / pattern[d.weekday()] for d in days)
    ratio = {d: history[d][0] / pattern[d.weekday()] / level if level else 1 for d in days}
    odd = [d for d in days if abs(ratio[d] - 1) >= 0.2]
    if not odd or len(odd) > 4 or odd[-1] == as_of:
        return []
    return [(d, ratio[d] - 1, history[d][0] * (1 - 1 / ratio[d]) if ratio[d] else 0) for d in odd]


def cost_check(history, item, as_of, lag, confidence):
    """Cost per conversion with its range, and what recent extra spend brought."""
    mature = as_of - timedelta(lag)
    window = [d for d in dates(mature - timedelta(WINDOW - 1), mature) if d in history]
    spend, wins, sales = (total(window, history, i) for i in range(3))
    out = {"spend": spend, "wins": wins, "days": len(window), "limit": item["max_cost"]}
    if out["limit"] is None and item["min_roas"] and wins and sales:
        out["limit"] = sales / wins / item["min_roas"]
    if spend and window:
        low, high = g.poisson_range(wins, confidence)
        out["cost"] = spend / wins if wins else None
        out["best"], out["worst"] = spend / high, (spend / low if low else None)
    new = [d for d in dates(mature - timedelta(HALF - 1), mature) if d in history]
    old = [d for d in dates(mature - timedelta(2 * HALF - 1), mature - timedelta(HALF)) if d in history]
    if len(new) == HALF and len(old) == HALF:
        s0, s1 = total(old, history, 0), total(new, history, 0)
        c0, c1 = total(old, history, 1), total(new, history, 1)
        if s0 and s1 / s0 >= 1.2:
            most = (c1 - c0) + g.z_value(confidence) * math.sqrt(c0 + c1)
            out["step"] = {"growth": s1 / s0 - 1, "money": s1 - s0, "wins": c1 - c0,
                           "cost": (s1 - s0) / (c1 - c0) if c1 > c0 else None,
                           "best": (s1 - s0) / most if most > 0 else None}
    return out


def verdict(item, check, trouble, planned):
    limit = check["limit"]
    if not planned:
        return "INVESTIGATE", "it is spending without a budget line"
    if trouble:
        return "INVESTIGATE", trouble[0]
    if item["locked"]:
        return "PROTECT", "marked locked, so leave it alone until the test or deal ends"
    if limit is None:
        return "PACE ONLY", "no max_cost or min_roas given, so its value cannot be judged"
    if "best" not in check:
        return "HOLD", "no spend history to judge"
    if check["best"] > limit:
        return "REDUCE", f"even the best case of {money(check['best'])} each is over the {money(limit)} limit"
    step = check.get("step")
    if step and (step["best"] is None or step["best"] > limit):
        got = f"{step['wins']:,.0f} more conversions" if step["wins"] > 0 else "no extra conversions"
        return "HOLD", (f"at its ceiling: spend rose {step['growth']:.0%} in 2 weeks and brought {got}, "
                        "so the average cost hides what the next dollar costs")
    if check["worst"] is not None and check["worst"] < limit:
        return "SCALE", f"even the worst case of {money(check['worst'])} each is inside the {money(limit)} limit"
    return "HOLD", f"the cost range crosses the {money(limit)} limit, so it is not proven either way"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("spend")
    parser.add_argument("plan")
    parser.add_argument("--start", required=True, help="first day of the budget period")
    parser.add_argument("--end", required=True, help="last day of the budget period")
    parser.add_argument("--as-of", help="last complete day of data (default: last date in the file)")
    parser.add_argument("--event", action="append", default=[], metavar="FIRST:LAST:WEIGHT",
                        help="days that deserve more spend, such as 2027-11-25:2027-11-29:3 for three times a normal day")
    parser.add_argument("--lag-days", type=int, default=0,
                        help="days a conversion usually takes to show up. Those days are left out of cost checks")
    args = parser.parse_args()
    try:
        run(args, g.settings())
    except InputError as error:
        sys.exit(f"Error: {error}")


def run(args, s):
    start, end = g.day(args.start, "--start"), g.day(args.end, "--end")
    if end < start:
        raise InputError("--end is before --start")
    if args.lag_days < 0:
        raise InputError("--lag-days cannot be negative")
    events = []
    for text in args.event:
        parts = text.split(":")
        if len(parts) != 3:
            raise InputError("--event looks like 2027-11-25:2027-11-29:3")
        weight = g.number(parts[2], "--event weight")
        first, last = g.day(parts[0], "--event"), g.day(parts[1], "--event")
        if last < first or weight <= 0:
            raise InputError("--event needs a first day, a last day and a weight above zero")
        events.append((first, last, weight))
    data, names, warnings, columns = load_spend(args.spend)
    plan = load_plan(args.plan, start, end)
    as_of = g.day(args.as_of, "--as-of") if args.as_of else max(d for h in data.values() for d in h)
    if not start <= as_of <= end:
        raise InputError(f"the last day of data, {as_of}, is outside the period. Check --start, --end or --as-of")

    lines = []
    for key in list(plan) + [k for k in data if k not in plan]:
        history = {d: v for d, v in data.get(key, {}).items() if d <= as_of}
        if key not in plan:
            if not total(dates(start, as_of), history, 0):
                continue
            close = difflib.get_close_matches(key, [k for k in plan if k not in data], 1, 0.6)
            warnings.append(f"{names[key]} is spending but is not in the plan."
                            + (f" Is it the same as {plan[close[0]]['name']}?" if close else ""))
        item = plan.get(key) or {"name": names[key], "budget": 0.0, "max_cost": None, "min_roas": None,
                                 "locked": False, "first": start, "last": end}
        spent = total(dates(start, as_of), history, 0)
        ahead = forecast(history, as_of, item["first"], item["last"])
        trouble = []
        active = dates(max(item["first"], start), min(as_of, item["last"]))
        missing = [d for d in active if d not in history]
        if history and min(history) in active and missing and missing[0] < min(history):
            # Not a gap if the channel had not started yet
            missing = [d for d in missing if d > min(history)]
            warnings.append(f"{item['name']} has no rows before {min(history)}. That is read as not running yet.")
        if missing:
            trouble.append(f"no data for {len(missing)} of {len(active)} days, first {missing[0]}")
        elif active and not trouble:
            recent, earlier = active[-2:], active[:-2]
            if len(earlier) >= 5 and not total(recent, history, 0) and total(earlier, history, 0) > 0:
                trouble.append("spend stopped in the last 2 days. Check for a paused campaign or a failed payment")
        check = cost_check(history, item, as_of, args.lag_days, s["cpa_range"])
        if "conversions" in columns and not missing:
            mature = as_of - timedelta(args.lag_days)
            week = dates(mature - timedelta(6), mature)
            before = [d for d in history if d < week[0] and d >= week[0] - timedelta(21)]
            cost_before = total(before, history, 0)
            normal = total(before, history, 1) / cost_before * total(week, history, 0) if cost_before else 0
            if normal >= 7 and not total(week, history, 1):
                trouble.append(f"no conversions in 7 days when about {normal:.0f} is normal. Check tracking first")
        length = (item["last"] - item["first"]).days + 1
        gone = max(0, min((as_of - item["first"]).days + 1, length))
        call, why = verdict(item, check, trouble, key in plan)
        lines.append({"name": item["name"], "budget": item["budget"], "spent": spent, "ahead": ahead,
                      "due": item["budget"] * gone / length, "final": spent + sum(ahead.values()),
                      "gone": gone, "check": check, "call": call, "why": why, "locked": item["locked"],
                      "planned": key in plan, "odd": odd_days(history, as_of), "gaps": len(missing), "trouble": trouble})

    budget, spent = sum(x["budget"] for x in lines), sum(x["spent"] for x in lines)
    final = sum(x["final"] for x in lines)
    left = (end - as_of).days
    print("BUDGET PACE")
    print(f"{start} to {end}, data through {as_of}, {left} days left")
    print(f"\n{'Channel':<22}{'Budget':>10}{'Spent':>10}{'Even pace':>11}{'Forecast':>10}{'vs budget':>11}  Pace")

    def status(amount, target):
        if not target:
            return "UNPLANNED" if amount else ""
        gap = abs(amount / target - 1)
        side = " over" if amount > target else " under"
        return "on track" if gap < s["pace_watch"] else "watch," + side if gap < s["pace_act"] else "ACT," + side

    for x in lines:
        gap = f"{x['final'] / x['budget'] - 1:+.0%}" if x["budget"] else ""
        print(f"{x['name'][:21]:<22}{money(x['budget']):>10}{money(x['spent']):>10}{money(x['due']):>11}"
              f"{money(x['final']):>10}{gap:>11}  {status(x['final'], x['budget'])}")
    gap = f"{final / budget - 1:+.0%}" if budget else ""
    print(f"{'Total':<22}{money(budget):>10}{money(spent):>10}{money(sum(x['due'] for x in lines)):>11}"
          f"{money(final):>10}{gap:>11}  {status(final, budget)}")
    print("Forecast: the usual level of the last 7 days, adjusted for weekday. One odd day does not count.", end="")
    elapsed = (as_of - start).days + 1
    print(f" At the average pace since the start, the total would be {money(spent / elapsed * (elapsed + left))}.")
    running = spent
    for i in range(1, left + 1):
        running += sum(x["ahead"].get(as_of + timedelta(i), 0) for x in lines)
        if budget and running > budget * 1.005:
            print(f"At this pace the whole budget is gone on {as_of + timedelta(i)}.")
            break
    if left:
        print(f"To land on budget, spend {money(max(0, budget - spent) / left)} a day from here. "
              f"The forecast is {money(sum(sum(x['ahead'].values()) for x in lines) / left)} a day.")
    if spent > budget:
        print("The budget is already overspent. No daily amount can fix that.")

    strange = [(x["name"], *day) for x in lines for day in x["odd"]]
    if strange:
        print("\nODD DAYS that have ended, so they are not in the forecast")
        for name, when, by, extra in strange:
            print(f"  {name}, {when}: {by:+.0%} against a normal day, {money(abs(extra))} {'more' if extra > 0 else 'less'}.")

    if warnings:
        print("\nCHECK THE FILES")
        for item in warnings:
            print(f"  - {item}")

    print("\nCHANNEL VERDICTS")
    for x in lines:
        print(f"  {x['name']}: {x['call']}. {x['why'][0].upper() + x['why'][1:]}.")
        for item in x["trouble"][1:]:
            print(f"    Also: {item}.")
        c = x["check"]
        if "best" in c and "conversions" in columns:
            each = money(c["cost"]) if c["cost"] else "none yet"
            worst = money(c["worst"]) if c["worst"] else "no limit"
            print(f"    Last {c['days']} days counted: {c['wins']:,.0f} conversions at {each} each, "
                  f"{pct(s['cpa_range'], 0)} range {money(c['best'])} to {worst}.")
    if args.lag_days:
        print(f"  The last {args.lag_days} days are left out of these costs, because their conversions are still arriving.")
    elif "conversions" in columns:
        print("  If conversions take days to show up, add --lag-days. Recent days will otherwise look too expensive.")

    if "campaign" in columns and "conversions" in columns:
        campaigns(args, plan, as_of, left, lines, s)

    if left:
        daily_plan(lines, as_of, left, events, s)


def campaigns(args, plan, as_of, left, lines, s):
    """A channel can look fine while one campaign inside it does not."""
    last = as_of - timedelta(args.lag_days)
    sums, week = defaultdict(lambda: [0.0, 0.0]), defaultdict(float)
    halves = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    for row in g.read_rows(args.spend, ("date", "channel", "spend"))[0]:
        when, name = g.day(row["date"], row["line"]), row.get("campaign", "")
        if name and as_of - timedelta(6) <= when <= as_of:
            week[row["channel"].lower(), name] += g.number(row["spend"], row["line"]) / 7
        if name and last - timedelta(WINDOW - 1) <= when <= last:
            cost, won = g.number(row["spend"], row["line"]), g.number(row.get("conversions", ""), row["line"], allow_blank=True) or 0
            at = 2 if when > last - timedelta(HALF) else 0
            halves[row["channel"], name][at] += cost
            halves[row["channel"], name][at + 1] += won
            sums[row["channel"], name][0] += cost
            sums[row["channel"], name][1] += g.number(row.get("conversions", ""), row["line"], allow_blank=True) or 0
    if len(sums) < 2:
        return
    print(f"\nINSIDE THE CHANNELS, last {WINDOW} days counted")
    for (channel, name), (spend, wins) in sorted(sums.items(), key=lambda kv: (kv[0][0], -kv[1][0])):
        limit = plan.get(channel.lower(), {}).get("max_cost")
        low, high = g.poisson_range(wins, s["cpa_range"])
        each = f"{money(spend / wins)} each, range {money(spend / high)} to {money(spend / low)}" if wins else "no conversions"
        note = ""
        if limit and spend:
            note = (". OVER THE LIMIT, even at best" if spend / high > limit else
                    ". Inside the limit" if low and spend / low < limit else
                    ". Looks over the limit, not proven" if not wins or spend / wins > limit else ". Looks inside the limit, not proven")
        print(f"  {channel}, {name}: {money(spend)} spent, {wins:,.0f} conversions, {each}{note}.")
        s0, w0, s1, w1 = halves[channel, name]
        if min(w0, w1) >= 5 and s0 and abs((s1 / w1) / (s0 / w0) - 1) >= 0.2:
            p = g.rate_change_p(w0, s0, w1, s1)
            print(f"    Its cost went from {money(s0 / w0)} to {money(s1 / w1)} in the last {HALF} days counted. "
                  + ("That is more than chance." if p < 0.1 else "It could be chance. Say so, and look again before you raise it."))
    if args.lag_days:
        print(f"  The last {args.lag_days} days are left out here. Conversions in them are still arriving.")
    for x in lines:
        if x["locked"] or not x["planned"] or not left or x["final"] <= x["budget"] * (1 + s["pace_watch"]):
            continue
        # Over budget: is pausing the dearest campaign enough, so the good ones can stay as they are?
        costs = sorted(((spend / wins if wins else math.inf, name) for (channel, name), (spend, wins) in sums.items()
                        if channel.lower() == x["name"].lower() and spend), reverse=True)
        if len(costs) > 1:
            worst = costs[0][1]
            lands = x["final"] - week[x["name"].lower(), worst] * left
            print(f"  {x['name']} is heading over budget. Pausing its dearest campaign, {worst}, would land it at about "
                  f"{money(lands)} against {money(x['budget'])}, with the others left as they are.")


def day_weights(days, events):
    """How much a day should get compared with a normal day."""
    return {d: max([w for first, last, w in events if first <= d <= last], default=1.0) for d in days}


def daily_plan(lines, as_of, left, events, s):
    """What each channel spends a day to finish on its own budget, and where that is a bad idea."""
    check = as_of + timedelta(min(3, left))
    print(f"\nDAILY AMOUNTS THAT FINISH EACH CHANNEL ON ITS OWN BUDGET, from {as_of + timedelta(1)}")
    head = f"{'Channel':<22}{'Last 7 days':>12}{'Set daily':>11}"
    print(head.replace("Last 7 days", "Normal now") + (f"{'Event days':>12}" if events else "") + f"{'Spent by ' + str(check):>21}")
    unused, best = 0.0, []
    for x in lines:
        days = list(x["ahead"])
        if not x["planned"] or not days:
            continue
        now, room = sum(x["ahead"].values()) / len(days), max(0.0, x["budget"] - x["spent"])
        weights = day_weights(days, events)

        def share(amount):
            return amount / sum(weights.values())

        base = share(room)
        event = f"{money(base * max(weights.values())):>12}" if events else ""
        by_check = x["spent"] + sum(base * w for d, w in weights.items() if d <= check)
        print(f"{x['name'][:21]:<22}{money(now):>12}{money(base):>11}{event}{money(by_check):>21}")
        if x["gaps"]:
            print(f"  If its {x['gaps']} missing days did spend as usual, about {money(x['gaps'] * now)} is not counted. "
                  f"Set {money(share(max(0.0, room - x['gaps'] * now)))} instead.")
        if not events and not x["gaps"] and x["call"] != "REDUCE" and abs(x["final"] / x["budget"] - 1) < s["pace_watch"] if x["budget"] else False:
            print("  On track. Leave it as it is.")
        elif x["locked"]:
            print("  Locked. Leave it at what it spends now, whatever this row says.")
        elif x["call"] == "REDUCE" and abs(room - sum(x["ahead"].values())) < s["pace_watch"] * x["budget"]:
            print("  On budget, but it costs more than it is worth. Landing on budget is not a reason to keep spending.")
        elif x["call"] == "REDUCE" and room > sum(x["ahead"].values()):
            unused += room - sum(x["ahead"].values())
            print(f"  Do not raise it. It costs more than it is worth. Staying at {money(now)} leaves "
                  f"{money(room - sum(x['ahead'].values()))} of its budget unspent.")
        elif "at its ceiling" in x["why"] and base > now:
            unused += room - sum(x["ahead"].values())
            print("  Do not raise it. The last increase brought no extra conversions.")
        elif base > now * (1 + s["max_step"]):
            print(f"  That is {pct(base / now - 1, 0) if now else 'all'} more than now. The next conversions usually cost more than "
                  "the average. Check that it spends, and at what cost, after 3 days.")
        elif base < now / 2:
            print(f"  A deep cut. The other choice is to approve {money(x['final'] - x['budget'])} more for it.")
        if x["call"] == "SCALE":
            best.append((x["check"]["cost"] / x["check"]["limit"], x["name"]))
    if events:
        print("  Event days get the weight you gave them. That is a bet on the event, so check spend and cost every day of it.")
    if unused > 0 and best:
        print(f"  {money(unused)} would stay unspent. If budgets can move between channels, {min(best)[1]} has the best value.")
    print("  The last column is what each platform should show on that date if the change worked.")


if __name__ == "__main__":
    main()
