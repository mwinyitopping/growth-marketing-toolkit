---
name: growth-onboarding
description: "Get more new customers to their first real result in the first days and weeks. Finds the step where new signups stop, when it got worse, and which early step goes with staying, then plans the fix. Use for customer onboarding, activation, trial to paid, setup steps nobody finishes, first purchase follow-up, time to value, or an onboarding checklist. Not for a single email (growth-email) or for customers who leave later (growth-retention)."
---

# Growth Onboarding

Onboarding has one job: get a new customer to the result they came for, before they lose interest. More tips and tours rarely do that. Removing the step where they stop does.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and do not work out statistics by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## Name the first result

Ask: "What has happened when a new customer would be annoyed to lose you?" It is something they got, not something they clicked. "Found the first wrong invoice" is a result. "Completed the profile" is not. Then list the two to five steps that lead there.

If they cannot name it, propose one from what they sell, mark it as a guess, and give five questions for five customers who stayed.

## Find the step

Build one row per new customer: `id,signed_up,` then one column per step with the date it was first done, and `left` with the date they stopped, if known. Labels only, no names or emails.

```
python3 SKILL/scripts/onboarding.py signups.csv --steps connected,first_audit,invited --as-of 2026-12-08 --days 14 --by plan
```

`--days` is how long a keen customer needs. `--stay-days` is when you call it staying: past the first renewal, or past the usual time to a second order.

Read it like this:

- **The biggest loss is where to work**, not the step the team likes to talk about.
- **A change in one month has a cause.** Find what shipped, or which campaign started, before you redesign anything.
- **A step that goes with staying is a clue.** Keen customers do more of everything. Never write "customers who do X are 3 times more likely to stay, so push X" without saying that a test has to show it.
- Signups that are too recent are left out. Do not read them as failures.

No data? Sign up yourself, or walk through screenshots. Write down each thing the customer must know, find, ask someone for, or wait for.

## Fix it, in this order

1. **Remove the step**, or move it after the first result. Ask only for what the first result needs.
2. **Do it for them**: import, defaults, sample data, a setup call.
3. **Make the wait useful.** If a colleague or IT has to act, write the message the customer can forward.
4. **Remind them**, only if they stopped, about the one next step. Anyone who has done it gets nothing.
5. Tours, videos and checklists come last.

Give a person's time to the customers worth it. Work out how many a week that is, and what a customer who stays earns, before you promise calls.

If the fix needs words, write them: the screen, the forwardable message, the reminder. Real words, with [brackets] where only they know the fact.

## Write the answer

You already write good marketing advice. The script is here so the numbers under it are right. Use what it finds, and think past it.

- **Deliver the thing they asked for, finished enough to use today.** If they asked for budgets, give budgets. If they asked for emails, write the emails.
- **Lead with one plan.** The simplest change that fixes most of the problem beats a table of small ones. Give one number per setting. If an input is unclear, take the natural reading and say in one line what changes if it is wrong.
- Give every claim in their request a verdict, and say what a boss, agency or tool got wrong and why.
- Name what they did not ask about only if it changes the plan.
- Be honest about what the data cannot show, in one short list near the end.
- Leave out script names, checks that passed, who should approve what, and tests they did not ask for and cannot run.
- 400 to 700 words is usual, without counting copy you wrote for them.

Open with the step to fix and what you would do to it.

## Know if it worked

Give the change to a random half of new signups and compare how many reach the first result, then how many stay. Check that there are enough signups first, with growth-measure if you have it. If there are too few, compare whole months and say it is weaker evidence.

## Log the decision

After they choose, offer in one line to log it. If they agree:

```
python3 SKILL/scripts/growth_log.py check "connect the carrier for them"
python3 SKILL/scripts/growth_log.py add --kind test --area "onboarding" --change "..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 2 --evidence 2
```

Every toolkit skill writes to the same `growth-log.csv`. The scales are in `references/evidence-and-risk.md`. You recommend. You never change a live system.

## B2B and B2C

- **B2B**: one row per company. The person who bought is often not the one who sets it up, so say who does each step. Sales should hand over what the customer said they want.
- **B2C**: the first result is often the product working at home. Tell people how to use it before it arrives. The second order is the test.

## Limits

- The dates show what people did, not why. Ask three who stopped.
- 14 days, 60 days and 30 people as the least for a group are house rules.
- If a trial turns into a paid plan by itself, the price, the date and the way out must be clear before they sign up. `references/facts.md` has the rules we checked. This is not legal advice.
