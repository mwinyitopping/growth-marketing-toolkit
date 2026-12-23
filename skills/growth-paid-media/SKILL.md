---
name: growth-paid-media
description: "Plan paid media across channels: the most you can pay for a customer or lead, which channels the budget can really support, how to split it, and how many ads you can test. For B2B and B2C, before money is spent. Use for a media plan, channel mix, budget split, target CPA or ROAS, break-even maths, whether to add Meta, LinkedIn, TikTok or Google, or what creative to test first."
---

# Growth Paid Media

Decide what a customer is worth, where the next dollar goes, and what target each channel gets. Two mistakes waste the most: a target copied from a benchmark, and a budget split so thin that nothing can be judged.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and do not work out statistics by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## Get the numbers

The most you can pay, once per channel, with that channel's own close rate and today's cost:

```
python3 SKILL/scripts/media.py limit --order 80 --margin 0.55 --orders 1.4 --current 31
python3 SKILL/scripts/media.py limit --monthly 400 --margin 0.8 --payback 12 --churn 0.03 --close-rate 0.1 --lead-cost 60 --current 180
```

`--lead-cost` is sales time per lead. If they gave you one, count it. Use the repeat orders that arrive within the time they can wait, not a lifetime figure.

What a raise must bring before it pays:

```
python3 SKILL/scripts/media.py step --spend 4000 --won 148 --to 5500 --max-cost 37.7
```

What the finished plan does to profit. Do this for every plan that moves money. `worth` is gross profit from one customer, `target` is the limit if they want to keep some of it:

```
python3 SKILL/scripts/media.py check plan.csv      # channel,spend,won,worth,plan,target
```

`media.py split` helps when there are many possible channels and too little money. `media.py creative` says how many ads a budget can tell apart. Run them only when that is the question.

## Turn it into a plan

- **One amount and one target per channel**, the same all quarter or with one step up. A target is the number to type into the platform.
- **Judge a raise on the extra customers, not the average.** An average of 27 can hide extra customers at 45.
- **Spending the whole budget is not the goal.** If the extra money could lower total profit, show it in money. Whoever set the budget needs that one line.
- **Between the target and break-even is its own case.** Such a channel makes some profit, less than they want. Say so, and hold or trim it.
- **Targets must agree with each other.** Cost per trial is cost per customer times the share of trials that pay. If a raise is judged on extra customers, do not also give an average target that would let a bad raise pass.
- **Hold money back with a rule** when the good channels are close to their ceiling. Say what releases it, and where it goes first.
- **A new channel gets a trial, not a share**: an amount, an end date, how many sales would pay it back, and how it is judged apart from the platform's own report. Say how much chance alone could move that result.
- **Move money from what cannot pay to what can.** If a channel is far over its limit, stop it. If the sample is too small to say, call it unproven, and work out how likely zero sales was even with a normal close rate.
- **Look at every source they list**, trade shows and referrals too. The best use of the money may not be an ad.
- **Count only new customers.** Brand search and retargeting mostly reach people who were coming anyway.
- **Small markets run out.** Compare last year's leads with the number of buyers that exist.
- The platform's number is not theirs. Tell them to compare the two for two weeks, then shift the platform target by the gap.
- With a long sales cycle, name the early sign they will judge by, such as qualified requests per month, and the date sales can be read.
- "Spend a share of revenue" is not a reason. Say what is.

## Write the answer

You already write good marketing advice. The script is here so the numbers under it are right. Use what it finds, and think past it.

- **Deliver the thing they asked for, finished enough to use today.** If they asked for budgets, give budgets. If they asked for emails, write the emails.
- **Lead with one plan.** The simplest change that fixes most of the problem beats a table of small ones. Give one number per setting. If an input is unclear, take the natural reading and say in one line what changes if it is wrong.
- Give every claim in their request a verdict, and say what a boss, agency or tool got wrong and why.
- Name what they did not ask about only if it changes the plan.
- Be honest about what the data cannot show, in one short list near the end.
- Leave out script names, checks that passed, who should approve what, and tests they did not ask for and cannot run.
- 400 to 700 words is usual, without counting copy you wrote for them.

Open with the limit and the plan in one sentence. Then one table: channel, amount, target, today's cost, why. Then what releases or stops money. Then what the plan rests on most.

## Log the decision

After they choose, offer in one line to log it. If they agree:

```
python3 SKILL/scripts/growth_log.py add --kind budget --area "..." --change "..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 3 --evidence 2
```

Every toolkit skill writes to the same `growth-log.csv`. The scales are in `references/evidence-and-risk.md`. You recommend. You never change a live account.

## B2B and B2C

- **B2B**: work back from a won deal through the close rate of leads from ads. Referral leads often close better, which flatters the limit.
- **B2C**: start from gross profit per order. Add repeat orders only from their own data.

## Limits

- This is planning. To build and run Google campaigns, use [google-ads-toolkit](https://github.com/mwinyitopping/google-ads-toolkit). Do not state platform rules or minimum budgets from memory. Look them up in the platform's own help, or say you did not check.
- Reported conversions overstate what ads cause. growth-measure sizes a holdout.
- The 30 conversions a month and the 15% trial share in `split` are house rules.
