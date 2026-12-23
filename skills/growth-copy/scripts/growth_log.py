#!/usr/bin/env python3
"""One shared log of growth decisions, kept as growth-log.csv in your working folder.

Commands (add -h after any of them for its options):
  add      log a proposed move, test or budget change
  approve  record who approved it
  close    record what happened and what was learned
  check    find past entries like an idea, before trying it again
  due      list open decisions, overdue first
  list     show every entry

The file opens in any spreadsheet. Only the Python standard library is needed.
"""
import argparse
import csv
import os
import re
import sys
import tempfile
from datetime import date

from growth_common import InputError, day

FIELDS = ["id", "logged", "kind", "status", "area", "segment", "change", "metric", "baseline", "target",
          "stop_rule", "decision_date", "owner", "risk", "evidence", "approved_by", "approved_on",
          "closed_on", "outcome", "result", "learning"]
KINDS = ["move", "test", "budget"]
OUTCOMES = ["won", "lost", "unclear", "stopped"]
NEEDS_APPROVAL = 3  # risk levels are explained in references/evidence-and-risk.md
COMMON = set("the a an and or to of for on in with our we by from at is it new test try move change "
             "have has had did does do should before after this that already ever run ran any what".split())


def protect(value):
    """Stop a spreadsheet from running a cell as a formula."""
    text = " ".join(str(value).split())
    if text[:1] in "=@" or (text[:1] in "+-" and not re.fullmatch(r"[+-][\d.,]+%?", text)):
        return "'" + text if text else text
    return text


