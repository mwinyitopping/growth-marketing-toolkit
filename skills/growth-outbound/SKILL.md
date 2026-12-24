---
name: growth-outbound
description: "Plan and judge outbound: which companies to contact, why now, what to say, how many people it takes, and what a held meeting costs. Checks a contact list for people who said stop, customers, duplicates and missing reasons, and reads results by meetings instead of opens or replies. Use for cold email, prospecting, SDR work, LinkedIn outreach, cold calls, account lists, or low reply rates. B2B. Not for email to your own subscribers (growth-email)."
---

# Growth Outbound

Outbound works when there is a reason to contact this company this month. Volume hides the lack of a reason, burns a market that does not refill, and damages the domain that your invoices are sent from.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and do not work out statistics by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## Is it the right channel?

Work it out before you write a word:

```
python3 SKILL/scripts/outbound.py plan --meetings 12 --rate 0.015 --accounts 900 --minutes 10 --hour-cost 45 --value 9000 --margin 0.7 --close 0.2
```

`--rate` is meetings held per person contacted. Use their own. If there is none, pick a cautious one, call it a guess, and show half of it too. Say no when a meeting is worth less than it costs, or when the plan would use up the market in a few months.

## Build the list

One row per person: `id,domain,country,reason,source,basis`. The id is a CRM record number, never an email or a name.

```
python3 SKILL/scripts/outbound.py list contacts.csv --stop stop.csv --customers customers.csv --out ready.csv
```

- **Start from the reason, then find companies that have it.** A new site, a new hire, a rule that changed, a tool they just dropped. "You are a leader in your industry" fits everyone.
- Each reason must be true, public and recent. Give the source. Never invent one, and never hint that you watched someone's visits.
- Never contact people who asked to stop. Do not use bought or scraped addresses.
- Two or three people per company, with different jobs and different messages.

## Know the rules first

Ask where the people are. The answer changes by country and by channel, and `references/facts.md` has the ones we checked.

- **Google's own guidelines tell senders not to email people who did not sign up.** Legal in a country does not mean welcome in Gmail. Tell the user, and keep it to a few messages one person has read.
- **Canada** needs consent, stated or implied, and the sender has to prove it.
- **UK**: companies can be emailed without consent. Sole traders and some partnerships cannot.
- **US**: B2B email is not exempt. Honest subject, postal address, a way to stop.
- **Anywhere not listed there**: say you have not checked it, and hold those contacts.
- **LinkedIn by hand.** Do not suggest tools that visit, connect or send for them.

If a rule stops the plan, offer what works there: people who asked for something, introductions, events, ads to the same companies, or a call where that is allowed.

## Write it

- **First message under 90 words**: the reason, the problem that usually comes with it, one piece of proof, one easy question.
- Ask for a small answer, such as "is this yours, or someone else's?", before you ask for half an hour.
- Write like one person to another. No "quick question", no fake "Re:", no pretending to have met.
- Say who you are and how to stop.
- Two follow-ups at most, days apart. Each adds something new. Then stop, and say so.
- Every fact about them comes from the list. Every claim about you has proof. Use [brackets] where only they know the fact.

Show the messages for two or three real rows of their list, so they see what changes and what does not.

## Read the results

```
python3 SKILL/scripts/outbound.py read results.csv --hour-cost 45 --value 9000 --margin 0.7 --close 0.2
```

Count people and held meetings: `name,contacted,bounced,replies,positive,meetings,optouts,complaints,hours`. Replies include "stop writing to me". Opens say nothing. If a list has a harm warning, stop it, even when it pays: complaints reach every email the company sends. To compare two messages, split one list at random.

## Write the answer

You already write good marketing advice. The script is here so the numbers under it are right. Use what it finds, and think past it.

- **Deliver the thing they asked for, finished enough to use today.** If they asked for budgets, give budgets. If they asked for emails, write the emails.
- **Lead with one plan.** The simplest change that fixes most of the problem beats a table of small ones. Give one number per setting. If an input is unclear, take the natural reading and say in one line what changes if it is wrong.
- Give every claim in their request a verdict, and say what a boss, agency or tool got wrong and why.
- Name what they did not ask about only if it changes the plan.
- Be honest about what the data cannot show, in one short list near the end.
- Leave out script names, checks that passed, who should approve what, and tests they did not ask for and cannot run.
- 400 to 700 words is usual, without counting copy you wrote for them.

Open with the verdict: do it, do it smaller, or do something else first.

## Log the decision

After they choose, offer in one line to log it. If they agree:

```
python3 SKILL/scripts/growth_log.py check "new logistics directors"
python3 SKILL/scripts/growth_log.py add --kind test --area "outbound" --change "..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 3 --evidence 1
```

Every toolkit skill writes to the same `growth-log.csv`. The scales are in `references/evidence-and-risk.md`. You recommend. You never change a live system.

## B2B and B2C

- **B2B**: this skill. If sales already talks to the company, ask them before anyone writes.
- **B2C**: do not send cold messages to private people. Suggest referrals, partners or ads.

## Limits

- It checks a list and does the sums. It does not find contacts and does not send.
- "Ready" means nothing was missing. A person reads each message before it goes out.
- The 90 words, two follow-ups, three people per company and 2% bounces are house rules.
- This is not legal advice.
