# Guide

## Start here

You need one question and one file. Ten minutes is enough.

1. **Install** the toolkit ([how](../README.md#how-to-use-this)).
2. **Try it on the sample data.** Download [the files](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/sample-data.zip), unzip them, attach `b2b/funnel.csv` to a chat and ask: *"Gross margin is 70%. The period ended 30 November and today is 8 December. Why is gross profit down, and what should we fix?"* Compare the answer with the [answer key](../examples/README.md).
3. **Then use your own export.** Pick your question below, give Claude the file, and ask in plain words. You do not need to name the skill.

| What is on your mind | Skill | What to bring |
|-|-|-|
| Numbers are down and I don't know why | [Decide](../skills/growth-decide/SKILL.md) | Funnel counts for two periods, by channel or device |
| Did this test win? | [Measure](../skills/growth-measure/SKILL.md) | People and conversions per version, the planned size, the days it ran |
| The ad platforms and our own numbers disagree | [Measure](../skills/growth-measure/SKILL.md) | A platform export and real orders by day |
| Will we land on budget? | [Pace](../skills/growth-pace/SKILL.md) | Daily spend, and the budget per channel |
| Where should the ad money go? | [Paid media](../skills/growth-paid-media/SKILL.md) | Price, margin, close rate, and today's cost per channel |
| Which pages should we work on for Google? | [SEO](../skills/growth-seo/SKILL.md) | Search Console queries with their pages |
| ChatGPT never mentions us | [GEO](../skills/growth-geo/SKILL.md) | Your robots.txt, and 10 to 20 questions buyers ask |
| This page does not convert | [CRO](../skills/growth-cro/SKILL.md) | Visitors and conversions by page and device, or a screenshot |
| What should we email, and to whom? | [Email](../skills/growth-email/SKILL.md) | Results per email and audience |
| What should our campaigns say? | [Research](../skills/growth-research/SKILL.md) | Call notes, reviews or tickets as text, without names |
| Which campaign idea brings customers? | [Measure](../skills/growth-measure/SKILL.md) | Spend by ad, and leads or orders, both with a [campaign ID](formats.md#4-campaign-ids) |
| I need copy we can stand behind | [Copywriting](../skills/growth-copy/SKILL.md) | Facts with their sources |
| Is social worth our time? | [Social](../skills/growth-social/SKILL.md) | One row per post, with orders or signups if you have them |
| Should we pay for referrals? | [Referrals](../skills/growth-referrals/SKILL.md) | New customers per month, and how many were referred |
| New signups never get going | [Onboarding](../skills/growth-onboarding/SKILL.md) | One row per signup, with the date of each setup step |
| Customers leave, or do not buy again | [Retention](../skills/growth-retention/SKILL.md) | Start and end dates per customer, or an order export |
| Should we contact companies that do not know us? | [Outbound](../skills/growth-outbound/SKILL.md) | How many companies fit, what a customer is worth, and past results if you have them |

No export yet? Ask anyway. The skill says what it can judge without data, and what to start tracking.

## Your first month

Do not start with all fifteen. This order works because each step makes the next one safer.

| Week | Do | Why now |
|-|-|-|
| 1 | Check your numbers with Measure (`trust`) | Moving budget on wrong numbers makes things worse |
| 1 | Run Decide on the last two periods | Finds the one thing that moved your result |
| 2 | Use the skill that owns that problem: CRO, SEO, Email, Onboarding, Retention or Paid media | One fix, done well |
| 2 | Log it with a number and a date | Otherwise nobody checks |
| 3 | Run Pace | Mid month is when you can still steer |
| 4 | Read what is due in the log | Keep, stop, or run longer |

After that: Pace every week, Decide once a month, and the log at the start of both.

## B2B or B2C

The skills ask, or work it out from your data. What changes:

| | B2B | B2C |
|-|-|-|
| Count | Companies | People |
| Judge campaigns on | Qualified leads, then deals | Orders and profit per order |
| Wait for | The sales cycle. Recent leads are not finished | Whole weeks. Keep sales and holidays apart |
| Tests | Often too little traffic. The skill says so, and offers something else | Usually possible |
| Watch out for | One large deal changing everything | Discounts that teach people to wait |

## Make Claude better with context

Ask Claude: "Set up my business file." It asks a few questions and writes `about-business.md`, one page that every skill reads:

- What you sell, to whom, and the price
- Gross margin, and what a customer is worth in the first year
- How many leads become customers, and how long a sale takes
- Your main goal, your ad budget, and what counts as a result
- Brand names, with common misspellings
- Who approves budgets, prices and public claims
- A few pieces you liked and rejected, with the reason

Each figure carries the date it was checked. Claude points out figures over 90 days old, and what you say in the chat always wins. "Our margin is now 62%, update the business file" changes that one line.

In the Claude app you have to bring the file to each new chat, or keep it in a project. [How to do both](../README.md#describe-your-business-once-optional).

## The decision log

Every skill can write to one file, `growth-log.csv`, in your folder. In the Claude app, download it at the end of a chat and attach it to the next one. It holds what you changed, the number that decides it, when you will look, and what happened. Claude asks before it adds anything. In a clone of this repository you can also run it yourself:

```
python3 skills/growth-decide/scripts/growth_log.py due
python3 skills/growth-decide/scripts/growth_log.py check "shorter checkout form"
python3 skills/growth-decide/scripts/growth_log.py close G-001 --outcome lost --result "2.9% against 3.0%" --learning "Length was not the problem"
```

After a few months it is worth more than any single answer: it stops you from testing the same idea twice. See [the format](formats.md#3-the-decision-log).

## Several ad platforms

Attach all the exports and say so: "Combine these and tell me if we are on budget." Claude turns each one into the same spend file, and Pace reads them together. To do it by hand:

```
python3 skills/growth-pace/scripts/convert.py google.csv --columns
python3 skills/growth-pace/scripts/convert.py google.csv --date Day --spend Cost --conversions Conversions --campaign Campaign --channel "Google Ads" --out spend.csv
python3 skills/growth-pace/scripts/convert.py meta.csv --date Day --spend "Amount spent (USD)" --conversions Results --campaign "Campaign name" --channel "Meta Ads" --out spend.csv --append
```

Column names differ by account and language, which is why the first command lists yours. To compare one segment across platforms, use the [shared campaign names](formats.md#1-campaign-names).

Tired of exporting? Meta and Google have [official connectors](connectors.md). They are optional.

## Change the rules

Some numbers in here are opinions, such as "judge a test after two weeks at least". To change one, put a `growth-settings.json` in your folder, or attach it to the chat:

```
{"min_weeks": 3, "pace_act": 0.15}
```

The full list with an explanation of each is at the top of [`growth_common.py`](../shared/growth_common.py). The skill prints which of your settings it used.

## When not to use this

- **The decision is cheap and easy to undo.** Just do it.
- **You have a handful of conversions.** The skills will tell you the data cannot answer it. Talk to customers.
- **You need a legal answer.** The pointers on advertising, email and referral rules are only a first check.
- **You want changes made in a live account.** Nothing here does that, and a budget should never change without a person approving it. For building and running Google campaigns, use [google-ads-toolkit](https://github.com/mwinyitopping/google-ads-toolkit).

## If something goes wrong

| You see | Do |
|-|-|
| `missing columns` or `is not a number` | The message names the file and line. Rename the column, or let Claude do it |
| Claude answers without the skill | Name it: "Use growth-pace" |
| Claude says it cannot run code (app) | Turn on code execution in Settings, then Capabilities |
| Python is missing (Claude Code) | Install Python 3.9 or newer. Nothing else is needed |
| An answer looks wrong | Ask for the inputs it used. Then open an issue with a made-up example |

**Keep private data out.** Claude reads what you give it. Remove names, emails and card details first. No skill needs them.
