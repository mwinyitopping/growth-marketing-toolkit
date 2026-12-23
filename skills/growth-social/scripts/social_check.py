#!/usr/bin/env python3
"""Find which organic posts lead to business, and which patterns are only luck.

Usage: python3 social_check.py posts.csv --by topic --goal signups

posts.csv, one row per post:
  date,platform,impressions,engagements,clicks and optionally topic, format, signups, link
  signups  leads or sales traced to the post, for example with a tagged link
Any column can be used with --by, such as topic, format or platform.

Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import random
import sys
from collections import defaultdict
from statistics import median

import growth_common as g
from growth_common import InputError, pct


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file")
    parser.add_argument("--by", default="topic", help="column to compare (default: topic)")
    parser.add_argument("--goal", choices=("signups", "clicks", "engagements"), help="what counts as success (default: signups if present)")
    parser.add_argument("--value", type=float, help="gross profit of one signup")
    parser.add_argument("--hours", type=float, help="hours of work per post, with --value and --hour-cost")
    parser.add_argument("--hour-cost", type=float, help="cost of one hour")
    args = parser.parse_args()
    try:
        run(args, g.settings())
    except InputError as error:
        sys.exit(f"Error: {error}")


def run(args, s):
    rows, columns = g.read_rows(args.file, ("date", "platform", "impressions", "engagements", "clicks", args.by.lower()),
                                ("topic", "format", "signups", "link"))
    by = args.by.lower()
    goal = args.goal or ("signups" if "signups" in columns else "clicks")
    if goal not in columns:
        raise InputError(f"no {goal} column")
    posts = []
    for row in rows:
        when = g.day(row["date"], row["line"])
        item = {"date": when, "platform": row["platform"].lower(), "group": row[by].lower() or "none",
                "name": row.get("link") or f"{when} {row.get('topic', '')}".strip()}
        for field in ("impressions", "engagements", "clicks") + (("signups",) if "signups" in columns else ()):
            item[field] = g.number(row[field], f"{row['line']} {field}")
        if item["impressions"]:
            posts.append(item)
    if len(posts) < 10:
        raise InputError("needs at least 10 posts with impressions")
    views = sum(p["impressions"] for p in posts)
    reached = sum(p[goal] for p in posts)
    print("SOCIAL CHECK")
    print(f"{len(posts)} posts, {views:,.0f} impressions, {reached:,.0f} {goal}. Success here means {goal}.")
    top = max(posts, key=lambda p: p["impressions"])
    share = top["impressions"] / views
    if share > 0.2:
        print(f"One post ({top['name']}) is {pct(share, 0)} of all impressions and {pct(top[goal] / reached if reached else 0, 0)} of {goal}. "
              "Totals and averages are mostly that post. The typical post is the median below.")
    if len({p["platform"] for p in posts}) > 1 and by != "platform":
        print("Posts from several platforms are mixed. Each platform counts impressions its own way, so also run this per platform.")
    if not reached:
        print(f"No {goal} at all. Before changing content, check that links are tagged and that posts ask for something.")
        return

    groups = defaultdict(list)
    for p in posts:
        groups[p["group"]].append(p)
    print(f"\n{by.capitalize()[:21]:<22}{'Posts':>6}{'Median views':>14}{'Engaged':>9}{'Clicked':>9}{goal.capitalize() + ' per post':>20}{'Posts with any':>16}")
    ranked = sorted(groups.items(), key=lambda kv: -sum(p[goal] for p in kv[1]) / len(kv[1]))
    for name, items in ranked:
        n = sum(p["impressions"] for p in items)
        print(f"{name[:21]:<22}{len(items):>6}{median(p['impressions'] for p in items):>14,.0f}"
              f"{pct(sum(p['engagements'] for p in items) / n):>9}{pct(sum(p['clicks'] for p in items) / n):>9}"
              f"{sum(p[goal] for p in items) / len(items):>20.1f}{f'{sum(p[goal] > 0 for p in items)} of {len(items)}':>16}")

    # Regroup whole posts at random, because one post is one try, however many people saw it.
    # Ranks are used so that a single viral post cannot carry a group.
    order = sorted(range(len(posts)), key=lambda i: posts[i][goal])
    rank, i = [0.0] * len(posts), 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and posts[order[j + 1]][goal] == posts[order[i]][goal]:
            j += 1
        for k in order[i:j + 1]:
            rank[k] = (i + j) / 2
        i = j + 1
    middle, rng = sum(rank) / len(rank), random.Random(3)
    tested = [name for name, items in ranked if len(items) >= 5 and len(posts) - len(items) >= 5]
    level = s["alpha"] / max(1, len(tested))
    print("\nVERDICTS")
    for name, items in ranked:
        if name not in tested:
            print(f"  {name}: NOT ENOUGH POSTS. {len(items)} posts. Make at least 5 before judging it.")
            continue
        members = [i for i, p in enumerate(posts) if p["group"] == name]
        seen = sum(rank[i] for i in members) / len(members) - middle
        hits = sum(abs(sum(rng.sample(rank, len(members))) / len(members) - middle) >= abs(seen) - 1e-12 for _ in range(5000))
        p = (hits + 1) / 5001
        if p >= level:
            print(f"  {name}: NO CLEAR DIFFERENCE (p {g.p_text(p)}). Judge it on cost and strategy, not on this data.")
        elif seen > 0:
            print(f"  {name}: DO MORE. Its posts beat the others on {goal} more often than chance explains (p {g.p_text(p)}).")
        else:
            print(f"  {name}: DO LESS, or give it a different job (p {g.p_text(p)}). It rarely brings {goal}.")
    if goal != "engagements":
        loud = max(groups.items(), key=lambda kv: sum(p["engagements"] for p in kv[1]) / sum(p["impressions"] for p in kv[1]))[0]
        if loud != ranked[0][0]:
            print(f"\nThe most liked {by} is {loud}. The one that brings the most {goal} per post is {ranked[0][0]}.")
    if args.value and args.hours and args.hour_cost and goal == "signups":
        per_post = reached / len(posts) * args.value
        cost = args.hours * args.hour_cost
        print(f"\nA typical post costs {g.money(cost)} to make. The average post brings {g.money(per_post)}, "
              + ("so it pays on traced signups alone." if per_post > cost else
                 "so it does not pay on traced signups alone. Some people come back later without the link, so hold a survey "
                 "question (\"how did you hear about us?\") against this before you cut."))
    print("\nTraced links miss people who see a post and search for you later. Treat these numbers as a floor, and as a fair way to compare posts with each other.")


if __name__ == "__main__":
    main()
