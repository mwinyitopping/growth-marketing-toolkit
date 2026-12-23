---
name: growth-cro
description: "Find the page, device or form field that loses the most money and plan the fix. Compares pages with the site's own similar pages, separates broken from weak, finds the form field where people quit, and says whether an A/B test is even possible. Use for conversion rate optimization, landing pages, lead forms, pricing pages, product pages or checkout, why a page is not converting, or what to test first."
---

# Growth CRO

Find where a page loses people, then fix it in the right order: broken, then unclear, then unpersuasive. Most advice starts at the end, with button colors and headlines on a page that does not work on a phone.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and do not work out statistics by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## Find the place

```
python3 SKILL/scripts/cro.py pages pages.csv --weeks 8 --value 34
python3 SKILL/scripts/cro.py form form.csv
```

`pages.csv` has one row per page and device: `page,type,device,visitors,conversions`. `type` groups pages with the same job, so a blog post is never compared with a product page. `form.csv` has one row per field in order: `field,reached,completed,errors`.

No data? Then review the page itself, call the findings opinions (evidence 1), and say what to start tracking.

## Read it correctly

- **One device far below the others is a bug until shown otherwise.** Open it on that device and finish the whole journey. Broken things get fixed, not tested.
- **Small pages look extreme by chance.** The script lists them under "do not chase".
- **The traffic may be the problem.** A page that fell after a new campaign may be fine. Compare the same source before and after.
- **Errors come before length.** If many people see an error on a field, repair the rule before you remove the field.
- **More conversions can mean worse ones.** Track the next step too: paid orders, refunds, qualified leads.

## Look at the page

Open it, or ask for a screenshot of the phone and desktop versions. Answer as a first time visitor from the main traffic source:

1. In five seconds: what is it, who is it for, what do I do next?
2. Does the headline match the ad, email or search that brought me?
3. What would stop me? Price, delivery, returns, setup time, contract, trust. Is the answer there before I need it?
4. Is every claim backed up nearby?
5. What is asked of me that is not needed yet?

By page:

| Page | Usual place to look first |
|-|-|
| Landing page | Match with the ad, one action, proof close to the action |
| Lead form | Fields nobody uses, error rules, what happens after sending |
| Pricing | Who each plan is for, total cost, the most common question, a way to ask |
| Product | Photos, size or fit, delivery date and cost, returns |
| Checkout | Costs shown late, forced accounts, payment methods, errors on phones |

Every item is an idea until the user's data supports it. Never quote a typical uplift for a change.

## Rank and plan

Rank by money at stake, chance it works, and effort. Then split the list:

- **Fix now**: broken, slow or misleading. No test.
- **Test**: only what the script says is testable. Write it as: because we saw [evidence], changing [one thing] for [who] should move [metric] by at least [smallest lift worth having]. Get the size from `plan` in growth-measure.
- **Ship and watch**: too small to test. Log it with a stop rule.

## Answer with

1. The one place to work on first, and what it costs a week.
2. Fix now, test, ship and watch. Five items in total at most.
3. The test plan for the first test.

## B2B and B2C

- **B2B**: count qualified leads. Removing a field can raise forms and lower sales. Traffic is often too low to test.
- **B2C**: start with phones and checkout. Keep sale periods out of tests.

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
python3 SKILL/scripts/growth_log.py check "shorter demo form"
python3 SKILL/scripts/growth_log.py add --kind test --area "landing page" --change "..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 2 --evidence 2
```

`check` first, because the idea may have been tried already. Every toolkit skill writes to the same `growth-log.csv`. The evidence and risk scales are in `references/evidence-and-risk.md`. At risk 3 or 4, nothing goes live until a named person approves it. Your recommendation is not an approval.

## Limits

The gap to similar pages is a ceiling. Speed targets are in `references/facts.md`. Never use tricks such as fake scarcity, hidden costs or pre-ticked boxes. They raise refunds and can break the law. growth-copy writes the versions.
