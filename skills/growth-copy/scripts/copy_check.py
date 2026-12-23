#!/usr/bin/env python3
"""Check copy for claims without proof, and check that test versions are a fair test.

Commands (add -h after any of them for its options):
  claims    list every claim in a draft and whether the proof file supports it
  versions  check that each version changes one thing, enough to matter

facts.csv for claims:   claim,source and optionally checked, expires
  claim    the fact as you may state it, with its numbers
  source   where the proof is, such as a report, a contract or a page
versions.csv:           version,changes,text  with the control first
  changes  the one idea this version changes, such as proof, price, audience

A draft is a plain text or Markdown file.
Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import re
import sys
from datetime import date

import growth_common as g
from growth_common import InputError

ABSOLUTE = (r"best|fastest|cheapest|easiest|safest|leading|number one|no\. ?1|#1|only|guarantee[ds]?|guaranteed|always|never|"
            r"instant(?:ly)?|risk[- ]free|proven|clinically|scientifically|certified|award[- ]winning|unlimited|most \w+|"
            r"every (?:customer|company|team|business|user)|everyone|zero risk|cures?|eliminates?|world[- ]class")
PRESSURE = r"last chance|only \d+ left|ends (?:today|tonight|soon)|limited time|hurry|selling fast|almost gone|today only"
OTHERS = (r"customers say|rated|reviews?|studies show|research shows|experts|doctors|trusted by|recommended by|"
          r"loved by|join (?:over )?[\d,]+")
NUMBER = re.compile(r"(?:[$£€]\s?)?\d[\d,]*(?:\.\d+)?\s?(?:%|x\b|k\b|m\b|bn\b|million\b|billion\b|percent\b)?", re.I)
WORDS = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten".split())}
FRACTIONS = {"half": "50%", "a third": "33%", "a quarter": "25%", "double": "2x", "twice": "2x", "triple": "3x"}


def plain(text):
    return re.sub(r"\s+", " ", re.sub(r"[*_`>#]", " ", text)).strip()


def sentences(text):
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        for part in re.split(r"(?<=[.!?])\s+", plain(line)):
            if part:
                out.append((i, part))
    return out


def numbers(text):
    """Numbers in one comparable form: 10,000 and 10k match, 40% and 40 percent match."""
    found = []
    for match in NUMBER.finditer(text):
        raw = match.group().lower().replace(",", "").replace(" ", "")
        coin = raw[0] if raw[0] in "$£€" else ""
        body = raw.lstrip("$£€").replace("percent", "%")
        digits = re.match(r"[\d.]+", body).group()
        tail = body[len(digits):]
        scale = {"k": 1e3, "m": 1e6, "million": 1e6, "bn": 1e9, "billion": 1e9}.get(tail)
        value = float(digits.rstrip(".")) * (scale or 1)
        found.append((coin, f"{value:g}", tail if tail in ("%", "x") else "", match.group().strip()))
    low = text.lower()
    for word, stands in FRACTIONS.items():
        if re.search(rf"\b{word}\b", low):
            found.append(("", stands.rstrip("%x"), stands[-1], word))
    return found


def key_words(text):
    skip = set("the and for with that this from your you our are was has have can will more less than into over just get "
               "all one per not but its it's they their who what when how a an of to in on by is be as at or we us".split())
    return {re.sub(r"(ing|ed|es|s)$", "", w) for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in skip}


def claims(args, s):
    try:
        with open(args.draft, encoding="utf-8-sig") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError) as error:
        raise InputError(f"cannot read {args.draft}: {error}")
    today = g.day(args.today, "--today") if args.today else date.today()
    facts = []
    if args.facts:
        for row in g.read_rows(args.facts, ("claim", "source"), ("checked", "expires"))[0]:
            if not row["source"]:
                raise InputError(f"{row['line']}: every claim needs a source")
            ends = g.day(row["expires"], row["line"]) if row.get("expires") else None
            facts.append({"text": row["claim"], "source": row["source"], "ends": ends,
                          "numbers": {n[:3] for n in numbers(row["claim"])}, "words": key_words(row["claim"])})
    stop, ask, fine = [], [], []
    for line, sentence in sentences(text):
        found = numbers(sentence)
        strong = [m.group() for m in re.finditer(rf"(?<!\w)(?:{ABSOLUTE})(?!\w)", sentence, re.I)]
        push = [m.group() for m in re.finditer(rf"\b(?:{PRESSURE})\b", sentence, re.I)]
        others = [m.group() for m in re.finditer(rf"\b(?:{OTHERS})\b", sentence, re.I)]
        if not (found or strong or push or others):
            continue
        words = key_words(sentence)
        backing = sorted((f for f in facts if len(f["words"] & words) >= 1), key=lambda f: -len(f["words"] & words))
        where = f"line {line}: \"{sentence[:140]}\""
        missing, used = [], []
        for coin, value, unit, raw in found:
            hit = next((f for f in backing if (coin, value, unit) in f["numbers"]), None)
            if hit is None:
                missing.append(raw)
            elif hit["ends"] and hit["ends"] < today:
                stop.append((where, f"{raw}: the proof expired on {hit['ends']}"))
            else:
                used.append(hit)
        if missing:
            near = backing[0] if backing and len(backing[0]["words"] & words) >= 2 else None
            stop.append((where, f"no proof on file for {', '.join(missing)}"
                         + (f". Closest fact says: \"{near['text']}\"" if near else "")))
        for term in strong:
            if not any(re.search(rf"(?<!\w){re.escape(term)}(?!\w)", f["text"], re.I) for f in facts):
                ask.append((where, f"\"{term}\" is a claim someone could ask you to prove"))
        for term in push:
            ask.append((where, f"\"{term}\" must be true on the day people read it"))
        if others and not used and not missing:
            ask.append((where, f"\"{others[0]}\" needs a real source you can show"))
        if used and not missing:
            fine.append((where, "; ".join(sorted({f["source"] for f in used}))))
    print("CLAIMS CHECK")
    print(f"{len(facts)} facts on file.\n" if facts else "No proof file given, so every number is unproven until you add one.\n")
    for title, items in (("REMOVE OR PROVE", stop), ("CHECK BY HAND", ask), ("BACKED BY YOUR FILE", fine)):
        print(f"{title}: {len(items)}")
        for where, why in items:
            print(f"  - {where}\n    {why}")
    print("\nThis finds numbers and strong words. It cannot tell whether a backed number is used in the right context, "
          "so read those lines yourself. A claim can also mislead with no number in it.")
    if stop:
        print("VERDICT: NOT READY")
    elif ask:
        print("VERDICT: READY ONCE SOMEONE CHECKS THE LINES ABOVE")
    else:
        print("VERDICT: NO UNPROVEN CLAIMS FOUND")


def versions(args, s):
    rows, _ = g.read_rows(args.file, ("version", "changes", "text"))
    if len(rows) < 2:
        raise InputError("needs a control and at least one other version. The first row is the control")
    control = rows[0]
    print("ARE THESE VERSIONS WORTH TESTING?")
    print(f"Control: {control['version']}\n")
    base, seen, bad = key_words(control["text"]), {}, 0
    for row in rows[1:]:
        problems = []
        ideas = [i.strip() for i in re.split(r"[;,+/&]|\band\b", row["changes"]) if i.strip()]
        if not ideas:
            problems.append("does not say what it changes, so a win would teach you nothing")
        elif len(ideas) > 1:
            problems.append(f"changes {len(ideas)} things ({', '.join(ideas)}). If it wins you will not know which one worked")
        words = key_words(row["text"])
        shared = len(words & base) / max(1, len(words | base))
        if shared > 0.7:
            problems.append(f"{shared:.0%} of its key words match the control. Small wording changes rarely make a difference you can measure")
        for name, other in seen.items():
            if len(words & other) / max(1, len(words | other)) > 0.7:
                problems.append(f"nearly the same as {name}. Drop one")
        seen[row["version"]] = words
        if args.limit and len(row["text"]) > args.limit:
            problems.append(f"{len(row['text'])} characters, over the {args.limit} limit")
        new = [n[3] for n in numbers(row["text"]) if n[:3] not in {m[:3] for m in numbers(control["text"])}]
        if new:
            problems.append(f"adds a number ({', '.join(new)}). Check it with: claims")
        bad += bool(problems)
        print(f"{row['version']}: " + ("fine" if not problems else ""))
        for item in problems:
            print(f"  - {item}")
    if args.weekly and args.rate:
        arms = len(rows)
        reach = g.smallest_lift(args.rate, args.weekly * s["max_weeks"] / arms, s["alpha"] / (arms - 1), s["power"])
        two = g.smallest_lift(args.rate, args.weekly * s["max_weeks"] / 2, s["alpha"], s["power"])
        print(f"\nWith {arms} versions and {int(s['max_weeks'])} weeks, you could catch a lift of "
              f"{g.pct(reach, 0) if reach else 'nothing realistic'} or more. With 2 versions: {g.pct(two, 0) if two else 'nothing realistic'}.")
    print(f"\n{len(rows) - 1 - bad} of {len(rows) - 1} ready. Size and read the test with growth-measure, and log it before launch.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    c = commands.add_parser("claims", help="check a draft against your proof")
    c.add_argument("draft")
    c.add_argument("--facts", help="CSV: claim,source")
    c.add_argument("--today", help="use this date instead of today, as 2027-01-31")
    c.set_defaults(run=claims)
    c = commands.add_parser("versions", help="check test versions")
    c.add_argument("file")
    c.add_argument("--limit", type=int, help="most characters allowed")
    c.add_argument("--weekly", type=float, help="people a week who will see the test")
    c.add_argument("--rate", type=float, help="current conversion rate, 0.03 for 3%%")
    c.set_defaults(run=versions)
    args = parser.parse_args()
    try:
        args.run(args, g.settings())
    except InputError as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
