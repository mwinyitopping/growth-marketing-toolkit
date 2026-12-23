#!/usr/bin/env python3
"""Turn an export from any ad platform into the shared spend file.

Usage, once per platform, adding each one to the same file:
  python3 convert.py google.csv --date Day --spend Cost --conversions Conversions \\
      --channel "Google Ads" --out spend.csv
  python3 convert.py linkedin.csv --date Date --spend "Total spent" --conversions Leads \\
      --channel "LinkedIn Ads" --out spend.csv --append

Use the column names in your own export. To see them:
  python3 convert.py export.csv --columns

The spend file: date,platform,channel,campaign,segment,market,currency,spend,clicks,impressions,conversions,revenue
If campaign names follow the shared format (Type | Mode | Segment | Market), segment and market are filled in for you.

Only the Python standard library is needed (Python 3.9 or newer).
"""
import argparse
import csv
import os
import re
import sys
from collections import defaultdict
from datetime import datetime

from growth_common import InputError, money, number

FIELDS = ["date", "platform", "channel", "campaign", "segment", "market", "currency", "spend", "clicks",
          "impressions", "conversions", "revenue"]
NUMBERS = ["spend", "clicks", "impressions", "conversions", "revenue"]
FORMATS = {"ymd": ["%Y-%m-%d", "%Y/%m/%d", "%Y%m%d"], "mdy": ["%m/%d/%Y", "%m/%d/%y", "%m-%d-%Y"],
           "dmy": ["%d/%m/%Y", "%d/%m/%y", "%d-%m-%Y", "%d.%m.%Y"],
           "words": ["%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y"]}
EMPTY = {"", "--", "-", "n/a", "null"}


def table(path):
    """Read a CSV or tab separated export in the encodings platforms use."""
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except OSError as error:
        raise InputError(f"cannot read {path}: {error}")
    for encoding in ("utf-16",) if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise InputError(f"{path}: unknown text encoding. Save it as CSV UTF-8")
    lines = text.splitlines()
    tabs = sum(line.count("\t") for line in lines[:20]) > sum(line.count(",") for line in lines[:20])
    return list(csv.reader(lines, delimiter="\t" if tabs else ","))


def find_header(rows, wanted, path):
    """Platforms put a title and date range above the header, so look for the row that holds the wanted columns."""
    want = [w.strip().lower() for w in wanted]
    for i, row in enumerate(rows[:50]):
        names = [c.strip().lower() for c in row]
        if all(w in names for w in want):
            double = [w for w in want if names.count(w) > 1]
            if double:
                raise InputError(f"{path}: column '{double[0]}' appears twice. Rename one and try again")
            return i, names
    widest = max(rows[:50], key=lambda r: sum(bool(c.strip()) for c in r), default=[])
    raise InputError(f"{path}: no row has all of these columns: {', '.join(wanted)}. It has: {', '.join(widest)}")


