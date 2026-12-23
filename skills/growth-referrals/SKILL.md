---
name: growth-referrals
description: "Design and judge referral programs: what to reward, the most you can afford per referral, and whether the program brings customers you would not have won anyway. Also flags self-referrals and other abuse. Use for refer a friend, customer referral or partner rewards, give and get offers, ambassador programs, referral ROI, or word of mouth for B2B or B2C."
---

# Growth Referrals

Referral reports flatter themselves. Friends of customers were often coming anyway, and now they come with a discount. So the number that matters is extra customers, and the number everyone reports is credited customers.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and do not work out statistics by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## Is it time?

Ask how many customers already recommend the product without a reward. If nobody does, a reward will not fix that. Work on the product first. Under about 100 active customers, skip the program and ask people in person.

## What can you afford?

```
python3 SKILL/scripts/referrals.py afford --value 150 --margin 0.6 --extra 0.5 --paid-cost 40 --reward 30
```

`--extra` is the share of referred customers you would not have won without the program. Nobody knows it before a test. Start at 0.5, call it an assumption, and show the answer for a lower value too. `--value` is revenue over a time the business can wait for, not lifetime dreams.

## Is it working?

Start with the total: new customers a month before and after launch. Everything else is detail. If the last month is not over, leave it out.

```
python3 SKILL/scripts/referrals.py read months.csv --launch 2026-07-01
python3 SKILL/scripts/referrals.py abuse orders.csv
```

`read` compares the rise in **all** new customers with the number credited. If credited is 55 and the total rose by 7, the program mostly relabeled people. Before and after is weak evidence. The real test: offer the program to a random half of customers, and compare new customers per person offered. Read it with `holdout` in growth-measure.

## Design

For a new program, or when asked to redesign one. If the question is "should we raise it?", answer that, test the current offer, and stop there.

| Choice | Default, and when to change it |
|-|-|
| Who gets rewarded | Both sides. The friend needs a reason to act, and the customer should not feel paid to sell |
| What | Store credit or more of the product. Cash if they buy rarely |
| When it is earned | After the first payment and the refund window, never at signup |
| When to ask | Right after a good moment: a result, a reorder, a high rating. Not in the first email |
| Cap | A yearly limit per person. It ends most abuse |
| New means | Never bought, checked by account, payment method and address |

These defaults are house opinions, evidence 1. The user's own test beats them.

## Rules to keep

People who get a reward must say so when they recommend you, and you cannot tie the reward to a positive review. If you pay people to send your emails on, you may be responsible for those emails. Pointers are in `references/facts.md`. Never upload the user's customers' contacts or invite friends who did not agree.

## Answer with

1. Should they run one now: yes, not yet, or change it.
2. The reward: amount, both sides, what it costs per extra customer at two values of `--extra`.
3. The rules in five lines a customer can understand.
4. How they will know if it adds customers, with a date.

## B2B and B2C

- **B2B**: many employees may not accept personal rewards. Offer credit to the company, a donation, or access. A personal introduction beats a link. Pay on a closed deal or a held meeting with a fitting company.
- **B2C**: the link must work in a private message. Keep codes off coupon sites, and look at any one person with a large share.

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
python3 SKILL/scripts/growth_log.py check "double sided referral credit"
python3 SKILL/scripts/growth_log.py add --kind test --area "referrals" --change "..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 3 --evidence 2
```

`check` first, because the idea may have been tried already. Every toolkit skill writes to the same `growth-log.csv`. The evidence and risk scales are in `references/evidence-and-risk.md`. At risk 3 or 4, nothing goes live until a named person approves it. Your recommendation is not an approval.

## Limits

- `abuse` gives reasons to look, not proof. Families share addresses.
- Keep names, addresses and card details out of the files. A yes or no in `match` is enough.
