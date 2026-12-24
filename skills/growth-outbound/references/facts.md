# Dated facts

Rules set by other companies and regulators, each with its own source. Read on 22 December 2026 unless a line says otherwise. Rules change, so open the link before you rely on one for a big decision.

Anything in a skill that is not listed here is arithmetic, statistics, or a house rule. House rules are opinions. They are labelled, and you can change the numeric ones in `growth-settings.json`.

## Tests

- Checking a test every day and stopping at the first good result breaks it. With a 5% error setting, repeated checking can push false wins to 26.1% in the worst case described. Decide the sample size first. [Evan Miller](https://www.evanmiller.org/how-not-to-run-an-ab-test.html)
- Microsoft found a broken split (sample ratio mismatch) in about 6% of its A/B tests, and says not to trust a result until you find the cause. Microsoft alerts at p below 0.0005. The 0.001 used here is a house rule. [Microsoft Research](https://www.microsoft.com/en-us/research/articles/diagnosing-sample-ratio-mismatch-in-a-b-testing/)

## Ad spend

- Google Ads can spend up to twice the average daily budget on one day, and no more than 30.4 times the average daily budget in a month for most campaigns. One expensive day is not proof of a problem. [Google Ads Help](https://support.google.com/google-ads/answer/1704443?hl=en)
- Other platforms have their own rules. They are not listed, because we could not read them at the source.

## Google Search

- Position is the topmost position your site held. An AI Overview counts as one position, and a click on a link inside it counts as a click. [Search Console Help](https://support.google.com/webmasters/answer/7042828?hl=en)
- Rare queries are left out of the query table but stay in the chart totals. The table shows at most 1,000 rows. [Search Console Help](https://support.google.com/webmasters/answer/17010575)

## AI search

- Google says normal SEO still applies to AI Overviews and AI Mode, and that you do not need llms.txt, special markup or content cut into chunks. Page updated 2 December 2026. [Google Search Central](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)
- Blocking Google-Extended does not affect Google Search. `nosnippet` and `max-snippet` limit what AI Overviews and AI Mode can use. Search Console also has a control for generative AI in Search. Page updated 24 November 2026. [Google Search Central](https://developers.google.com/search/docs/fundamentals/gen-ai-controls)
- Search Console has a Generative AI report with clicks, impressions and click rate for AI Overviews and AI Mode. It does not cover the Gemini app. [Search Console Help](https://support.google.com/webmasters/answer/16984139?hl=en)
- Bing Webmaster Tools shows how often AI answers cite your pages, plus a sample of the grounding queries. It launched as a public preview in February 2026. [Bing Webmaster Blog](https://blogs.bing.com/webmaster/February-2026/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview)
- OpenAI: OAI-SearchBot puts sites in ChatGPT search. GPTBot is for training. You can allow one and block the other. ChatGPT-User acts for a person, and robots.txt may not apply to it. [OpenAI](https://developers.openai.com/api/docs/bots)
- Anthropic: Claude-SearchBot improves search results, Claude-User opens pages when a person asks, ClaudeBot is for training. All three follow robots.txt. [Anthropic](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler)
- Perplexity: PerplexityBot is for search results and not for training. Perplexity-User generally ignores robots.txt. Changes can take 24 hours. [Perplexity](https://docs.perplexity.ai/docs/resources/perplexity-crawlers.md)

## Pages

- Google's Core Web Vitals targets: main content within 2.5 seconds (LCP), response to input within 200 milliseconds (INP), layout shift of 0.1 or less (CLS). Each is measured at the 75th percentile of visits. [web.dev](https://web.dev/articles/vitals)

## Email

- Gmail: keep the spam rate below 0.1% and never let it reach 0.3%. Above 0.3%, a sender cannot get help with delivery problems. [Google sender guidelines](https://support.google.com/mail/answer/81126?hl=en), [Google sender FAQ](https://support.google.com/mail/answer/14229414?hl=en)
- Gmail: anyone sending 5,000 or more messages a day to Gmail needs SPF, DKIM and DMARC. Marketing email also needs one-click unsubscribe. Same sources.
- Yahoo: keep the spam rate below 0.3% and honor unsubscribes within 2 days. [Yahoo Sender Hub](https://senders.yahooinc.com/best-practices)
- Outlook.com: domains sending more than 5,000 a day must pass SPF, DKIM and DMARC. Messages that fail have been rejected since 5 May 2025. [Microsoft](https://techcommunity.microsoft.com/blog/microsoftthreatprotectionblog/strengthening-email-ecosystem-outlook%E2%80%99s-new-requirements-for-high%E2%80%90volume-senders/4399730)
- Apple Mail Privacy Protection downloads images in the background whether or not a person engages with the email. That makes open rates unreliable. [Apple](https://www.apple.com/legal/privacy/data/en/mail-privacy-protection/)

## Subscriptions and cancelling

All read on 24 December 2026.

- US: anyone selling online with automatic renewal or a trial that turns paid must state the main terms before taking billing details, get clear consent before charging, and offer a simple way to stop the charges (ROSCA). [15 USC 8403](https://www.govinfo.gov/link/uscode/15/8403)
- US: the FTC's 2024 "click to cancel" rule is not in force. A court struck it down in July 2025. The FTC asked for comments on a new one in March 2026. The older rule that remains covers only prenotification plans. States have their own laws, which are not listed here. [Federal Register](https://www.govinfo.gov/content/pkg/FR-2026-03-13/html/2026-04952.htm)
- UK: new rules cover consumer subscription contracts made on or after 1 January 2027. They include reminder notices, a 14 day cooling-off period at the start and after some renewals, and a simple way to leave online if people joined online. Offers to stay must not slow people down, and questions about why must be optional. Business customers are not covered. [UK guidance](https://assets.publishing.service.gov.uk/media/6acf97da2de3184ccf8b814e/subscription-contracts-rules-guidance.pdf), published December 2026
- EU: consumers can withdraw from most distance contracts within 14 days. Since 19 June 2026, sellers must offer an easy to find withdrawal function online. [EUR-Lex summary](https://eur-lex.europa.eu/EN/legal-content/summary/consumer-information-right-of-withdrawal-and-other-consumer-rights.html)
- Stripe retries failed payments by itself on new accounts, up to 8 times in 2 weeks. After some declines, such as a lost or stolen card, a retry works only with a new payment method. [Stripe](https://docs.stripe.com/billing/revenue-recovery/smart-retries)

## Outbound

All read on 24 December 2026.

- Gmail: Google's sender guidelines say not to buy email addresses, and not to send messages to people who did not sign up to get them. They also say to start with low volume and increase it slowly. [Google](https://support.google.com/mail/answer/81126?hl=en)
- Google Workspace: 2,000 messages a day for each user, and 500 on a trial. Accounts that send spam can lose the right to send for good. [Google](https://knowledge.workspace.google.com/admin/gmail/gmail-sending-limits-in-google-workspace)
- Microsoft 365: 10,000 recipients a day for each mailbox, plus a daily limit on outside recipients for the whole organization. Microsoft says to use a specialist provider for bulk commercial email. [Microsoft](https://learn.microsoft.com/en-us/office365/servicedescriptions/exchange-online-service-description/exchange-online-limits)
- UK: the consent rule for marketing email does not apply to companies. It does apply to sole traders and some partnerships. Say who you are and how to opt out. A named work address is personal data, so data protection law applies and the person can always object. [ICO](https://ico.org.uk/for-organisations/direct-marketing-and-privacy-and-electronic-communications/business-to-business-marketing/)
- Canada: consent can be implied for 2 years after a purchase and 6 months after an inquiry. It can also be implied by a published work address, if nothing there says no such messages, and yours is about their work. The sender must prove consent. [CRTC](https://crtc.gc.ca/eng/com500/guide.htm)
- US calls: most calls from a business to a business are exempt from the Telemarketing Sales Rule. Offers to employees for their own use are not. [FTC](https://www.ftc.gov/business-guidance/resources/complying-telemarketing-sales-rule)
- US calls: an AI generated voice counts as an artificial voice under the TCPA, so such calls need consent first. [FCC](https://www.fcc.gov/document/fcc-confirms-tcpa-applies-ai-technologies-generate-human-voices)
- EU countries set their own rules for email to companies. They are not listed, because we have not checked them one by one. Check each country.
- LinkedIn: its rules on software and automation are not summarized, because we could not read them at the source. Open [its page on prohibited software](https://www.linkedin.com/help/linkedin/answer/a1341387/prohibited-software-and-extensions?lang=en) first.

## Law, in short

This is a pointer for a first check, and not legal advice. Your own country's rules may differ.

- US advertising claims: have a reasonable basis before you publish a claim. [FTC](https://www.ftc.gov/legal-library/browse/ftc-policy-statement-regarding-advertising-substantiation)
- US email (CAN-SPAM): B2B email is not exempt. Honest subject lines, a postal address, and opt-outs handled within 10 business days. Paying people to forward your email can make you responsible for it. [FTC](https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business)
- Canada email (CASL): you need consent, stated or implied. Opt-outs take effect within 10 business days. [CRTC](https://crtc.gc.ca/eng/com500/faq500.htm)
- US testimonials: words shown as an exact quote must be the person's own. You may reword an endorsement, but not in a way that distorts their opinion or takes it out of context. If their result is better than customers can generally expect, say clearly what is usual. Read 24 December 2026. [16 CFR 255](https://www.ecfr.gov/current/title-16/chapter-I/subchapter-B/part-255)
- US testimonials: a rule in force since 21 October 2024 bans fake or false ones, including false statements about the person's experience. Read 24 December 2026. [FTC](https://www.ftc.gov/business-guidance/resources/consumer-reviews-testimonials-rule-questions-answers)
- US reviews and referrals: people who get a reward must say so when they recommend you, and you cannot make a reward depend on a positive review. [FTC](https://consumer.ftc.gov/business-guidance/resources/ftcs-endorsement-guides-what-people-are-asking)
