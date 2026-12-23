---
name: growth-email
description: "Decide what email to send, to whom and when, judged by money and list health instead of open rates. Finds emails that lose money, segments that damage delivery, and tests that can really be read. Use for email marketing, newsletters, welcome, cart, nurture or win-back flows, spam complaints, unsubscribes, falling open rates, send frequency, or subject line tests."
---

# Growth Email

Email looks free, so people send too much. The cost comes later, as people who leave and mail that lands in spam. Judge each email on what it earns after that, then put the work where the money is.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and do not work out statistics by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## Get the numbers

If they have results, build one row per email, or better per email and audience: `name,kind,audience,delivered,opens,clicks,conversions,unsubscribes,complaints,bounces,revenue`. `kind` is `flow` for automated and `campaign` for the rest.

```
python3 SKILL/scripts/email_check.py sends.csv --margin 0.6 --subscriber-value 8
```

`--subscriber-value` is future gross profit from one person who stays. For people who have gone quiet it is lower, so quote the break-even value the script prints.

If they want a new flow, there is nothing to run. Work out three things from their facts: how many people can get it, how many of those would have bought anyway, and the profit per order. Only the extra orders count.

## Turn it into a plan

- **Put the time where the value per email is highest.** The best emails deserve work too, not only the broken ones. If they gave you hours or days, share those out, most to the emails that earn most.
- **Stop or narrow what does harm.** Complaints from one tired segment put delivery of the good emails at risk. Give the rate per email next to Google's 0.1% and 0.3%. Narrow by clicks, orders or use of the product. Never by opens, because Apple Mail loads images whether or not a person reads.
- **If the plan has a new or changed email, write it**: subject, body, button. Real words, with [brackets] where only they know the fact. Do not invent stock, deadlines or reviews.
- Say who gets each email, what starts it, what stops it, and who must not get it.
- **A discount goes to people who would have paid full price.** Show profit per order with and without it, and how much more it has to sell to break even. If it is worth trying, put it last and test it.
- **Earnings as a range**: cautious, expected, strong. Say the uplift is your assumption, unless it comes from their data.
- **Email tools claim sales that were coming anyway.** For a new flow, hold out a random 20%. It reads sooner than 10%. Check the size with growth-measure if you have it.
- For how often to send: split people at random, include a small group that gets no offers, and compare total profit per person.
- Subject line and send time tests are too small to matter on most lists.
- The list rules: SPF, DKIM, DMARC, one-click unsubscribe. They are in `references/facts.md`. Mention them once if the volume calls for it.

## Write the answer

You already write good marketing advice. The script is here so the numbers under it are right. Use what it finds, and think past it.

- **Deliver the thing they asked for, finished enough to use today.** If they asked for budgets, give budgets. If they asked for emails, write the emails.
- **Lead with one plan.** The simplest change that fixes most of the problem beats a table of small ones. Give one number per setting. If an input is unclear, take the natural reading and say in one line what changes if it is wrong.
- Give every claim in their request a verdict, and say what a boss, agency or tool got wrong and why.
- Name what they did not ask about only if it changes the plan.
- Be honest about what the data cannot show, in one short list near the end.
- Leave out script names, checks that passed, who should approve what, and tests they did not ask for and cannot run.
- 400 to 700 words is usual, without counting copy you wrote for them.

Open with the plan and what it should earn, or with what to stop today if something is doing harm.

## Log the decision

After they choose, offer in one line to log it. If they agree:

```
python3 SKILL/scripts/growth_log.py add --kind move --area "..." --change "..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 3 --evidence 2
```

Every toolkit skill writes to the same `growth-log.csv`. The scales are in `references/evidence-and-risk.md`. You recommend. You never change a live account.

## B2B and B2C

- **B2B**: replies, meetings and upgrades are the metric. Stop automated mail when sales is talking to them. US law has no B2B exception for commercial email.
- **B2C**: plan around the usual time between orders. Discounts teach people to wait.

## Limits

Consent rules differ by country. `references/facts.md` points to the US and Canadian ones. This is not legal advice. growth-copy checks claims.
