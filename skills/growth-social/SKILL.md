---
name: growth-social
description: "Judge organic social media by whether it brings business, not likes. Finds which topics, formats or platforms lead to signups beyond luck, flags totals carried by one viral post, and turns it into a posting plan. Use for organic social strategy, what to post, content pillars, posting schedule, LinkedIn, Instagram, TikTok, YouTube or X performance, whether social is worth the time, or founder-led content."
---

# Growth Social

Organic only. Paid social belongs to growth-paid-media. The question is which posts brought anyone closer to buying, what an hour of work brings, and whether that would happen again.

The script needs Python 3.9 or newer and nothing else. `SKILL` below means the folder this file is in. Run it from the folder that holds the user's files. If Python is not available, say so, and do not work out statistics by hand.

If `about-business.md` is in the folder, the attachments or the project, read it first and do not ask for what it answers. What the user says or exports now wins over it: point out differences. Flag any figure you use from it that is undated, over 90 days old or for a past month. No file is fine.

## Get the numbers

One row per post: `date,platform,topic,format,impressions,engagements,clicks,signups`. `signups` is whatever counts as business: orders, enquiries, trials. If they have no topics, tag them yourself and show the tags.

```
python3 SKILL/scripts/social_check.py posts.csv --by topic --goal signups
python3 SKILL/scripts/social_check.py posts.csv --by platform
python3 SKILL/scripts/social_check.py posts.csv --value 90 --hours 3 --hour-cost 50
```

If hours are given per post, add them up yourself per platform or topic, and work out results and profit per hour.

## Turn it into a plan

- **Views and likes are not the score.** Say it plainly when the most liked thing brings the least business. If one post makes up most of the views, look at the typical post.
- **Judge by the hour**, against what the hour costs. A platform that wins per post can lose per hour.
- **Links miss people.** Use "how did you hear about us" answers next to link data, and turn the share into a number of customers. Never cut a channel on link data alone. Those answers show where people found the company, not what this quarter's posts caused.
- **Move enough to matter.** If something clearly pays best, double or triple it, and say at what result you would step back. Tiny shifts teach nothing. The next posts may bring less each.
- **Give a yes or no to stopping something.** One thing dropped well frees more than four things trimmed.
- **Say how sure you are.** Under 5 posts, a topic has not been tested. A handful of orders ranks nothing. Newer posts had less time to bring orders.
- **Pull apart things that travel together.** If one person writes all the good posts, it could be the person or the topic. Suggest the cheap test: the same topic from the other account.
- **An agency or a new hire**: work out how many extra customers would pay for it, where they would post, and whether that is where results come from. A promise of impressions is not a result. If the answer is no, say what help would be worth paying for, and write the reply to send.
- **Fit the hours they have.** Include replies, editing and tracking. Show now and new, side by side. Make one good piece feed the others.
- Post what others cannot: own numbers, mistakes, customer questions, how the thing is made.

Give a calendar or post ideas only if they asked for a posting plan. Then name day, topic and the idea in one line, and stay with what their data shows about topics. Do not claim to know what an algorithm rewards.

## Write the answer

You already write good marketing advice. The script is here so the numbers under it are right. Use what it finds, and think past it.

- **Deliver the thing they asked for, finished enough to use today.** If they asked for budgets, give budgets. If they asked for emails, write the emails.
- **Lead with one plan.** The simplest change that fixes most of the problem beats a table of small ones. Give one number per setting. If an input is unclear, take the natural reading and say in one line what changes if it is wrong.
- Give every claim in their request a verdict, and say what a boss, agency or tool got wrong and why.
- Name what they did not ask about only if it changes the plan.
- Be honest about what the data cannot show, in one short list near the end.
- Leave out script names, checks that passed, who should approve what, and tests they did not ask for and cannot run.
- 400 to 700 words is usual, without counting copy you wrote for them.

Open with the decision. Then one table with posts, hours and results, the plan with amounts, what to fix in tracking, and one date with the numbers that would change your mind.

## Log the decision

After they choose, offer in one line to log it. If they agree:

```
python3 SKILL/scripts/growth_log.py add --kind move --area "..." --change "..." --metric "..." --baseline "..." --target "..." --stop-rule "..." --decision-date 2027-02-15 --owner "..." --risk 2 --evidence 2
```

Every toolkit skill writes to the same `growth-log.csv`. The scales are in `references/evidence-and-risk.md`. They belong in the log, never in the answer. You recommend. You never change a live system.

## B2B and B2C

- **B2B**: a few hundred of the right people matter more than reach. Look at who engaged.
- **B2C**: count saves, shares and visits to the product page along with sales. Creators and staff who get something for posting must say so. See `references/facts.md`.

## Limits

These are patterns in past posts. They do not prove that the topic caused the result. growth-copy checks claims in posts.
