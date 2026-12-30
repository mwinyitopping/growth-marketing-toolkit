![Growth Marketing Toolkit: measure what works, decide what to fix, pace the budget](assets/banner.png)

<p align="center">
  <a href="#the-skills">Skills</a> ·
  <a href="#how-to-use-this">How to use</a> ·
  <a href="#try-it-in-two-minutes">Try it</a> ·
  <a href="docs/guide.md">Guide</a> ·
  <a href="#limits">Limits</a>
</p>

# Growth Marketing Toolkit

Fifteen skills that help your AI assistant answer the questions growth marketers get asked: is this result real, what broke, will we land on budget, where should the money go, what should we say, why do customers leave. For B2B and B2C. They work in Claude, Codex, Copilot and Gemini.

You bring an export and a question. You get a decision, the numbers under it, and what would change your mind.

## What you get

- **Calculated numbers.** Each of the fifteen has a small calculator that does the statistics and the money maths the same way every time. The AI explains the result. It does not guess it.
- **A "not enough data" answer.** If a test is too small or the leads are too recent, it says so, and gives the date or the size that would settle it.
- **Checks you would skip.** Broken test splits, rows exported twice, ad tags that fire twice, months of different length, deals that had no time to close.
- **Memory.** All skills write to one [decision log](docs/formats.md#3-the-decision-log), so you see what is due, and what was tried before.
- **Sources.** Rules from Google, OpenAI, the FTC and others link to their own pages, [with the date we read them](shared/facts.md). Everything else is labelled as our opinion, and you can change it.

Not sure where to begin? The [guide](docs/guide.md) starts with your question and tells you which skill and which file.

## The skills

New here? Start with [Business setup](skills/business-setup/SKILL.md). You describe the business once, and every skill below reads it. [How it works](#describe-your-business-once-optional).

| | Skill | Ask | You get |
|-|-|-|-|
| **Measure** | [Measure](skills/growth-measure/SKILL.md) | "Our test is up 9%. Ship it?" | A verdict with its range, and what the platforms overclaim |
| **Decide** | [Decide](skills/growth-decide/SKILL.md) | "Why did revenue drop?" | The step and segment that broke, and at most three moves |
| **Budget** | [Pace](skills/growth-pace/SKILL.md) | "Will we land on budget?" | A forecast, and a daily amount per channel |
| | [Paid media](skills/growth-paid-media/SKILL.md) | "How do we split 30,000 a month?" | The most you can pay per customer, and a plan with targets |
| **Channels** | [SEO](skills/growth-seo/SKILL.md) | "Which pages should we work on?" | Targets ranked by money, not by search volume |
| | [GEO](skills/growth-geo/SKILL.md) | "Why does ChatGPT never mention us?" | Who gets named, which crawlers you block, what to change |
| | [Email](skills/growth-email/SKILL.md) | "What do we send next quarter?" | What each email earns after the people who leave, and a plan |
| | [Social](skills/growth-social/SKILL.md) | "Is LinkedIn worth our time?" | What brings business, per post and per hour |
| | [Referrals](skills/growth-referrals/SKILL.md) | "Should we raise the reward?" | Extra customers, not only credited ones |
| | [Outbound](skills/growth-outbound/SKILL.md) | "Should we do cold email?" | What a meeting costs, a checked list, and messages with a real reason |
| **Message** | [Research](skills/growth-research/SKILL.md) | "What do customers say we should talk about?" | Exact quotes, checked, each matched to proof and an offer |
| **Convert** | [CRO](skills/growth-cro/SKILL.md) | "Why does this page not convert?" | The page, device or field that loses the most money |
| | [Copywriting](skills/growth-copy/SKILL.md) | "Rewrite our home page" | Copy where every claim has proof |
| **Keep** | [Onboarding](skills/growth-onboarding/SKILL.md) | "Why do new signups never get going?" | The step where they stop, and how to remove it |
| | [Retention](skills/growth-retention/SKILL.md) | "Why is churn up?" | Who leaves, when and what it costs, and what to do first |

## How to use this

You do not write code, and you do not need to learn commands. You install it once, then ask questions in plain words.

Pick your app: [Claude](#in-the-claude-app-web-or-desktop), [Claude Code](#in-claude-code), or [Codex, Copilot and Gemini](#in-codex-microsoft-copilot-or-gemini).

### In the Claude app (web or desktop)

Nothing to install on your computer.

1. **Download** [growth-marketing-toolkit.zip](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-marketing-toolkit.zip). Do not unzip it. If your browser unzips it for you (Safari can), zip the folder again.
2. **Let Claude run code.** In Claude, open Settings, then Capabilities, and turn on "Code execution and file creation". Newer versions call it "Create and edit files".
3. **Add the toolkit.** Open [Plugins](https://claude.ai/customize/plugins), click **Add**, then **Upload plugin**, and choose the ZIP. If you see **Customize** in the sidebar, Plugins is inside it.
4. **Start a chat**, attach your export (a CSV works best), and ask. For example: "Here is our ad spend and our budgets. Will we land on budget this month?"

Claude picks the right skill by itself. If it does not, name it: "Use growth-pace."

Claude's help pages say plugins work on every plan. On a Team or Enterprise plan, an owner may have to allow it. [Claude's own instructions](https://support.claude.com/en/articles/12512180-use-skills-in-claude), read on 23 December 2026.

**Only want one skill?** Download it and upload it in the same place. If Claude refuses it there, use Customize, then Skills, then the plus button, then Create skill, then Upload a skill.

 [Measure](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-measure.zip) · [Decide](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-decide.zip) · [Pace](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-pace.zip) · [Paid media](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-paid-media.zip) · [SEO](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-seo.zip) · [GEO](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-geo.zip) · [Research](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-research.zip) · [CRO](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-cro.zip) · [Email](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-email.zip) · [Copywriting](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-copy.zip) · [Social](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-social.zip) · [Referrals](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-referrals.zip) · [Outbound](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-outbound.zip) · [Onboarding](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-onboarding.zip) · [Retention](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/growth-retention.zip) · [Business setup](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/business-setup.zip)

### In Claude Code

```
/plugin marketplace add mwinyitopping/growth-marketing-toolkit
/plugin install growth-marketing-toolkit@growth-marketing-toolkit
```

This runs on your own computer, so you need Python 3.9 or newer there. Check with `python3 --version`. Then open the folder with your exports and ask.

### In Codex, Microsoft Copilot or Gemini

The skills use the open SKILL.md format, which these apps read too. The steps come from each company's own help pages, read on 23 December 2026.

<details>
<summary><b>Codex</b>: the whole toolkit at once</summary>

1. Open a terminal and paste these two lines. They need the [Codex CLI](https://github.com/openai/codex).

   ```
   codex plugin marketplace add mwinyitopping/growth-marketing-toolkit
   codex plugin add growth-marketing-toolkit@growth-marketing-toolkit
   ```

2. Restart Codex or the ChatGPT desktop app.
3. Open the folder with your exports and ask. To name a skill, type `$` in the CLI or `@` in the app, then pick it.

The scripts run on your own computer, so you need Python 3.9 or newer. OpenAI says its IDE extension does not support plugins. Sources: [plugins](https://learn.chatgpt.com/docs/plugins), [adding a marketplace](https://developers.openai.com/plugins/build/plugins), [skills](https://learn.chatgpt.com/docs/build-skills).

</details>

<details>
<summary><b>Microsoft Copilot</b>: one skill at a time, Premium only</summary>

1. Download a skill from the list below. Do not unzip it.
2. In Copilot, open **Home**, right-click **Agents**, and choose **More agents**.
3. Open **Add**, choose **Upload skill**, and pick the ZIP.
4. Check the name and description, then save.
5. Start a chat, pick the skill under Agents & Skills, attach your export, and ask.

Microsoft says skills need Microsoft Copilot (Premium). It accepts Python scripts, without internet access. You also need permission to open Agents & Skills, so ask your admin if you do not see it. Sources: [adding skills](https://support.microsoft.com/en-us/microsoft-365-copilot/create-edit-skills-copilot), [what scripts can do](https://learn.microsoft.com/en-us/plugins/build-copilot-chat-skills).

</details>

<details>
<summary><b>Gemini</b>: one skill at a time</summary>

1. Download a skill from the list below. Do not unzip it.
2. On [gemini.google.com](https://gemini.google.com), open **Customize**, then **Skills**.
3. Click **Create**, then **Upload**. Pick the ZIP, click **Open**, then **Upload**.
4. Review it and click **Create**.
5. In a chat, type `/`, pick the skill, attach your export, and ask.

Google says you must be 18 or over and signed in. It says scripts can run, but not ones that need the internet. Sources: [bringing skills from other apps](https://support.google.com/gemini/answer/18977944), [using skills](https://support.google.com/gemini/answer/17094296).

</details>

<details>
<summary><b>Downloads for Copilot and Gemini</b></summary>

These ZIPs hold the same skills as the ones for Claude, packed the way Copilot and Gemini ask for. Start with Business setup and the one or two you need.

[Measure](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-measure.zip) · [Decide](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-decide.zip) · [Pace](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-pace.zip) · [Paid media](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-paid-media.zip) · [SEO](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-seo.zip) · [GEO](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-geo.zip) · [Research](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-research.zip) · [CRO](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-cro.zip) · [Email](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-email.zip) · [Copywriting](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-copy.zip) · [Social](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-social.zip) · [Referrals](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-referrals.zip) · [Outbound](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-outbound.zip) · [Onboarding](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-onboarding.zip) · [Retention](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/growth-retention.zip) · [Business setup](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/gemini-copilot/business-setup.zip)

</details>

**Check the numbers.** When a skill uses a script, ask: "Did the script run? Paste its raw output." If it did not run, do not rely on the numbers. Attach `about-business.md` to each new chat, unless the app works in your folder.

### Why does it mention Python?

Every skill except Business setup comes with a small calculator, written in Python. AI models can slip when they do statistics in their head. With the calculator, the same data gives the same numbers every time, and anyone can check how they were worked out.

Your AI app runs it for you. In the Claude app it runs on Claude's side. The calculators work only on the files you give them, need nothing else installed, and never go online.

### What to bring

| You need | Why |
|-|-|
| An export: CSV from your ad platform, analytics, shop or CRM | The skills work on your numbers, not on benchmarks |
| Your margin, or what a customer is worth | It turns rates into money |
| One question | "Should we ship this test?" beats "analyze this" |

Messy column names are fine. Take out names, emails and card details first. The [guide](docs/guide.md) lists which file fits which question.

**In the app, keep your decision log.** Files made in one chat do not follow you to the next. If you let Claude log a decision, download `growth-log.csv` and attach it next time. In Claude Code it stays in your folder.

### Describe your business once (optional)

Ask: "Set up my business file." It asks a few questions and writes `about-business.md`, one page with what you sell, your margin, what a customer is worth, your goals, who approves budgets, and examples you liked and rejected. Every skill here reads it, so you do not answer the same questions again. The same file works with [google-ads-toolkit](https://github.com/mwinyitopping/google-ads-toolkit), [meta-ads-toolkit](https://github.com/mwinyitopping/meta-ads-toolkit) and [linkedin-ads-toolkit](https://github.com/mwinyitopping/linkedin-ads-toolkit).

- **In the Claude app,** a file does not follow you to the next chat. Download it, then attach it each time. Or create a [project](https://claude.ai/projects), add the file to its project knowledge, and start your chats there. After a change, replace the old copy. ([Claude's steps](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects), read on 23 December 2026)
- **In Claude Code,** it stays in your folder. Start Claude in that folder.

What you say in the chat wins over the file, and the skills point out old figures. Keep passwords, customer names and contact details out of it. Anyone you share the file or the project with can read your margins.

### Connect your accounts (optional)

Exports are enough. If you want Claude to read the numbers itself, Meta and Google have official connectors. We found none for LinkedIn Ads. [Steps for each, and how to keep them from changing anything](docs/connectors.md).

## Try it in two minutes

Download the [sample data](https://github.com/mwinyitopping/growth-marketing-toolkit/raw/main/downloads/sample-data.zip), unzip it, and attach `b2c/checkout-test.csv` to a chat:

> The one page checkout is up 10%. Should we ship it?

A quick look says yes: 3.30% against 3.00%. The calculator says this:

```
Split check: p = below 0.001. FAILED

VERDICT: DO NOT USE THIS RESULT
The groups are not the size the split should give. People are being lost or
counted differently in one version, and those people are rarely typical.

Why it matters: about 3,105 people are missing from One page checkout. If none
of them would have converted, the lift goes from +10.1% to +3.0%, p-value 0.420.
```

If you cloned the repository, you can run it without an AI too:

```
python3 skills/growth-measure/scripts/measure.py read examples/b2c/checkout-test.csv
```

There are 31 more questions with an [answer key](examples/README.md), for a made-up B2B company and a made-up B2C shop.

## Follow one idea from ad to customer

An ad, an email and a page about the same idea usually have three different names. Give the idea one ID, such as `idea014`, and put it in the link, the ad name, the form and the CRM. [The setup page](shared/campaign-id.md) has the steps for Google, LinkedIn and Meta, and for HubSpot, Typeform, Calendly, Contact Form 7, WPForms and Marketo Engage. Then ask: "Which idea brings customers, and what does each one cost?"

## What is fact and what is opinion

| Kind | Example | Where |
|-|-|-|
| Someone else's rule | Gmail wants spam complaints under 0.1% | [Dated, with a link](shared/facts.md) |
| Arithmetic and statistics | Range of a lift | In the scripts. They match SciPy, statsmodels and lifelines, and 50 automatic tests run them |
| House rule | Judge a test after two weeks at least | Our opinion. [Change it](docs/guide.md#change-the-rules) |

## Works with

[google-ads-toolkit](https://github.com/mwinyitopping/google-ads-toolkit), [meta-ads-toolkit](https://github.com/mwinyitopping/meta-ads-toolkit) and [linkedin-ads-toolkit](https://github.com/mwinyitopping/linkedin-ads-toolkit) build and run the campaigns on each platform. This toolkit decides how much they get, and whether they work. All four use the same campaign names and campaign IDs. The [shared formats](docs/formats.md) let any other ad platform join.

## Limits

- It reads exports. The toolkit itself does not connect to your accounts, and it never changes anything live. If you add a platform's connector, that connector may be able to, so [keep approval on](docs/connectors.md#three-rules-before-you-connect).
- It shows where something broke. The reason often needs a person who knows what changed that week.
- Outside rules were read between 22 and 24 December 2026. Open the link before a big decision.
- Nothing here is legal advice.

## Contribute

The most useful thing you can send is a case where a skill got it wrong, with made-up numbers. To add a skill, follow [these steps](docs/formats.md#adding-your-own-skill). Edit shared files in `shared/`. `skills/business-setup`, `shared/campaign-id.md` and the line about `about-business.md` in each skill are the same in every toolkit, so change them everywhere or not at all. Then run `./sync-shared.sh`, then `python3 build-zips.py`, then `python3 -m unittest discover tests`. If you change the wording of a skill, run the sample questions again.

## Author

Made by [Mwinyi Topping](https://github.com/mwinyitopping), with Claude. [MIT license](LICENSE).
