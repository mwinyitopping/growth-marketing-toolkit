---
name: growth-research
description: "Turn what customers really said into campaign ideas. Pulls exact quotes from sales calls, reviews, support tickets, lost deals and refunds, checks each one word for word against its source, and matches it to proof and an offer. Use for voice of customer work, review mining, finding what to say in ads or on a page, customer pains and objections, or judging whether a quote or persona is backed by real customers. Not for writing the final copy (growth-copy)."
---

# Growth Research

Find what customers say in their own words, and which of it you can build a campaign on. A quote earns a campaign when several people say it, you can prove your answer to it, and there is something to offer.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and check each quote against its source by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## What to read

Use what they have. Two kinds of source beat a lot of one kind, because each hears different people.

| Source | Listen for | Hears mostly from |
|-|-|-|
| Sales calls | What made them look now, and how they describe the problem | People already interested |
| Support tickets | Where they got stuck, and what they expected instead | Customers with a problem |
| Reviews of you | The result they mention first | The very happy and the very unhappy |
| Reviews of competitors | What was promised and not delivered | People who may be looking again |
| Lost deals | What they chose, and why. The salesperson's reason is not the buyer's | People who said no |
| Refunds and cancellations | The promise that did not hold | People you disappointed |

Nothing to read yet? Give them five open questions for their next five customers, about the last time the problem happened and never "would you buy". Do not make up what customers would say.

Before you read, ask them to take out names, emails and phone numbers, or use a label such as `P01` for each person. The same person keeps the same label in every file.

## Collect the quotes

Write `quotes.csv` with the columns `quote,file,person,kind,theme`. `kind` is the source, such as `call` or `review`. `theme` is the problem in a few plain words.

- **Copy the words exactly**, mistakes included. Do not tidy, shorten in the middle, or join two sentences.
- Take what the customer said, never the salesperson's or the agent's words, or the summary at the top of the notes.
- Take quotes that go against the company's favourite idea too.
- Name the theme after the customer's problem, not after a product feature.

## Match each theme to proof and an offer

Write `angles.csv` with one row per theme: `idea,theme,angle,proof,proof_source,offer`.

- **angle:** one reason to buy, for one kind of person.
- **proof:** something that is true today and can be shown: a number with its source, a document, a demonstration. The quote shows the problem exists. It does not prove that you solve it.
- **offer:** the next step that fits this problem and that the business already agreed to. Suggest a new one if you like, marked as a suggestion, and leave the cell empty.
- Leave `proof` or `offer` empty when there is none. An empty cell is a finding.
- **idea:** an ID such as `idea014`, only for ideas they decide to run. `references/campaign-id.md` says where it goes.

Then check both files against the sources:

```
python3 SKILL/scripts/quotes.py quotes.csv --sources sources --angles angles.csv
```

It drops every quote it cannot find word for word, counts people instead of quotes, and sorts the angles into ready, needs proof, needs an offer, and heard from too few. Fix a quote by going back to the source. Never change the source.

## Judge it

- **Count people, not quotes.** One person who says it six times is one person.
- The count shows who you listened to. It does not show how common the problem is among all customers. Never turn it into a percentage of the market.
- A problem few people raise can still matter if it is expensive. Say so, and say what would confirm it.
- If customers disagree, check whether they are different kinds of buyer before you pick a side.
- One angle heard often, with no proof, is a job for the product or for the case study list. It is not a campaign yet.

## Using a customer's words in public

- Echoing the way customers describe a problem is fine. Putting quotation marks around it says a real person said exactly that.
- Ask the person before you publish their words, name or company, unless you already have a release. A support ticket or a recorded call is not a release.
- Never invent a customer, merge two people into one, or change what someone meant. The dated rules are in `references/facts.md`.

## Write the answer

Lead with the one to three angles to run first. For each: the quote with its file, how many people from which kinds of source, the proof, and the offer. Then:

- **needs proof**, with the cheapest way to get it
- what customers say that goes against the current message, if anything does
- quotes in the user's own material that could not be found in a source
- who is missing from this reading, in one line, and the next five conversations to have

Leave out script names, files you made and checks that passed. 400 to 650 words is usual. If they also want ads or a page, give the angle, proof and offer to growth-copy.

## Log the decision

After they choose, offer in one line to log it. If they agree:

```
python3 SKILL/scripts/growth_log.py check "wrong invoices found late"
python3 SKILL/scripts/growth_log.py add --kind test --area "..." --change "idea014: ..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 2 --evidence 1
```

Start the change with the ID, so the log and the reports match. Quotes alone are evidence level 1: good for choosing what to test. The scales are in `references/evidence-and-risk.md`. You recommend. You never change a live system.

## B2B and B2C

- **B2B**: several people decide. Note the role of each person, because the user, the buyer and the finance team have different problems. Two people from one company are one account.
- **B2C**: volume is easier to get. Keep new customers, repeat customers and people who sent it back apart.

## Limits

- The script checks that the words are in the file. It cannot tell if the person was a customer, if the review is real, or if the theme fits the quote. Read them.
- Transcripts made by software contain mistakes. Listen to the recording before you publish a quote from one.
- Three people as the least for a pattern is a house rule. Change it with `--min-people`.
