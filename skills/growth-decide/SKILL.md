---
name: growth-decide
description: "Find what changed revenue between two periods and pick the few things worth fixing first, each with a metric, stop rule and decision date. Splits a funnel change by step and segment, separates real drops from shifts in traffic mix, and keeps the shared decision log. Use when someone asks why revenue, leads or conversion dropped, what to prioritize, where the bottleneck is, or for a weekly or monthly growth review."
---

# Growth Decide

Turn "numbers are down" into one main cause and a short list of things to do. The usual mistake is to attack the step with the lowest rate. A low rate alone means nothing. What matters is what dropped, what it costs, and what can be fixed.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and do not work out statistics by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## Get the numbers

One row per period, segment and funnel stage. Ask for channel, plan, country or device, because that is where the answer usually is.

```
python3 SKILL/scripts/funnel.py read funnel.csv --margin 0.70 --days 31,28
```

Sales cycles longer than two weeks: fill in `days_to_next` and add `--period-end 2026-12-31 --as-of 2027-01-15`. The script then marks the stages that are not finished.

For a list of ideas with costs, this shows how often one must work to pay for itself:

```
python3 SKILL/scripts/funnel.py worth --gain 12000 --months 6 --cost 9000
```

If there is a `growth-log.csv`, run `python3 SKILL/scripts/growth_log.py check "the idea"`. It may have been tried already.

## Turn it into a plan

- **Split the whole change first.** Show where all of it went in one small table that adds up: calendar, traffic, mix, the step that broke, the rest. A shorter month is part of it.
- **Compare per day** when periods differ in length, and warn if the next period will look better by itself.
- **Mix is not performance.** If more visitors came from a channel that always converts lower, the pages work as before. Then the question is whether that channel pays.
- **Unfinished is not a drop.** Give the date it can be judged, and build nothing on it.
- **Name the likely cause and how sure you are.** The funnel says where and when, not why. Match it with releases, prices and campaigns, then give the cheapest check that would confirm it.
- **Say what held steady**, segment by segment. It rules out other stories.
- **Fix, then recover, then prevent.** After the fix, ask if the people who got stuck can be won back, and what would have caught this sooner. Often these are the second and third moves.
- **Three moves at most**, in order, each with its worth, one number to watch, a person and a date. One is fine.
- **Choosing from a list**: check each idea against time, money and what was tried before. Work out the money for every idea that has numbers. A vendor's average is not evidence. Give a yes or a no to each, with the reason.
- Money for ads or a rebuild: say what it must bring to pay back, in customers and in cost per visit.

## Write the answer

You already write good marketing advice. The script is here so the numbers under it are right. Use what it finds, and think past it.

- **Deliver the thing they asked for, finished enough to use today.** If they asked for budgets, give budgets. If they asked for emails, write the emails.
- **Lead with one plan.** The simplest change that fixes most of the problem beats a table of small ones. Give one number per setting. If an input is unclear, take the natural reading and say in one line what changes if it is wrong.
- Give every claim in their request a verdict, and say what a boss, agency or tool got wrong and why.
- Name what they did not ask about only if it changes the plan.
- Be honest about what the data cannot show, in one short list near the end.
- Leave out script names, checks that passed, who should approve what, and tests they did not ask for and cannot run.
- 400 to 700 words is usual, without counting copy you wrote for them.

Open with what happened and the one cause that matters. Then the table that adds up, the moves in order, what not to do, and what you need from the people in the room. It should read well if they forward it to a leadership team as it is.

## Log the decision

After they choose, offer in one line to log it. If they agree:

```
python3 SKILL/scripts/growth_log.py add --kind move --area "..." --change "..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 2 --evidence 2
```

Every toolkit skill writes to the same `growth-log.csv`. The scales are in `references/evidence-and-risk.md`. They belong in the log, never in the answer. You recommend. You never change a live system.

Close entries when their date comes: `growth_log.py close G-001 --outcome unclear --result "..." --learning "..."`. Log losses too. `growth_log.py due` lists what is waiting.

## B2B and B2C

- **B2B**: count companies, not people. Small numbers late in the funnel swing by chance, so judge those stages over a quarter.
- **B2C**: compare with the same weeks last year if demand is seasonal. Split new from returning customers.

## Limits

The read shows where money was lost, not why. It compares two periods, so a season or a price change can explain part of it. "Larger than chance" uses a 5% line, which is a house rule.

Is a result real: growth-measure. Budget on track: growth-pace. Page or form problems: growth-cro. Channel choice: growth-paid-media.
