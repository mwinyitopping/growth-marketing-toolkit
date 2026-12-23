---
name: growth-pace
description: "Check whether ad spend will land on budget and where to move money. Forecasts month end by weekday, judges each channel's cost per conversion with its range, spots channels at their ceiling, and sets daily amounts, with room for a sale or launch. Also turns exports from any ad platform into one spend file. Use for budget pacing, overspend or underspend, reallocating budget between channels, or merging spend from Google, Meta, LinkedIn and others."
---

# Growth Pace

Will the budget land where it should, and is any of it going to the wrong place? Bringing a wasteful campaign back to its budget is still waste.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and do not work out statistics by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## Get the numbers

1. Turn the exports into one spend file. Use `--channel-column` if the file already names the channel, or `--channel "Google Ads"` for one platform's export, with `--append` for the next one. Keep the campaign column if there is one.

```
python3 SKILL/scripts/convert.py export.csv --columns
python3 SKILL/scripts/convert.py export.csv --date Day --spend Cost --conversions Orders --campaign Campaign --channel-column Channel --out spend.csv
```

2. Write `plan.csv` from the budgets they gave you: `channel,budget,max_cost,locked`. `max_cost` is the most one conversion is worth. `locked` is yes for a channel in a running test.
3. Run it. `--lag-days` is how long a click takes to become a conversion. `--event` gives a sale or launch more of the money: `:3` means three times a normal day.

```
python3 SKILL/scripts/pace.py spend.csv plan.csv --start 2027-01-01 --end 2027-01-31 --lag-days 7 --event 2027-01-20:2027-01-24:3
```

## Turn it into a plan

- **On track means leave it alone.** If a channel lands within 5% of budget and its cost is fine, say "change nothing". Do not trim it to hit the number exactly.

- **Fix the campaign, not the channel.** If a channel is over budget and one campaign in it costs more than a conversion is worth, pausing that one is usually the whole answer. Leave the good campaign alone. Do not shave everything.
- **The budgets are decisions someone already made.** Plan to use them where the money pays. Under budget is right only where the next conversion would cost more than it is worth. Then say how much stays unspent.
- **Big days get the money.** If a sale or launch is coming, being under pace now is sensible. Hold back and spend it then. Before the event, stay close to today's level. If they say conversion doubled last time, a weight of 2 to 3 is a fair start. Say it rests on last year.
- **Recent days are not finished.** With a delay, the last days show spend without their conversions. Do not call that a cost problem or a fault. Judge on the older days.
- **A rising cost is a warning** against giving that campaign more, even if its average is still fine. The script says so when one moves by 20% or more. Tell them, and say if it could be chance. Do not hide it because you left out recent days.
- **A one-off day is not a trend.** The script lists odd days that have ended. Say what they cost and what they brought.
- Weekends may run differently from weekdays. Give weekday and weekend amounts if they do.
- Cutting a channel that is under its limit, or raising one that is over it, needs a reason in words.
- Give campaign amounts when they gave you campaigns.

## Write the answer

You already write good marketing advice. The script is here so the numbers under it are right. Use what it finds, and think past it.

- **Deliver the thing they asked for, finished enough to use today.** If they asked for budgets, give budgets. If they asked for emails, write the emails.
- **Lead with one plan.** The simplest change that fixes most of the problem beats a table of small ones. Give one number per setting. If an input is unclear, take the natural reading and say in one line what changes if it is wrong.
- Give every claim in their request a verdict, and say what a boss, agency or tool got wrong and why.
- Name what they did not ask about only if it changes the plan.
- Be honest about what the data cannot show, in one short list near the end.
- Leave out script names, checks that passed, who should approve what, and tests they did not ask for and cannot run.
- 400 to 700 words is usual, without counting copy you wrote for them.

Open with where it lands and the one change that matters most. Then one table: budget, spent so far, where it lands today, set to, where it lands then. Then when to look again, and what each platform should show as spent on that day.

## Log the decision

After they choose, offer in one line to log it. If they agree:

```
python3 SKILL/scripts/growth_log.py add --kind budget --area "..." --change "..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 3 --evidence 2
```

Every toolkit skill writes to the same `growth-log.csv`. The scales are in `references/evidence-and-risk.md`. You recommend. You never change a live account.

## B2B and B2C

- **B2B**: conversions are few and late. Judge over 28 days or more, on qualified leads if they have them.
- **B2C**: set the limit from margin, not from revenue. Plan around sales and paydays.

## Limits

- Platforms claim more conversions than they cause. growth-measure checks that.
- The 5%, 10% and 20% lines are house rules. Change them in `growth-settings.json`.
- For Google Ads work, use [google-ads-toolkit](https://github.com/mwinyitopping/google-ads-toolkit). It uses the same campaign names.
