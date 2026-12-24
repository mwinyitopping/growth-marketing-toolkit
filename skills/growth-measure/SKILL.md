---
name: growth-measure
description: "Work out whether a marketing result is real and whether tracked numbers can be trusted. Sizes A/B tests, reads finished ones, reads holdout and market (geo) tests with honest ranges, and compares ad platform claims with real orders. Use when someone asks if a test won, how long to run it, whether they have enough traffic, whether ads really cause sales, or why platform numbers and the CRM disagree."
---

# Growth Measure

Answer one question: can we act on this number? The common failures are calling a test early, trusting a broken split, and moving budget on numbers the ad platform made up twice. Check for those before you discuss who won.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and do not work out statistics by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## Pick the job

| The user has | Run |
|-|-|
| An idea to test | `measure.py plan --rate 0.03 --weekly 4000 --lift 0.10` |
| Results from an A/B test | `measure.py read test.csv --planned 7000 --days 21` |
| A group that was held out of ads or email | `measure.py holdout --reached 90000 --reached-conversions 1900 --held 10000 --held-conversions 180 --split 90/10` |
| Regions with and without ads | `measure.py market-plan history.csv`, then `measure.py market-read results.csv` |
| Platform reports and a CRM or store export | `measure.py trust claimed.csv actual.csv` |
| Spend and customers with a campaign ID such as `idea014` | `ideas.py spend.csv customers.csv --margin 0.7` |

Every command is `python3 SKILL/scripts/measure.py ...`, or `python3 SKILL/scripts/ideas.py ...` for the last row. `references/campaign-id.md` explains how to set the IDs up. Add `-h` to see the columns and options. Ask only for what a command needs. For a test, always ask how large it was planned to be and how many days it ran. If there was no plan, say so in the answer, because an unplanned stopping point makes any win weaker.

## Judge it in this order

1. **Is the data sound?** A failed split check ends the discussion. Do not report a winner, not even "directionally". Show how the missing people alone could create or erase the win. The script works it out. Then find the cause: a redirect that loses people, bot traffic, one version loading slower, or a filter applied after the split.
2. **Did it run as planned?** Checking daily and stopping on a good day creates false wins. Before the planned size, the answer is "too early", whatever the p-value.
3. **What is the range?** Lead with the range of the lift, not the single number. "Between 1% and 12%" and "between 6% and 7%" are different decisions.
4. **Is the low end still worth having?** A real lift can be too small to pay for.
5. **Is it the metric that matters?** More form fills can mean worse leads. In B2B, check qualified leads or meetings before calling a win.

"Not clear" does not mean "no effect". Say what size of effect the test could have caught.

## Do not say

- That a test is "95% likely to be right". A p-value does not mean that.
- That a platform's conversions were caused by its ads. Only a holdout or a market test shows cause.
- Which of several metrics won, if nobody chose the metric before the test. Treat it as a new idea to test.

## B2B and B2C

- **B2B** often has too few conversions for an A/B test. `plan` will say so. Offer its alternatives honestly: test an earlier step that leads to sales, test a bigger change, or ship it as a logged judgment call. People from one company see each other's screens, so split and count by company.
- **B2C** usually has the traffic. Watch for sales, holidays and paydays inside the test window, and run whole weeks.

## Answer with

1. The verdict in one sentence: ship, keep the current version, keep running, fix the data, or not worth testing.
2. The numbers behind it: people, conversions, lift with its range.
3. What would change your mind, and the next step with a date.

## Write the answer

The reader is a busy marketer. Answer their question in the first sentence, with the number that decides it.

Before you write, list every claim and every plan in their request, including what a boss, an agency or a tool told them. Give each one a plain verdict with the number behind it: right, wrong, or not shown by this data. Also give:

- **the problem they did not ask about**, if the files show one. They cannot ask about what they have not seen. Check the files for missing days, repeated rows, periods of different length, parts that do not add up, and claims that do not match the data
- **the second biggest finding**, in a line
- **what to do instead**, when you say no

Keep sentences short, but do not drop a verdict or a finding to save words. 400 to 650 words is usual.

- Leave out how you worked, script names, files you made and checks that passed.
- If you see a bigger redesign, offer it in one line.
- Mark every number that is your assumption.
- Before you give a date or a test length, check it against the traffic, volume or budget they gave you.
- Say only what the data supports. End with the next step, who does it, and when.

## Log the decision

When the user picks something, offer to log it, and run it once they agree:

```
python3 SKILL/scripts/growth_log.py check "shorter checkout form"
python3 SKILL/scripts/growth_log.py add --kind test --area "checkout" --change "..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 2 --evidence 2
```

`check` first, because the idea may have been tried already. Every toolkit skill writes to the same `growth-log.csv`. The evidence and risk scales are in `references/evidence-and-risk.md`. At risk 3 or 4, nothing goes live until a named person approves it. Your recommendation is not an approval.

## Limits

- The numeric rules (2 week minimum, 8 week maximum, p below 0.001 for a broken split) are house rules. Change them in `growth-settings.json`.
- Market tests need groups picked at random. Hand-picked markets give a hint at best.
- `trust` finds disagreement between two files. It does not say which ad earned a sale.
- `ideas.py` adds up what each idea cost and who came through it. It does not show that the idea caused the sale.
- Sources with dates are in `references/facts.md`.