def load(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            missing = [f for f in FIELDS if f not in (reader.fieldnames or [])]
            if missing:
                raise InputError(f"{path} is missing columns: {', '.join(missing)}")
            extra = [f for f in reader.fieldnames if f not in FIELDS]
            if extra:
                raise InputError(f"{path} has columns this tool would drop: {', '.join(map(str, extra))}")
            rows = []
            for row in reader:
                if None in row:
                    raise InputError(f"{path} line {reader.line_num} has too many values")
                rows.append({k: v or "" for k, v in row.items()})
            return rows
    except (OSError, UnicodeDecodeError) as error:
        raise InputError(f"cannot read {path}: {error}")


def save(path, rows):
    folder = os.path.dirname(os.path.abspath(path))
    handle, temporary = tempfile.mkstemp(dir=folder, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", newline="", encoding="utf-8") as out:
            writer = csv.DictWriter(out, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise


def find(rows, wanted):
    for row in rows:
        if row["id"].lower() == wanted.lower():
            return row
    raise InputError(f"no entry called {wanted}")


def show(stored):
    # The leading quote only protects spreadsheets, so leave it out on screen.
    row = {k: v[1:] if v[:1] == "'" and v[1:2] in tuple("=@+-") else v for k, v in stored.items()}
    print(f"{row['id']}  {row['status'].upper()}{': ' + row['outcome'] if row['outcome'] else ''}  "
          f"[{row['kind']}] {row['change']}")
    where = " / ".join(x for x in (row["area"], row["segment"]) if x)
    print(f"    {where}. Metric: {row['metric']}, from {row['baseline']} to {row['target']}. "
          f"Owner: {row['owner']}. Risk {row['risk']}, evidence {row['evidence']}.")
    if row["status"] == "closed":
        print(f"    Closed {row['closed_on']}. Result: {row['result']} Learned: {row['learning']}")
    else:
        print(f"    Stop if: {row['stop_rule']}. Decide on {row['decision_date']}.")


def words(text):
    found = set()
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if word in COMMON or len(word) < 3:
            continue
        for ending in ("ing", "ed", "es", "s"):
            if word.endswith(ending) and len(word) - len(ending) >= 4:
                word = word[:-len(ending)]
                break
        found.add(word.rstrip("e"))
    return found


def add(args, rows, today):
    decide = day(args.decision_date, "--decision-date")
    if decide <= today:
        raise InputError("--decision-date must be after today")
    for name in ("area", "change", "metric", "baseline", "target", "stop_rule", "owner"):
        if not str(getattr(args, name)).strip():
            raise InputError(f"--{name.replace('_', '-')} cannot be empty")
    highest = max([int(m.group(1)) for r in rows if (m := re.fullmatch(r"G-(\d+)", r["id"]))] or [0])
    waiting = args.risk >= NEEDS_APPROVAL
    row = dict.fromkeys(FIELDS, "")
    row.update(id=f"G-{highest + 1:03}", logged=today.isoformat(), kind=args.kind,
               status="needs approval" if waiting else "open", area=protect(args.area),
               segment=protect(args.segment), change=protect(args.change), metric=protect(args.metric),
               baseline=protect(args.baseline), target=protect(args.target), stop_rule=protect(args.stop_rule),
               decision_date=decide.isoformat(), owner=protect(args.owner), risk=str(args.risk),
               evidence=str(args.evidence))
    similar = matches(rows, args.change + " " + args.area)
    rows.append(row)
    print(f"Logged {row['id']}.")
    if waiting:
        print(f"Risk {args.risk}: do not start until a named person approves it. "
              f"Then run: approve {row['id']} --by NAME")
    if similar:
        print("Similar past entries:")
        for other in similar[:3]:
            show(other)
    return True


def matches(rows, text):
    wanted = words(text)
    scored = []
    for row in rows:
        shared = wanted & words(" ".join((row["area"], row["segment"], row["change"], row["learning"])))
        if len(shared) >= min(2, len(wanted)) and shared:
            scored.append((len(shared), row["logged"], row))
    return [r for _, _, r in sorted(scored, key=lambda s: s[:2], reverse=True)]


def approve(args, rows, today):
    row = find(rows, args.id)
    if row["status"] != "needs approval":
        raise InputError(f"{row['id']} is {row['status']}, so there is nothing to approve")
    if not args.by.strip():
        raise InputError("--by needs a person's name")
    row.update(status="open", approved_by=protect(args.by), approved_on=today.isoformat())
    print(f"{row['id']} approved by {args.by}.")
    return True


def close(args, rows, today):
    row = find(rows, args.id)
    if row["status"] == "closed":
        raise InputError(f"{row['id']} is already closed. Log a new entry instead of rewriting history.")
    if row["status"] == "needs approval" and args.outcome != "stopped":
        raise InputError(f"{row['id']} was never approved. Approve it first, or close it as stopped.")
    if not args.result.strip() or not args.learning.strip():
        raise InputError("--result and --learning cannot be empty")
    row.update(status="closed", outcome=args.outcome, closed_on=today.isoformat(),
               result=protect(args.result), learning=protect(args.learning))
    if args.evidence:
        row["evidence"] = str(args.evidence)
    if today < day(row["decision_date"], row["id"]) and args.outcome in ("won", "lost"):
        print(f"Note: closed before its decision date, {row['decision_date']}. Early calls are less reliable.")
    print(f"{row['id']} closed as {args.outcome}.")
    return True


def check(args, rows, today):
    found = matches(rows, args.idea)
    if not found:
        print(f"Nothing similar in the log ({len(rows)} entries). That covers only what was logged.")
    for row in found:
        show(row)


def due(args, rows, today):
    waiting = sorted((r for r in rows if r["status"] != "closed"), key=lambda r: r["decision_date"])
    if not waiting:
        print("No open decisions.")
    for row in waiting:
        days = (day(row["decision_date"], row["id"]) - today).days
        print(f"OVERDUE by {-days} days" if days < 0 else "DUE TODAY" if days == 0 else f"In {days} days")
        show(row)


def show_all(args, rows, today):
    if not rows:
        print("The log is empty.")
    for row in rows:
        show(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--log", default="growth-log.csv", help="log file (default: growth-log.csv here)")
    parser.add_argument("--today", help="use this date instead of today, as 2027-01-31")
    commands = parser.add_subparsers(dest="command", required=True)

    c = commands.add_parser("add", help="log a proposed move")
    c.add_argument("--kind", choices=KINDS, default="move")
    c.add_argument("--area", required=True, help="funnel stage or channel")
    c.add_argument("--segment", default="")
    c.add_argument("--change", required=True, help="what will be different")
    c.add_argument("--metric", required=True, help="the one number that decides it")
    c.add_argument("--baseline", required=True)
    c.add_argument("--target", required=True)
    c.add_argument("--stop-rule", required=True, help="what makes you stop early")
    c.add_argument("--decision-date", required=True, help="as 2027-01-31")
    c.add_argument("--owner", required=True)
    c.add_argument("--risk", type=int, choices=range(5), required=True, help="0 to 4")
    c.add_argument("--evidence", type=int, choices=range(1, 6), required=True, help="1 to 5")
    c.set_defaults(run=add)

    c = commands.add_parser("approve", help="record an approval")
    c.add_argument("id")
    c.add_argument("--by", required=True)
    c.set_defaults(run=approve)

    c = commands.add_parser("close", help="record a result")
    c.add_argument("id")
    c.add_argument("--outcome", choices=OUTCOMES, required=True)
    c.add_argument("--result", required=True, help="the number, with its range if you have one")
    c.add_argument("--learning", required=True, help="what to do differently next time")
    c.add_argument("--evidence", type=int, choices=range(1, 6), help="evidence level now")
    c.set_defaults(run=close)

    c = commands.add_parser("check", help="find past entries like an idea")
    c.add_argument("idea")
    c.set_defaults(run=check)
    commands.add_parser("due", help="open decisions").set_defaults(run=due)
    commands.add_parser("list", help="every entry").set_defaults(run=show_all)

    args = parser.parse_args()
    try:
        today = day(args.today, "--today") if args.today else date.today()
        rows = load(args.log)
        if args.run(args, rows, today):
            save(args.log, rows)
    except InputError as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
