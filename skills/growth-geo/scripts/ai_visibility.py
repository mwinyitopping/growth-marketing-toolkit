#!/usr/bin/env python3
"""Check whether AI assistants can read your site, and how often they mention and cite you.

Commands (add -h after any of them for its options):
  robots  read a robots.txt file and say what each AI crawler may do
  read    mention and citation rates from logged answers, with honest ranges
  plan    how many questions and repeats you need to see a change

answers.csv for read, one row per answer:
  engine,question,mentioned,cited and optionally kind, period, competitors
  mentioned    yes or no: the answer names you
  cited        yes or no: the answer links to your site
  kind         brand if the question names you, otherwise category
  period       previous or current
  competitors  names in the answer, separated by semicolons

Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import math
import random
import re
import sys
from collections import Counter, defaultdict

import growth_common as g
from growth_common import InputError, pct

# Purposes come from each company's own page, checked 22 December 2026. See references/facts.md.
CRAWLERS = [
    ("Googlebot", "search", "Google Search, including AI Overviews and AI Mode"),
    ("Bingbot", "search", "Bing Search"),
    ("OAI-SearchBot", "search", "ChatGPT search answers"),
    ("PerplexityBot", "search", "Perplexity search results"),
    ("Claude-SearchBot", "search", "Claude search results"),
    ("Claude-User", "visit", "Claude opening a page when a person asks"),
    ("GPTBot", "training", "training OpenAI models"),
    ("ClaudeBot", "training", "training Anthropic models"),
    ("Google-Extended", "training", "training and grounding Gemini products outside Search"),
]


def parse_robots(text):
    """Groups of (crawler names, rules), read the way RFC 9309 describes."""
    groups, names, rules, open_names = [], [], [], False
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        field, value = (part.strip() for part in line.split(":", 1))
        field = field.lower()
        if field == "user-agent":
            if not open_names:
                names, rules = [], []
                groups.append((names, rules))
            names.append(value.lower())
            open_names = True
        elif field in ("allow", "disallow"):
            open_names = False
            if groups and value:
                rules.append((field == "allow", value))
    return groups


def may_fetch(groups, crawler, path):
    """The longest matching rule wins, and allow wins a tie."""
    mine = [rules for names, rules in groups if crawler.lower() in names]
    if not mine:
        mine = [rules for names, rules in groups if "*" in names]
    best = (-1, True)
    for allow, rule in (r for rules in mine for r in rules):
        ends = rule.endswith("$")
        pattern = ".*".join(re.escape(x) for x in (rule[:-1] if ends else rule).split("*")) + ("$" if ends else "")
        if re.match(pattern, path):
            best = max(best, (len(rule), allow))
    return best[1]


def robots(args, s):
    try:
        with open(args.file, encoding="utf-8-sig", errors="replace") as handle:
            text = handle.read()
    except OSError as error:
        raise InputError(f"cannot read {args.file}: {error}")
    if "<html" in text.lower():
        raise InputError("this is a web page, not a robots.txt file")
    groups = parse_robots(text)
    paths = args.path or ["/"]
    print("WHICH AI CRAWLERS CAN READ YOUR SITE?")
    print(f"{'Crawler':<18}{'Access':<12}What it is for")
    blocked, training_blocked = [], []
    for name, use, purpose in CRAWLERS:
        allowed = [may_fetch(groups, name, p) for p in paths]
        word = "allowed" if all(allowed) else "BLOCKED" if not any(allowed) else "partly"
        print(f"{name:<18}{word:<12}{purpose}")
        if not all(allowed):
            (training_blocked if use == "training" else blocked).append((name, purpose))
    print(f"Checked: {', '.join(paths)}")
    print()
    if blocked:
        print("VERDICT: FIX THIS FIRST. You are turning away crawlers that put you in answers:")
        for name, purpose in blocked:
            print(f"  - {name}: {purpose}")
    else:
        print("VERDICT: robots.txt lets every search crawler above in.")
    if training_blocked:
        print("Blocking " + ", ".join(n for n, _ in training_blocked) + " only opts you out of training. "
              "It does not remove you from the search answers above, so it is a business choice, not a visibility problem.")
    print("robots.txt is not the whole story. A firewall or bot blocker can refuse crawlers that robots.txt allows. "
          "Check server logs, and ask your host.")
    print("ChatGPT-User and Perplexity-User open pages when a person asks, and may ignore robots.txt.")


def yes(raw, where):
    text = raw.strip().lower()
    if text in ("yes", "y", "1", "true"):
        return 1
    if text in ("no", "n", "0", "false"):
        return 0
    raise InputError(f"{where}: '{raw}' should be yes or no")


def spread(groups, rng, rounds=4000):
    """90% range for a rate, resampling whole questions because repeats of one question are alike."""
    items = list(groups)
    rates = []
    for _ in range(rounds):
        hits = asked = 0
        for hit, n in rng.choices(items, k=len(items)):
            hits += hit
            asked += n
        rates.append(hits / asked)
    rates.sort()
    return rates[int(0.05 * rounds)], rates[int(0.95 * rounds) - 1]


def read(args, s):
    rows, columns = g.read_rows(args.file, ("engine", "question", "mentioned", "cited"), ("kind", "period", "competitors"))
    data = []
    for row in rows:
        kind = row.get("kind", "").lower() or "category"
        period = row.get("period", "").lower() or "current"
        if kind not in ("brand", "category") or period not in ("previous", "current"):
            raise InputError(f"{row['line']}: kind is brand or category, period is previous or current")
        rivals = {x.strip() for x in row.get("competitors", "").split(";") if x.strip()}
        data.append({"engine": row["engine"], "question": row["question"].lower(), "kind": kind, "period": period,
                     "mentioned": yes(row["mentioned"], row["line"]), "cited": yes(row["cited"], row["line"]),
                     "rivals": rivals})
    now = [r for r in data if r["period"] == "current" and r["kind"] == "category"]
    named = [r for r in data if r["period"] == "current" and r["kind"] == "brand"]
    if not now:
        raise InputError("no current answers to category questions. Questions that name you do not measure visibility")
    rng = random.Random(5)
    print("AI VISIBILITY")
    if named:
        every = named + now
        print(f"{len(named)} answers were to questions that already name you. They are left out. Counting them would "
              f"show {pct(sum(r['mentioned'] for r in every) / len(every), 0)} instead of "
              f"{pct(sum(r['mentioned'] for r in now) / len(now), 0)}.")
    elif "kind" not in columns:
        print("No kind column. If any question names your brand, mark it brand, or the rates below are inflated.")

    def rate(items, field):
        by_question = defaultdict(lambda: [0, 0])
        for r in items:
            by_question[r["question"]][0] += r[field]
            by_question[r["question"]][1] += 1
        low, high = spread(by_question.values(), rng) if len(by_question) > 1 else (0.0, 1.0)
        return sum(r[field] for r in items) / len(items), low, high, len(by_question)

    print(f"\n{'Engine':<16}{'Answers':>8}{'Questions':>10}   {'Mentioned (90% range)':<26}Cited (90% range)")
    engines = sorted({r["engine"] for r in now})
    for engine in engines + (["All"] if len(engines) > 1 else []):
        items = [r for r in now if engine in ("All", r["engine"])]
        m, c = rate(items, "mentioned"), rate(items, "cited")
        print(f"{engine[:15]:<16}{len(items):>8}{m[3]:>10}   "
              f"{f'{pct(m[0], 0)} ({pct(m[1], 0)} to {pct(m[2], 0)})':<26}{pct(c[0], 0)} ({pct(c[1], 0)} to {pct(c[2], 0)})")
    questions = len({r["question"] for r in now})
    if questions < 20:
        print(f"Only {questions} questions. Ranges this wide mean the next check will move by chance alone.")

    counts = Counter(name for r in now for name in r["rivals"])
    if counts:
        print("\nWho gets named in category answers")
        table = [("You", sum(r["mentioned"] for r in now))] + counts.most_common(6)
        for name, hits in sorted(table, key=lambda x: -x[1]):
            print(f"  {name:<24}{pct(hits / len(now), 0):>6}")
        lost = defaultdict(lambda: [0, 0, Counter()])
        for r in now:
            entry = lost[r["question"]]
            entry[0] += r["mentioned"]
            entry[1] += 1
            entry[2].update(r["rivals"])
        gaps = sorted(((e[2].most_common(1)[0][1] / e[1], q, e) for q, e in lost.items() if not e[0] and e[2]), reverse=True)
        if gaps:
            print("\nQuestions where a competitor is named and you never are. Work on these first")
            for _, q, e in gaps[:6]:
                name, hits = e[2].most_common(1)[0]
                print(f"  \"{q}\": {name} in {hits} of {e[1]} answers")

    before = [r for r in data if r["period"] == "previous" and r["kind"] == "category"]
    if before:
        shared = {(r["engine"], r["question"]) for r in now} & {(r["engine"], r["question"]) for r in before}
        print("\nChange since last time, on the same questions and engines only")
        if len({q for _, q in shared}) < 6:
            print("  Fewer than 6 questions were asked both times, so no comparison is fair.")
        for field in ("mentioned", "cited") if len({q for _, q in shared}) >= 6 else ():
            def cells(items):
                out = defaultdict(lambda: [0, 0])
                for r in items:
                    if (r["engine"], r["question"]) in shared:
                        out[r["engine"], r["question"]][0] += r[field]
                        out[r["engine"], r["question"]][1] += 1
                return out
            a, b = cells(before), cells(now)
            by_question = defaultdict(list)
            for key in shared:
                by_question[key[1]].append(b[key][0] / b[key][1] - a[key][0] / a[key][1])
            gaps = [sum(v) / len(v) for v in by_question.values()]
            mean = sum(gaps) / len(gaps)
            # Sign flip test: if nothing changed, each question is as likely to go up as down.
            hits = sum(abs(sum(d * rng.choice((-1, 1)) for d in gaps)) >= abs(sum(gaps)) - 1e-12 for _ in range(4000))
            p = (hits + 1) / 4001
            print(f"  {field.capitalize()}: {mean * 100:+.0f} points. " +
                  (f"Larger than chance (p {g.p_text(p)})." if p < 0.05 else
                   f"Could be chance (p {g.p_text(p)}). Do not report it as progress or decline."))
        if len(shared) < len({(r["engine"], r["question"]) for r in now}):
            print("  Questions asked only once are left out. Keep the list fixed between checks.")
    print("\nAnswers change between runs, people and places. This is a sample of answers, not of what your buyers saw.")


def plan(args, s):
    if not 0 < args.rate < 1 or args.points <= 0 or args.rate + args.points >= 1:
        raise InputError("--rate and --points are shares, such as 0.20 and 0.10, and must add up to less than 1")
    z = g.z_value(0.95) + g.NormalDist().inv_cdf(s["power"])
    p1 = args.rate + args.points
    noise = args.rate * (1 - args.rate) + p1 * (1 - p1)
    print("HOW MANY ANSWERS TO COLLECT")
    print(f"To see a move from {pct(args.rate, 0)} to {pct(p1, 0)}, each time you check:")
    for repeats in (1, 3, 5):
        # Answers to one question are alike, so repeats add less than new questions do.
        inflate = 1 + (repeats - 1) * args.alike
        answers = z * z * noise / args.points ** 2 * inflate
        print(f"  {math.ceil(answers / repeats):>5} questions, {repeats} time{'s' if repeats > 1 else ''} each "
              f"({math.ceil(answers / repeats) * repeats:,} answers)")
    print(f"Assumes repeats of a question agree strongly ({args.alike:g} on a 0 to 1 scale), and does not count the help you get from "
          "asking the same questions both times, so it errs on the high side.")
    print("New questions beat more repeats. Ask what buyers ask before they know your name.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    c = commands.add_parser("robots", help="check a robots.txt file")
    c.add_argument("file")
    c.add_argument("--path", action="append", help="page to check, such as /pricing. Repeat for more")
    c.set_defaults(run=robots)
    c = commands.add_parser("read", help="read logged answers")
    c.add_argument("file")
    c.set_defaults(run=read)
    c = commands.add_parser("plan", help="how many answers to collect")
    c.add_argument("--rate", type=float, required=True, help="share of answers that mention you now, 0.20 for 20%%")
    c.add_argument("--points", type=float, required=True, help="change worth seeing, 0.10 for 10 points")
    c.add_argument("--alike", type=float, default=0.6, help="how much repeats of a question agree, 0 to 1")
    c.set_defaults(run=plan)
    args = parser.parse_args()
    try:
        args.run(args, g.settings())
    except InputError as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
