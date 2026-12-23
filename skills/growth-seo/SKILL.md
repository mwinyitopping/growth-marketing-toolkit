---
name: growth-seo
description: "Find which search queries and pages are worth the effort, from a Google Search Console export. Ranks opportunities by value with the site's own click rates, separates brand from non-brand, spots pages competing with each other, and explains a drop in clicks as demand, ranking or click rate. Use for SEO priorities, keyword opportunities, quick wins, why organic traffic fell, or which page to improve first."
---

# Growth SEO

Pick the few pages worth work. Most SEO lists are sorted by search volume, which sends people to pages that bring readers and no customers.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and do not work out statistics by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## Data

From Search Console, Performance, Search results: queries **with their pages**, clicks, impressions and position. The normal export gives queries and pages in separate tables, which cannot be joined afterwards. Use the API, the Looker Studio connector, or filter one page at a time for the pages that matter.

Columns: `query,page,clicks,impressions,position`, plus `period` for a comparison.

Ask for two more things: brand names with misspellings, and what a visit to each main page is worth. A rough value by page type beats none: conversions times gross profit, divided by clicks.

## Run

```
python3 SKILL/scripts/seo.py read search.csv --brand "acme,acme co" --values page-values.csv
python3 SKILL/scripts/seo.py compare search.csv --brand "acme,acme co"
```

`read` compares every result with the click rate this site gets at that position, not with a published curve. `compare` splits a change in clicks into demand, ranking and click rate.

## Read it correctly

- **Test the story someone told them.** A site wide update moves many pages at once. If most ranks held and one page fell, say that it does not fit.
- **Ask first whether anything is wrong.** If clicks fell because fewer people searched and rank held, do not rewrite pages. Check season and market.
- **Brand clicks are not SEO results.** They follow ads, press and word of mouth. Report them apart.
- **A low click rate has several causes**: a weak title, the wrong intent, or an AI answer, map or product row above you. Search for the query yourself, or ask the user to, before rewriting a title. If the results page answers the question already, no title helps.
- **Two pages on one query** is a problem only if they serve the same need. Say which should win.
- **Value is a ceiling.** Never promise a rank or a date.

## Before you recommend work on a page

Look at the page and at what ranks above it. Say what the searcher wants, what this page lacks, and what you have that nobody else can publish: your data, prices, photos, tests, or expert opinion. If the honest answer is "nothing", recommend a different query.

Pick one: improve the page, link to it from related pages, merge two pages, make a new page, or leave it. "Leave it" is an answer.

## Answer with

1. Up to five targets in order: query, page, the action, the value ceiling, the effort, the check date.
2. The most tempting thing **not** to do, usually the query with the most impressions.
3. What the data cannot show.

Rankings move slowly. Set the check date 6 to 12 weeks out, and compare with similar pages you did not touch. A before and after with no comparison is weak evidence.

## B2B and B2C

- **B2B**: low volume is normal. Queries with 50 searches a month and a buying intent (`vs`, `pricing`, `software for`, `integration`) can beat one with 40,000. Judge on leads.
- **B2C**: category and product pages usually carry the money. Watch season, stock, and product rows that take the clicks.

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
python3 SKILL/scripts/growth_log.py check "freight audit page"
python3 SKILL/scripts/growth_log.py add --kind move --area "SEO" --change "..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 2 --evidence 2
```

`check` first, because the idea may have been tried already. Every toolkit skill writes to the same `growth-log.csv`. The evidence and risk scales are in `references/evidence-and-risk.md`. At risk 3 or 4, nothing goes live until a named person approves it. Your recommendation is not an approval.

## Limits

- Search Console leaves out rare queries and shows at most 1,000 rows in the table. Totals from this file are lower than reality. See `references/facts.md`.
- This does not crawl the site or read backlinks. If pages are not indexed at all, fix that first with URL Inspection.
- To be named in AI answers, use growth-geo.
