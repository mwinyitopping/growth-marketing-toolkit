---
name: growth-geo
description: "Check whether AI assistants such as ChatGPT, Perplexity, Gemini and Google AI Overviews mention and cite a business, and what to change. Reads robots.txt for AI crawlers, measures mention and citation rates with honest ranges, and finds questions where competitors are named and you are not. Use for GEO, AEO, AI visibility, AI search, LLM citations, or whether llms.txt is worth it."
---

# Growth GEO

GEO here means generative engine optimization: being named and cited in AI answers. It has nothing to do with location. Most reports in this field are noise, because AI answers change every time you ask. Measure properly or do not measure.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and do not work out statistics by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## Steps

1. **Can they read you?** Get the site's `robots.txt` (fetch it or ask), save it, and run:

```
python3 SKILL/scripts/ai_visibility.py robots robots.txt --path / --path /pricing
```

Blocking a search crawler removes you from that product's answers. Blocking a training crawler does not. Many sites block both by accident. This is the fastest fix there is.

2. **Choose questions.** 20 at the very least, as buyers ask them before they know the brand: "best X for Y", "how do I fix Z", "A or B". Take wording from sales calls, support and search queries. Keep questions with the brand name apart. They always score well and prove nothing.

3. **Collect answers.** Ask each question in each product, in a fresh chat with no memory, at least 3 times. Log each answer: `period,engine,question,kind,mentioned,cited,competitors`. You cannot do this from memory. If you have no access to the products, give the user the question list and an empty file with the header. Never invent answers.

4. **Read it:** `python3 SKILL/scripts/ai_visibility.py read answers.csv`. Use `plan --rate 0.2 --points 0.1` to see how many answers it takes to notice a change.

## Read it correctly

- One ask per question proves nothing. The same question gets different answers minutes apart, so explain that, and that a change of one or two mentions out of ten is noise.
- Report ranges. "23%, between 13% and 33%" is the finding. A move of 4 points in a small sample is nothing.
- Mentioned and cited are different. A mention can come from what the model learned. A citation comes from a page it opened.
- Being named is not a sale. Compare with branded searches, "how did you hear about us", and the reports from Google and Bing in `references/facts.md`.

## What to change, in order

1. Unblock the crawlers. Check the firewall too.
2. For questions where a competitor is named and you never are, open the pages the answer cites. Being added to those reviews, lists and directories is often faster than ranking your own page.
3. Publish what others cannot: your own data, prices, test results, clear comparisons with limits stated. State the answer early and in plain words, with the key content in the page itself and not in an image.
4. Make the facts about you agree everywhere: site, profiles, review sites.
5. Keep doing normal SEO. Google says the same work applies, and that llms.txt, special markup and cutting content into chunks are not needed for its AI features.

Do not promise results from any of these. For 2 and 3, tell the user the evidence is level 1 to 2 until their own numbers move.

## Answer with

1. Readable or blocked, by product.
2. Mention and citation rate with ranges, brand questions left out.
3. Up to five questions to work on, each with the page or outside source to change.
4. When to measure again, with the same questions. Monthly is enough.

## B2B and B2C

- **B2B**: comparison, integration and "best for our size" questions. Review sites and trade press matter.
- **B2C**: "best for my problem" questions. Product data, retailer listings and independent reviews matter.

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
python3 SKILL/scripts/growth_log.py check "review site listing"
python3 SKILL/scripts/growth_log.py add --kind move --area "GEO" --change "..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 2 --evidence 2
```

`check` first, because the idea may have been tried already. Every toolkit skill writes to the same `growth-log.csv`. The evidence and risk scales are in `references/evidence-and-risk.md`. At risk 3 or 4, nothing goes live until a named person approves it. Your recommendation is not an approval.

## Limits

A sample of answers is not what your buyers saw. Place, account and history change answers. Crawler rules change often, so check the links in `references/facts.md`.
