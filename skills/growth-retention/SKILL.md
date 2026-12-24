---
name: growth-retention
description: "Find out who leaves, when, why and what it costs, then decide what to do about it. Reads subscription churn with honest ranges, splits failed payments from real cancellations, reads repeat orders, and works out whether a save offer pays. Use for churn, renewals, cancellations, cancel flows, failed payments, dunning, repeat purchase rate, loyalty, or lifetime value. Not for the first weeks (growth-onboarding)."
---

# Growth Retention

"Our churn is 4%" hides three different problems: people who never got started, cards that failed, and customers who got less than they paid for. Split them before you suggest anything, because each has its own fix.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and do not work out statistics by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## Get the numbers

| They have | Run |
|-|-|
| Subscriptions: `id,started,ended,monthly,reason` | `retention.py subs customers.csv --as-of 2026-12-08 --margin 0.7 --by plan` |
| Orders: `customer,date,amount` | `retention.py orders orders.csv --as-of 2026-12-08 --days 90 --by product` |
| An idea for a discount to people who cancel | `retention.py offer --monthly 120 --margin 0.7 --discount 0.5 --months 3 --stay 6 --extra 0.4` |

Every command is `python3 SKILL/scripts/retention.py ...`. `reason` is `payment` or `cancel`. For a yearly plan, put a twelfth of the price in `monthly`. Labels only, no names or emails.

## Read it

- **When they leave tells you what to fix.** Month one: onboarding. Failed charges: billing. Steady loss later: the product, the price, or the wrong customers. A jump at renewal: nobody showed them the value in time.
- **Count and money are two answers.** One large account can move the money without a trend. Give both.
- **The monthly rate misses people who join and leave inside one month.** Say how many.
- **A plan or channel with better numbers may just attract better customers.** Moving people there is a test, not a fix.
- **Lifetime value from "1 divided by churn" is too high or too low whenever the rate changes with age.** Use what customers pay in the first 12 months, and say so.
- Do not promise a benchmark. Their own last six months is the comparison.

## Choose the work

1. **Failed payments first**, if they are a real share. These people did not choose to go. Turn on retries and card updates in the billing tool, say what happened in plain words, link straight to the payment page, and keep the account open for a few days.
2. **Then the reason most people give, in their own words.** Read 20 cancellation notes, or ask five people who left what they use now. growth-research checks the quotes.
3. **Then act before the decision**: reach accounts whose use fell, or whose main contact left, weeks before renewal. Say who does it and how many a week they can manage.
4. **A pause or a smaller plan before a discount.** Both answer a real reason to leave.
5. **A discount last**, and only after `offer`. It also goes to people who would have stayed. Test it on a random half.
6. **Points and loyalty schemes** reward people who were coming anyway. Judge them on extra orders against a group without them.

For repeat orders, time the reminder a little before the usual gap, not on day 30 because everybody does.

## Leaving must be easy

Never suggest hiding the cancel button, making people call, or putting offer after offer in the way. One question and one offer, both easy to skip. It is wrong, people remember it, and in several places it is against the law. `references/facts.md` has the US, EU and UK rules we checked, including the UK rules for contracts made from 1 January 2027.

## Write the answer

You already write good marketing advice. The script is here so the numbers under it are right. Use what it finds, and think past it.

- **Deliver the thing they asked for, finished enough to use today.** If they asked for budgets, give budgets. If they asked for emails, write the emails.
- **Lead with one plan.** The simplest change that fixes most of the problem beats a table of small ones. Give one number per setting. If an input is unclear, take the natural reading and say in one line what changes if it is wrong.
- Give every claim in their request a verdict, and say what a boss, agency or tool got wrong and why.
- Name what they did not ask about only if it changes the plan.
- Be honest about what the data cannot show, in one short list near the end.
- Leave out script names, checks that passed, who should approve what, and tests they did not ask for and cannot run.
- 400 to 700 words is usual, without counting copy you wrote for them.

Open with where the loss is and the first thing to do about it.

## Log the decision

After they choose, offer in one line to log it. If they agree:

```
python3 SKILL/scripts/growth_log.py check "retry failed cards"
python3 SKILL/scripts/growth_log.py add --kind move --area "retention" --change "..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 3 --evidence 2
```

Every toolkit skill writes to the same `growth-log.csv`. The scales are in `references/evidence-and-risk.md`. You recommend. You never change a live system.

## B2B and B2C

- **B2B**: count companies. Small numbers make rates jump, so name the accounts at risk instead of quoting a decimal. Price rises and contract terms are risk 4.
- **B2C**: the gap between orders depends on the product. A refill has one, a gift may not. Do not chase people who bought a gift.

## Limits

- `monthly` is one price per customer, so upgrades and downgrades are not in it.
- The reason in the billing tool is what someone clicked. Treat it as a hint.
- A holdout shows whether a win-back or a loyalty scheme adds anything. The before and after picture does not.
- growth-email plans the emails. Rules on consent are in `references/facts.md`. This is not legal advice.
