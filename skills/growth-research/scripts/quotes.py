#!/usr/bin/env python3
"""Check customer quotes word for word, and see which campaign angles are ready.

  python3 quotes.py quotes.csv --sources sources
  python3 quotes.py quotes.csv --sources sources --angles angles.csv

quotes.csv: quote,file,person,kind,theme
  quote   the exact words        file   name of the source file, inside the --sources folder
  person  a label such as P01    kind   call, review, ticket, lost deal, refund ...
angles.csv: theme,angle,proof,proof_source,offer and optionally idea
  one row per angle. Leave proof or offer empty if there is none.

Sources are text files: .txt, .md, .csv, .vtt, .srt. Save a PDF or Word file as text first.
Line breaks and curly quote marks may differ. Every word must match.
Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

import growth_common as g
from growth_common import InputError

BINARY = (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".pptx", ".rtf", ".mp3", ".mp4", ".m4a", ".wav")
CONTACT = re.compile(r"[\w.+-]+@[\w-]+\.\w+|(?<!\w)\+?\d(?:[\s().-]?\d){8,}(?!\w)")
MARKS = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2026": "...", "\u00a0": " "})


def plain(text):
    """Same words, one kind of space and quote mark. A spreadsheet doubles its quote marks."""
    return " ".join(text.translate(MARKS).replace('""', '"').split())


def key(text):
    return " ".join(text.lower().split())


def load_source(folder, name, where):
    path = (folder / name).resolve()
    if folder.resolve() not in path.parents:
        raise InputError(f"{where}: '{name}' is outside the sources folder")
    if path.suffix.lower() in BINARY:
        raise InputError(f"{where}: '{name}' is not a text file. Save it as .txt first")
    if not path.is_file():
        return None
    try:
        return plain(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError) as error:
        raise InputError(f"cannot read {path}: {error}")


def whole(words, text):
    """True if the words appear, and do not start or stop in the middle of a word."""
    return re.search(r"(?<!\w)" + re.escape(words) + r"(?!\w)", text) is not None


def why_missing(words, text):
    if whole(words.lower(), text.lower()):
        return "capital letters differ from the source"
    if "..." in words or "[" in words:
        return "shortened or edited. Quote one unbroken piece"
    # Longest run of words from the start that is in the source shows where it goes wrong.
    parts = words.split()
    good = 0
    while good < len(parts) and " ".join(parts[:good + 1]).lower() in text.lower():
        good += 1
    if good >= 3:
        return f"matches up to \"{' '.join(parts[max(0, good - 4):good])}\", then differs"
    return "not in this file"


def check(rows, folder):
    good, bad, seen, cache = [], [], {}, {}
    for row in rows:
        for column in ("quote", "file", "person", "kind", "theme"):
            if not row[column]:
                raise InputError(f"{row['line']}: {column} is empty")
        name = row["file"]
        if name not in cache:
            cache[name] = load_source(folder, name, row["line"])
        words = plain(row["quote"]).strip('"').strip()
        if not words:
            raise InputError(f"{row['line']}: quote is empty")
        if cache[name] is None:
            bad.append((row, f"there is no file '{name}' in the sources folder"))
        elif not whole(words, cache[name]):
            bad.append((row, why_missing(words, cache[name])))
        elif (key(words), name, key(row["theme"])) in seen:
            bad.append((row, f"same quote as {seen[(key(words), name, key(row['theme']))]}"))
        else:
            seen[(key(words), name, key(row["theme"]))] = row["line"]
            good.append(row)
    return good, bad


def themes(rows):
    found = defaultdict(lambda: {"name": "", "people": defaultdict(int), "kinds": set(), "quotes": 0})
    for row in rows:
        theme = found[key(row["theme"])]
        theme["name"] = theme["name"] or row["theme"]
        theme["people"][key(row["person"])] += 1
        theme["kinds"].add(key(row["kind"]))
        theme["quotes"] += 1
    return found


def heard(theme):
    people, kinds = len(theme["people"]), sorted(theme["kinds"])
    return f"{people} {'person' if people == 1 else 'people'}, {', '.join(kinds)}"


def report_angles(path, found, minimum):
    rows, columns = g.read_rows(path, ("theme", "angle", "proof", "proof_source", "offer"), ("idea",))
    groups, used, ideas = defaultdict(list), set(), {}
    for row in rows:
        if not row["theme"] or not row["angle"]:
            raise InputError(f"{row['line']}: theme and angle are both needed")
        idea = row.get("idea", "")
        if idea:
            if not re.fullmatch(r"idea\d{3,}", idea):
                raise InputError(f"{row['line']}: write the ID like idea014, in small letters")
            if idea in ideas:
                raise InputError(f"{row['line']}: {idea} is already used on {ideas[idea]}. One ID, one idea")
            ideas[idea] = row["line"]
        used.add(key(row["theme"]))
        theme = found.get(key(row["theme"]))
        people = len(theme["people"]) if theme else 0
        lacks = []
        if not row["proof"]:
            lacks.append("proof")
        elif not row["proof_source"]:
            lacks.append("a source for its proof")
        if not row["offer"]:
            lacks.append("an offer")
        if not theme:
            group = "NO QUOTE"
        elif people < minimum:
            group = "TOO FEW PEOPLE"
        elif lacks and lacks != ["an offer"]:
            group = "NEEDS PROOF"
        elif lacks:
            group = "NEEDS AN OFFER"
        else:
            group = "READY"
        groups[group].append((-people, row, theme, lacks))
    print("\nANGLES")
    notes = {"READY": "said by enough people, with proof and an offer", "NEEDS PROOF": "do not run it yet",
             "NEEDS AN OFFER": "proven, but nothing to do next", "NO QUOTE": "no checked quote stands behind it",
             "TOO FEW PEOPLE": f"heard from fewer than {minimum}. Ask more customers"}
    for group in ("READY", "NEEDS AN OFFER", "NEEDS PROOF", "TOO FEW PEOPLE", "NO QUOTE"):
        if not groups[group]:
            continue
        print(f"  {group}: {notes[group]}")
        for _, row, theme, lacks in sorted(groups[group], key=lambda item: item[0]):
            label = f"{row['idea']} " if row.get("idea") else ""
            print(f"    - {label}{row['angle']} ({heard(theme) if theme else 'nobody'})")
            if lacks:
                print(f"      Missing: {' and '.join(lacks)}")
    if not groups["READY"]:
        print("  Nothing is ready to run.")
    left = [theme for name, theme in found.items() if name not in used]
    if left:
        print("  Themes without an angle: " + "; ".join(f"{t['name']} ({heard(t)})" for t in left))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("quotes", help="CSV: quote,file,person,kind,theme")
    parser.add_argument("--sources", required=True, help="folder with the calls, reviews and tickets as text")
    parser.add_argument("--angles", help="CSV: theme,angle,proof,proof_source,offer and optionally idea")
    parser.add_argument("--min-people", type=int, default=3, help="people needed before a theme is a pattern (house rule, default 3)")
    args = parser.parse_args()
    try:
        if args.min_people < 1:
            raise InputError("--min-people must be at least 1")
        folder = Path(args.sources)
        if not folder.is_dir():
            raise InputError(f"there is no folder '{args.sources}'")
        rows, _ = g.read_rows(args.quotes, ("quote", "file", "person", "kind", "theme"))
        good, bad = check(rows, folder)
        print(f"QUOTES: {len(good)} of {len(rows)} found word for word")
        for row, reason in bad:
            print(f"  DROPPED {row['line']}: \"{row['quote'][:70]}\"\n    {row['file']}: {reason}")
        private = [row["line"] for row in rows if CONTACT.search(row["quote"]) or CONTACT.search(row["person"])]
        if private:
            print(f"  PRIVATE DETAILS: an email or phone number on {', '.join(private)}. Take it out.")
        found = dict(sorted(themes(good).items(), key=lambda item: -len(item[1]["people"])))
        if found:
            print("\nTHEMES, by number of people")
        for theme in found.values():
            print(f"  {theme['name']}: {heard(theme)}, {theme['quotes']} quote{'s' if theme['quotes'] != 1 else ''}")
            loudest, most = max(theme["people"].items(), key=lambda item: item[1])
            if most >= 3 and most > theme["quotes"] / 2:
                print(f"    LOUD VOICE: {most} of {theme['quotes']} quotes come from {loudest.upper()}")
            if len(theme["people"]) >= args.min_people and len(theme["kinds"]) == 1:
                print("    ONE KIND OF SOURCE: look for it somewhere else too")
        if args.angles:
            report_angles(args.angles, found, args.min_people)
        print("\nThis counts the people you listened to. It does not show how common a problem is among all customers.")
    except InputError as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