def read_dates(values, order, path):
    orders = [order] if order else ["ymd", "words", "mdy", "dmy"]
    fits = {}
    for name in orders:
        for pattern in FORMATS[name]:
            try:
                fits[name] = {v: datetime.strptime(v, pattern).date() for v in values}
                break
            except ValueError:
                continue
    if not fits:
        raise InputError(f"{path}: cannot read dates such as '{next(iter(values))}'. Add --date-order mdy or dmy")
    if "mdy" in fits and "dmy" in fits and fits["mdy"] != fits["dmy"]:
        raise InputError(f"{path}: '{next(iter(values))}' could be month first or day first. Add --date-order mdy or --date-order dmy")
    return next(iter(fits.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("export")
    parser.add_argument("--columns", action="store_true", help="only show the columns in the export")
    for name in ("date", "spend"):
        parser.add_argument(f"--{name}", help=f"name of the {name} column")
    for name in ("conversions", "revenue", "clicks", "impressions", "campaign", "currency"):
        parser.add_argument(f"--{name}", help=f"name of the {name} column, if there is one")
    parser.add_argument("--channel", help="channel for every row, such as \"Google Ads\"")
    parser.add_argument("--channel-column", help="or the name of the column that holds the channel")
    parser.add_argument("--channel-by", choices=("type", "segment"), help="or build the channel from this part of the campaign name")
    parser.add_argument("--platform", help="platform for every row (default: the channel)")
    parser.add_argument("--date-order", choices=("mdy", "dmy"), help="for dates such as 03/04/2027")
    parser.add_argument("--out", default="spend.csv")
    parser.add_argument("--append", action="store_true", help="add to the file instead of replacing it")
    args = parser.parse_args()
    try:
        run(args)
    except InputError as error:
        sys.exit(f"Error: {error}")


def run(args):
    rows = table(args.export)
    if args.columns:
        widest = max(rows[:50], key=lambda r: sum(bool(c.strip()) for c in r), default=[])
        print("\n".join(c for c in widest if c.strip()))
        return
    if not args.date or not args.spend or not (args.channel or args.channel_by or args.channel_column):
        raise InputError("needs --date, --spend, and one of --channel, --channel-column or --channel-by. Run with --columns to see the names")
    if args.channel_by and not args.campaign:
        raise InputError("--channel-by reads campaign names, so add --campaign")
    if args.channel_by and not args.platform:
        raise InputError("--channel-by also needs --platform, such as \"Google Ads\"")
    if os.path.exists(args.out) and not args.append:
        raise InputError(f"{args.out} exists. Add --append, or use another --out")
    chosen = {n: getattr(args, n) for n in ("date", "spend", "conversions", "revenue", "clicks", "impressions", "campaign", "currency")
              if getattr(args, n)}
    if args.channel_column:
        chosen["channel"] = args.channel_column
    start, names = find_header(rows, chosen.values(), args.export)
    place = {n: names.index(c.strip().lower()) for n, c in chosen.items()}

    kept, skipped, copies, seen = [], [], [], set()
    for i, row in enumerate(rows[start + 1:], start + 2):
        cell = {n: row[p].strip() if p < len(row) else "" for n, p in place.items()}
        if not any(c.strip() for c in row):
            continue
        # Total rows have no date. Adding them would double the spend.
        if not re.search(r"\d", cell["date"]) or any(re.match(r"(?i)(grand )?total\b", c.strip()) for c in row):
            skipped.append(i)
            continue
        if tuple(row) in seen:
            copies.append(i)
            continue
        seen.add(tuple(row))
        cell["line"] = i
        kept.append(cell)
    if not kept:
        raise InputError(f"{args.export}: no rows with a date")
    dates = read_dates({c["date"].split("T")[0] for c in kept}, args.date_order, args.export)

    sums, off_format, coins = {}, set(), set()
    for cell in kept:
        campaign = " ".join(cell.get("campaign", "").split())
        parts = [p.strip() for p in campaign.split("|")]
        fits = len(parts) >= 4 and all(parts[:4])
        if campaign and not fits:
            off_format.add(campaign)
        if args.channel_by and not fits:
            raise InputError(f"{args.export} line {cell['line']}: '{campaign}' does not follow Type | Mode | Segment | Market, "
                             "so --channel-by cannot read it. Rename it, or use --channel")
        if args.channel_column and not cell["channel"]:
            raise InputError(f"{args.export} line {cell['line']}: the channel is empty")
        channel = args.channel or cell.get("channel") or f"{args.platform} {parts[0] if args.channel_by == 'type' else parts[2]}"
        when = dates[cell["date"].split("T")[0]]
        coin = cell.get("currency", "").upper()
        coins.add(coin)
        key = (when, args.platform or args.channel or channel, channel, campaign, parts[2] if fits else "", parts[3] if fits else "", coin)
        total = sums.setdefault(key, dict.fromkeys(NUMBERS, 0.0))
        for name in NUMBERS:
            if name in cell and cell[name].lower() not in EMPTY:
                value = re.sub(r"^[A-Z]{3}\s?|^[A-Z]{1,2}(?=[$£€])|\s?[A-Z]{3}$", "", cell[name])
                if re.search(r",\d{2}$", value):
                    raise InputError(f"{args.export} line {cell['line']}: '{cell[name]}' uses a decimal comma. Export it with decimal points")
                total[name] += number(value, f"{args.export} line {cell['line']} {chosen[name]}")

    old = []
    if args.append and os.path.exists(args.out):
        with open(args.out, newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != FIELDS:
                raise InputError(f"{args.out} is not a file made by this tool")
            old = list(reader)
        known = {(r["date"], r["channel"], r["campaign"]) for r in old}
        clash = sorted(k for k in ((k[0].isoformat(), k[2], k[3]) for k in sums) if k in known)
        if clash:
            raise InputError(f"{args.out} already has {clash[0][1]} on {clash[0][0]}. Adding it again would count the spend twice")
        coins |= {r["currency"] for r in old}
    if len(coins - {""}) > 1:
        raise InputError(f"more than one currency: {', '.join(sorted(coins - {''}))}. Convert to one first, because this adds spend together")

    new = []
    for key in sorted(sums, key=str):
        when, platform, channel, campaign, segment, market, coin = key
        row = dict(zip(FIELDS, [when.isoformat(), platform, channel, campaign, segment, market, coin]))
        for name in NUMBERS:
            row[name] = f"{round(sums[key][name], 4):g}" if name in place and sums[key][name] < 1e5 else (
                f"{sums[key][name]:.2f}" if name in place else "")
        new.append(row)
    with open(args.out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(sorted(old + new, key=lambda r: (r["date"], r["channel"], r["campaign"])))

    print(f"{args.out}: added {len(new)} rows" + (f" to the {len(old)} already there" if old else "") + ".")
    by_channel = defaultdict(lambda: [0.0, 0.0, set()])
    for key, total in sums.items():
        by_channel[key[2]][0] += total["spend"]
        by_channel[key[2]][1] += total["conversions"]
        by_channel[key[2]][2].add(key[0])
    for channel, (spend, conversions, days) in sorted(by_channel.items()):
        first, last = min(days), max(days)
        gaps = (last - first).days + 1 - len(days)
        print(f"  {channel}: {first} to {last}, spend {money(spend)}, {conversions:,.0f} conversions"
              + (f". {gaps} days have no row, which Pace reads as missing data. Add them as zero if nothing ran" if gaps else ""))
    print("Check these totals against the platform's own screen before you use the file.")
    if copies:
        print(f"Left out {len(copies)} rows that repeat an earlier row exactly: lines {', '.join(map(str, copies[:5]))}. "
              "Likely exported twice, so check the bill for those days.")
    if skipped:
        print(f"Skipped {len(skipped)} rows with no date or marked total: lines {', '.join(map(str, skipped[:5]))}.")
    if "" in coins and len(coins) > 1:
        print(f"Some rows have no currency. They are added to {', '.join(sorted(coins - {''}))} rows, so make sure they match.")
    if off_format:
        some = sorted(off_format)[:3]
        print(f"{len(off_format)} campaign names do not follow Type | Mode | Segment | Market, such as '{some[0]}'. Segment and market are blank for those.")


if __name__ == "__main__":
    main()
