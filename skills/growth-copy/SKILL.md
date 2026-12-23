---
name: growth-copy
description: "Write marketing copy in versions built to be tested, with every claim checked against proof. Finds unproven numbers, expired proof and superlatives, and rejects test versions that differ too little or change several things at once. Use for headlines, ads, landing page or email copy, value propositions, subject lines, A/B copy variants, or checking whether copy claims are safe to publish."
---

# Growth Copy

Write copy people can trust and would want to read. No claim without proof, and one clear idea at a time.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and do not work out statistics by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## Before writing

Find out who is reading and what they just did, what stops them, what only this company can truthfully say, and what proof there is. Customers' own words from reviews, calls and tickets beat anything you invent. If something is missing, write with a marked gap like `[average setup time]`. Never invent a number, customer, quote, award, deadline or stock level.

Put the proof in `facts.csv` (`claim,source,checked,expires`), then check your draft against it:

```
python3 SKILL/scripts/copy_check.py claims draft.md --facts facts.csv
```

It finds numbers and strong words. It misses claims without either, such as "clears acne", and proof used out of context. Read for those yourself.

## Write

- A stranger should know from the first lines what is sold, to whom, and what they get.
- Specific beats strong. "Setup takes 10 days" beats "fast setup". **Use the best proof they have on the page itself**, such as a rating with its count. Do not leave it in a table below.
- Write the headline as a benefit in the customer's language, not as a list of specs.
- Every line earns its place. Cut words the reader would not say aloud.
- Answer the main worry close to the button. The button says what happens next, and matches what the business wants.
- Keep the scope of the proof. "A median of 2.4% across 38 accounts" is not "customers save 2.4%". One customer's result stays with that customer's name, in a quote.
- An expert who was paid is described as paid.
- Do not hide a known drawback behind the opposite claim.
- Health, money, safety and environmental claims: say in one line who should sign them off.

## When they ask for versions or a test

- Each version is a **whole new top**: its own headline, line and button, built on one idea such as time saved, money, ease, proof or a worry answered. Name the idea. Swapped words are not a version.
- **Test the strongest version against the page they have now.** They want to know if the new one is better than today. Say which to run first and which comes next.
- Give the length for that test, and for a smaller lift, so they see what the traffic can show:

```
python3 SKILL/scripts/copy_check.py versions versions.csv --weekly 9000 --rate 0.03 --limit 90
```

- If the traffic cannot show it, say so, pick the best one, and say what to watch.

If they did not ask for a test, do not add one. If they asked for one text, give one text.

## Write the answer

You already write good marketing advice. The script is here so the numbers under it are right. Use what it finds, and think past it.

- **Deliver the thing they asked for, finished enough to use today.** If they asked for budgets, give budgets. If they asked for emails, write the emails.
- **Lead with one plan.** The simplest change that fixes most of the problem beats a table of small ones. Give one number per setting. If an input is unclear, take the natural reading and say in one line what changes if it is wrong.
- Give every claim in their request a verdict, and say what a boss, agency or tool got wrong and why.
- Name what they did not ask about only if it changes the plan.
- Be honest about what the data cannot show, in one short list near the end.
- Leave out script names, checks that passed, who should approve what, and tests they did not ask for and cannot run.
- 400 to 700 words is usual, without counting copy you wrote for them.

Open with the copy, ready to paste and complete. Then a short table of what you refused and the true line that replaces it. If someone senior asked for a claim you cut, add one or two sentences the user can send them. Then anything to confirm before it goes live, only if it matters. Stop there.

## Log the decision

After they choose, offer in one line to log it. If they agree:

```
python3 SKILL/scripts/growth_log.py add --kind test --area "..." --change "..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 2 --evidence 2
```

Every toolkit skill writes to the same `growth-log.csv`. The scales are in `references/evidence-and-risk.md`. They belong in the log, never in the answer. You recommend. You never change a live system.

## B2B and B2C

- **B2B**: the reader has to defend the choice to others. Give them a number, a risk removed, and a next step that is not a sales trap.
- **B2C**: say what it is, what it costs, when it comes, and how to send it back.

## Limits

The checker compares words with the proof file. It does not know if the proof is any good. Dated pointers on advertising claims and reviews are in `references/facts.md`. Page problems other than words belong to growth-cro.
