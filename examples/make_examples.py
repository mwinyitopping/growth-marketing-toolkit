#!/usr/bin/env python3
"""Rebuild the sample files. Every company and number here is made up.

The problems planted in each file are listed in examples/README.md.
"""
import csv
import math
import os
import random
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))


def write(name, header, rows):
    path = os.path.join(HERE, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def poisson(rng, mean):
    if mean > 50:
        return max(0, round(rng.gauss(mean, math.sqrt(mean))))
    limit, k, p = math.exp(-mean), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def span(first, last):
    return [first + timedelta(i) for i in range((last - first).days + 1)]


def funnel(name, stages, table):
    rows = []
    for segment, periods in table.items():
        for period, (counts, revenue) in periods.items():
            for i, (stage, wait) in enumerate(stages):
                rows.append([period, segment, stage, counts[i], revenue if i == len(stages) - 1 else "", wait])
    write(name, ["period", "segment", "stage", "count", "revenue", "days_to_next"], rows)


def b2b():
    rng = random.Random(11)
    funnel("b2b/funnel.csv",
           [("Leads", 3), ("Qualified", 7), ("Demos", 10), ("Proposals", 45), ("Customers", "")],
           {"Inbound": {"previous": ((900, 360, 216, 97, 29), 261000), "current": ((905, 362, 148, 67, 14), 126000)},
            "Paid": {"previous": ((600, 150, 83, 33, 8), 72000), "current": ((900, 226, 124, 50, 6), 54000)}})
    # Pace: December, data through the 18th
    start, end, today = date(2026, 11, 1), date(2026, 12, 31), date(2026, 12, 18)
    channels = {"Google Ads": (420, 95, 1.0), "LinkedIn Ads": (380, 210, 1.0), "Review sites": (150, 60, 1.0)}
    rows = []
    for d in span(start, today):
        for channel, (daily, cost, _) in channels.items():
            weekend = 0.35 if d.weekday() >= 5 else 1.26
            spend = daily * weekend * rng.uniform(0.93, 1.07)
            if channel == "LinkedIn Ads" and d >= date(2026, 12, 7):
                spend *= 1.45
            wins = poisson(rng, spend / cost)
            # Leads take up to 10 days to be qualified, so recent days look empty
            age = (today - d).days
            if age < 10:
                wins = sum(rng.random() < age / 10 for _ in range(wins))
            rows.append([d, channel, round(spend, 2), wins])
    write("b2b/spend.csv", ["date", "channel", "spend", "conversions"], rows)
    write("b2b/plan.csv", ["channel", "budget", "max_cost", "locked"],
          [["Google Ads", 13000, 140, "no"], ["LinkedIn Ads", 11800, 260, "no"], ["Review sites", 4700, 100, "no"]])
    # A demo page test that looks like a win, stopped after 9 of 42 days
    write("b2b/demo-page-test.csv", ["version", "people", "conversions"],
          [["Current page", 1480, 44], ["Shorter form", 1512, 68]])
    # Weekly customers by region, for a market test plan
    rows = []
    for i, region in enumerate("Northeast Southeast Midwest Southwest Mountain Pacific Ontario Quebec".split()):
        size = [46, 38, 34, 26, 15, 41, 22, 14][i]
        for week in range(30):
            rows.append([region, date(2026, 5, 18) + timedelta(7 * week),
                         poisson(rng, size * (1 + 0.08 * math.sin(week / 4)))])
    write("b2b/market-history.csv", ["market", "week", "conversions"], rows)


def b2c():
    rng = random.Random(23)
    funnel("b2c/funnel.csv", [("Visits", ""), ("Add to cart", ""), ("Checkout", ""), ("Orders", "")],
           {"Email": {"previous": ((40000, 4800, 2880, 2016), 124992), "current": ((40500, 4870, 2910, 2040), 126480)},
            "Search": {"previous": ((120000, 9600, 5280, 3696), 214368), "current": ((118000, 9430, 5190, 3270), 189660)},
            "Paid social": {"previous": ((90000, 2700, 1215, 729), 35721), "current": ((190000, 5690, 2560, 1540), 75460)}})
    start, end, today = date(2026, 9, 1), date(2026, 10, 31), date(2026, 10, 18)
    rows, claimed, actual = [], [], []
    for d in span(start, today):
        real = 0
        for channel, daily, cost in (("Brand search", 200, 9), ("Shopping", 600, 21), ("Paid social", 760, 47), ("Video", 260, 60)):
            lift = 1.12 if d.weekday() >= 5 else 0.95
            spend = daily * lift * rng.uniform(0.94, 1.06)
            wins = spend / cost
            if channel == "Brand search" and d >= date(2026, 10, 5):
                spend *= 1.7  # more money, the same buyers
            wins = poisson(rng, wins)
            rows.append([d, channel, round(spend, 2), wins, round(wins * rng.uniform(56, 64), 2)])
            real += wins
            says = wins + poisson(rng, wins * 0.15)
            if channel == "Paid social" and d >= date(2026, 9, 28):
                says *= 2  # the purchase tag fires twice
            claimed.append([d, channel, round(spend, 2), says])
        actual.append([d, real + poisson(rng, 14)])
    claimed.insert(60, claimed[59])  # one row exported twice
    write("b2c/spend.csv", ["date", "channel", "spend", "conversions", "revenue"], rows)
    write("b2c/plan.csv", ["channel", "budget", "max_cost", "locked"],
          [["Brand search", 6400, 30, "no"], ["Shopping", 23000, 30, "no"], ["Paid social", 23600, 30, "no"],
           ["Video", 8000, 30, "yes"]])
    write("b2c/platform-claims.csv", ["date", "channel", "spend", "conversions"], claimed)
    write("b2c/store-orders.csv", ["date", "conversions"], actual)
    write("b2c/checkout-test.csv", ["version", "people", "conversions"],
          [["Current", 48210, 1446], ["One page checkout", 45105, 1489]])
    rows = []
    for i, city in enumerate("Avon Birch Cedar Dover Elm Fairview Grove Harbor Iris Juniper".split()):
        size = [900, 760, 640, 610, 480, 450, 330, 300, 210, 190][i]
        side = "withheld" if i in (1, 2, 5, 6, 9) else "exposed"
        rows.append([city, side, "before", poisson(rng, size * 3), ""])
        during = size * 0.97 * (1.13 if side == "exposed" else 1)
        rows.append([city, side, "during", poisson(rng, during), round(size * 3.1, 2) if side == "exposed" else ""])
    write("b2c/market-test.csv", ["market", "group", "period", "conversions", "extra_cost"], rows)


def search_rows(rng, queries, period):
    curve = [.27, .155, .105, .075, .055, .042, .033, .027, .022, .019, .012, .011, .010, .009, .008, .007, .007, .006, .006, .005]
    rows = []
    for query, page, views, position, factor in queries:
        base = curve[min(19, round(position) - 1)]
        rows.append([period, query, page, poisson(rng, views * min(0.75, base * factor)), views, position])
    return rows


def filler(rng, words, pages, count):
    out = []
    for i in range(count):
        position = round(rng.uniform(1, 18), 1)
        out.append((f"{rng.choice(words)} {rng.choice(['guide', 'ideas', 'cost', 'near me', 'reviews', 'for beginners', 'template', 'examples'])} {i}",
                    rng.choice(pages), rng.randint(300, 2600), position, rng.uniform(0.9, 1.1)))
    return out


SEARCH = ["period", "query", "page", "clicks", "impressions", "position"]


def b2b_channels():
    rng = random.Random(31)
    write("b2b/channels.csv", ["channel", "expected_cost", "max_cost", "max_spend", "evidence", "committed"],
          [["Google search", 140, 300, 5000, 3, ""], ["LinkedIn Ads", 230, 300, "", 2, ""],
           ["Review sites", 95, 200, 2500, 2, 1500], ["Podcast sponsorship", 260, 300, "", 1, ""],
           ["Meta Ads", 410, 300, "", 1, ""], ["Display retargeting", 60, 300, 600, 2, ""]])
    # SEO: a glossary page gets the views, a comparison page gets the customers
    known = [("examplefreight", "/", 5200, 1.1, 2.2), ("example freight pricing", "/pricing", 900, 1.2, 2.0),
             ("what is a bill of lading", "/glossary/bill-of-lading", 41000, 8.2, 1.0),
             ("freight audit software", "/freight-audit", 2600, 9.1, 1.0),
             ("freight invoice software comparison", "/compare", 1500, 6.8, 1.0),
             ("tms integration", "/integrations", 6200, 3.1, 0.35),
             ("freight billing software", "/freight-audit", 1900, 7.6, 1.0),
             ("freight billing software", "/blog/freight-billing", 1700, 9.4, 1.0)]
    words, pages = ["freight", "carrier", "invoice", "shipping"], ["/blog/a", "/blog/b", "/blog/c", "/glossary/carrier"]
    rows = search_rows(rng, known + filler(rng, words, pages, 70), "current")
    write("b2b/search.csv", SEARCH, rows)
    write("b2b/page-values.csv", ["page", "value_per_click"],
          [["/glossary/bill-of-lading", 0.05], ["/freight-audit", 9], ["/compare", 14], ["/integrations", 2.5],
           ["/blog/freight-billing", 0.6], ["/blog/a", 0.2], ["/blog/b", 0.2], ["/blog/c", 0.2], ["/glossary/carrier", 0.05]])
    # AI answers: 24 questions, 3 runs, two engines. Brand questions flatter the total
    rows = []
    topics = ["best freight audit software", "how to dispute a carrier invoice", "freight invoice automation tools",
              "software to catch duplicate freight charges", "tms with invoice matching", "freight audit for small shippers",
              "how to reduce accessorial charges", "freight payment companies compared", "ltl invoice errors",
              "audit parcel invoices automatically", "3pl billing software", "freight spend dashboard",
              "who offers freight audit apis", "freight claims software", "best tools for logistics finance teams",
              "outsourced freight audit cost", "freight accrual software", "carrier contract rate checker",
              "invoice matching for logistics", "fuel surcharge calculator software"]
    strength = {q: rng.betavariate(1.0, 4.5) for q in topics}
    strength["best freight audit software"] = strength["freight payment companies compared"] = 0.0
    for period, shift in (("previous", 0.0), ("current", 0.03)):
        for engine in ("ChatGPT", "Perplexity"):
            for q in topics + ["is example freight any good", "example freight pricing", "example freight vs rival one",
                               "example freight reviews"]:
                brand = "example freight" in q
                for _ in range(3):
                    chance = 0.97 if brand else (0 if strength[q] == 0 else min(0.95, strength[q] + shift))
                    named = rng.random() < chance
                    cited = named and rng.random() < 0.5
                    rivals = [n for n, w in (("Rival One", 0.6), ("Rival Two", 0.35)) if rng.random() < w]
                    rows.append([period, engine, q, "brand" if brand else "category", "yes" if named else "no",
                                 "yes" if cited else "no", ";".join(rivals)])
    write("b2b/ai-answers.csv", ["period", "engine", "question", "kind", "mentioned", "cited", "competitors"], rows)
    with open(os.path.join(HERE, "b2b/robots.txt"), "w", encoding="utf-8") as handle:
        handle.write("User-agent: *\nDisallow: /admin/\n\n# block AI\nUser-agent: GPTBot\nUser-agent: OAI-SearchBot\n"
                     "User-agent: PerplexityBot\nDisallow: /\n\nSitemap: https://www.example.com/sitemap.xml\n")
    write("b2b/demo-form.csv", ["field", "reached", "completed", "errors"],
          [["Work email", 1240, 1175, 40], ["Full name", 1175, 1160, 6], ["Company", 1160, 1131, 5],
           ["Phone", 1131, 760, 310], ["Team size", 760, 731, 4], ["Message", 731, 698, 2]])
    write("b2b/social-posts.csv", ["date", "platform", "topic", "format", "impressions", "engagements", "clicks", "signups"],
          social(rng, "linkedin", {"founder story": (14, 5200, .065, .002, .02), "customer result": (13, 2100, .022, .014, .16),
                                   "how to": (12, 2600, .028, .009, .045), "company news": (9, 1500, .02, .003, .02),
                                   "event": (3, 1900, .02, .01, .1)}, viral=("founder story", 210000)))
    with open(os.path.join(HERE, "b2b/draft.md"), "w", encoding="utf-8") as handle:
        handle.write("# Stop paying wrong freight invoices\n\nTeams using Example Freight recover 4.2% of freight spend in the first "
                     "90 days.\n\nWe check every invoice against your contract rates. Setup takes 10 days.\n\nTrusted by 450 shippers. "
                     "The only audit tool that never misses an error.\n\nOne customer cut disputes by 60%.\n\n[Book a demo](/demo)\n")
    write("b2b/facts.csv", ["claim", "source", "checked", "expires"],
          [["Customers recover a median of 2.4% of freight spend in the first 90 days", "Customer study, 38 accounts", "2026-10-02", ""],
           ["450 shippers use Example Freight", "Billing system", "2026-12-01", ""],
           ["Setup takes 10 days on average", "Onboarding report", "2026-11-15", ""],
           ["One customer cut invoice disputes by 60%", "Case study, signed release", "2025-09-01", "2026-09-01"]])
    write("b2b/referral-months.csv", ["month", "new_customers", "referred", "rewards_paid"],
          [["2026-01-01", 31, 0, 0], ["2026-02-01", 36, 0, 0], ["2026-03-01", 33, 0, 0], ["2026-04-01", 38, 0, 0],
           ["2026-05-01", 34, 0, 0], ["2026-06-01", 36, 0, 0], ["2026-07-01", 35, 9, 4500], ["2026-08-01", 38, 11, 5500],
           ["2026-09-01", 34, 10, 5000], ["2026-10-01", 37, 13, 6500], ["2026-11-01", 36, 12, 6000]])


def social(rng, platform, topics, viral):
    rows, start = [], date(2026, 9, 1)
    plan = [t for t, (count, *_) in topics.items() for _ in range(count)]
    rng.shuffle(plan)
    hit = plan.index(viral[0])
    for i, topic in enumerate(plan):
        _, views, engaged, clicked, signed = topics[topic]
        seen = viral[1] if i == hit else round(views * rng.lognormvariate(0, 0.45))
        clicks = poisson(rng, seen * clicked * (0.3 if i == hit else 1))
        rows.append([start + timedelta(2 * i), platform, topic, rng.choice(["text", "image", "video"]), seen,
                     poisson(rng, seen * engaged), clicks, sum(rng.random() < signed for _ in range(clicks))])
    return rows


def b2c_channels():
    rng = random.Random(47)
    write("b2c/channels.csv", ["channel", "expected_cost", "max_cost", "max_spend", "evidence", "committed"],
          [["Google Shopping", 21, 34, 20000, 3, ""], ["Brand search", 9, 34, 4000, 2, ""], ["Meta Ads", 31, 34, "", 2, ""],
           ["TikTok Ads", 30, 34, "", 1, ""], ["Influencers", 45, 34, "", 1, ""], ["Pinterest Ads", 33, 34, "", 1, ""]])
    # SEO: clicks fell because fewer people searched, while rank held
    seasonal = [("sunscreen for oily skin", "/sun", 30000, 3.0, 1.0), ("spf moisturizer", "/sun", 24000, 4.1, 1.0),
                ("after sun lotion", "/sun", 15000, 2.2, 1.0), ("example skin", "/", 9000, 1.0, 2.4),
                ("vitamin c serum", "/serum", 18000, 6.0, 1.0), ("retinol for beginners", "/guides/retinol", 21000, 5.2, 1.0),
                ("gentle face wash", "/cleanser", 12000, 7.4, 1.0)]
    steady = filler(rng, ["skin", "serum", "cream", "face"], ["/guides/a", "/guides/b", "/cleanser", "/serum"], 60)
    later = {"sunscreen for oily skin": (11500, 2.9), "spf moisturizer": (10500, 4.0), "after sun lotion": (3600, 2.2),
             "retinol for beginners": (20600, 6.6)}
    now = [(q, p, *(later[q] if q in later else (round(v * rng.uniform(.96, 1.04)), pos)), f) for q, p, v, pos, f in seasonal + steady]
    write("b2c/search.csv", SEARCH, search_rows(rng, seasonal + steady, "previous") + search_rows(rng, now, "current"))
    # CRO: one page is broken on phones, and one small page looks bad by chance
    rows = []
    for page, visits, desk, phone in (("/serum", 42000, .041, .026), ("/cleanser", 36000, .039, .025), ("/sun", 30000, .040, .009),
                                      ("/cream", 28000, .040, .0255), ("/kit", 24000, .029, .0185), ("/mist", 900, .039, .025),
                                      ("/balm", 700, .038, .024)):
        for device, share, rate in (("desktop", .35, desk), ("mobile", .65, phone)):
            n = round(visits * share)
            rows.append([page, "product", device, n, poisson(rng, n * rate)])
    write("b2c/pages.csv", ["page", "type", "device", "visitors", "conversions"], rows)
    write("b2c/email.csv", ["name", "kind", "audience", "delivered", "opens", "clicks", "conversions", "unsubscribes", "complaints", "bounces", "revenue"],
          [["Welcome 1", "flow", "new", 6200, 3300, 620, 236, 31, 2, 60, 13900], ["Cart reminder", "flow", "active", 4100, 2150, 690, 287, 12, 1, 9, 18100],
           ["New serum launch", "campaign", "active", 38000, 17900, 1290, 342, 95, 15, 110, 21200],
           ["Weekend sale", "campaign", "active", 37500, 16100, 1610, 468, 131, 21, 104, 25700],
           ["Weekend sale", "campaign", "lapsed", 52000, 9100, 420, 71, 910, 214, 1690, 3900],
           ["You will not believe this", "campaign", "active", 37200, 22300, 410, 58, 260, 44, 101, 3300],
           ["Win back", "flow", "lapsed", 5200, 1100, 95, 19, 88, 9, 120, 1050]])
    with open(os.path.join(HERE, "b2c/draft.md"), "w", encoding="utf-8") as handle:
        handle.write("# Calmer skin by next Sunday\n\nOur barrier cream is clinically proven to cut redness by 47% in 7 days.\n\n"
                     "Fragrance free. Tested on 62 people with sensitive skin. Rated 4.8 by 3,100 customers.\n\n"
                     "The best cream for eczema. Guaranteed results or your money back within 60 days.\n\nOnly 9 left!\n")
    write("b2c/facts.csv", ["claim", "source", "checked", "expires"],
          [["In a 28 day trial with 62 people, visible redness fell 27% on average", "Lab report, 2026", "2026-05-12", ""],
           ["Rated 4.6 by 3,100 customers", "Review platform export", "2026-12-15", ""],
           ["Money back within 60 days", "Refund policy", "2026-12-01", ""], ["Fragrance free", "Ingredient list", "2026-12-01", ""]])
    write("b2c/headline-versions.csv", ["version", "changes", "text"],
          [["Control", "", "Calm sensitive skin with our fragrance free barrier cream"],
           ["A", "wording", "Calm your sensitive skin with a fragrance free barrier cream"],
           ["B", "proof", "62 people tried it for 28 days. Redness fell 27% on average"],
           ["C", "offer and audience", "New parents: try it for 60 days, or your money back"]])
    write("b2c/social-posts.csv", ["date", "platform", "topic", "format", "impressions", "engagements", "clicks", "signups"],
          social(rng, "instagram", {"meme": (15, 9000, .08, .0008, .03), "routine demo": (14, 5200, .035, .0085, .10),
                                    "ingredient explainer": (12, 4300, .03, .005, .05), "giveaway": (4, 11000, .12, .006, .02)},
                 viral=("meme", 480000)))
    write("b2c/referral-orders.csv", ["order", "referrer", "customer", "date", "refunded", "match"],
          [["R-01", "C-114", "C-501", "2026-11-02", "no", "no"], ["R-02", "C-220", "C-220", "2026-11-03", "no", "yes"],
           ["R-03", "C-114", "C-502", "2026-11-04", "yes", "no"], ["R-04", "C-331", "C-503", "2026-11-06", "no", "no"],
           ["R-05", "C-408", "C-504", "2026-11-07", "no", "yes"], ["R-06", "C-114", "C-505", "2026-11-09", "no", "no"],
           ["R-07", "C-512", "C-501", "2026-11-12", "no", "no"], ["R-08", "C-619", "C-506", "2026-11-15", "no", "no"],
           ["R-09", "C-114", "C-507", "2026-11-18", "no", "no"], ["R-10", "C-114", "C-508", "2026-11-20", "no", "no"]])


SOURCES = {
    "call-01.txt": """Call with P01, finance lead at a food distributor. Made up.

Rep: What made you look at this now?
P01: Honestly, we only find the wrong invoices after we have paid them.
P01: Then somebody spends a week chasing the carrier.
Rep: Most customers get their money back in the first month.
P01: And month end is a mess. I have two people doing nothing but freight.
""",
    "call-02.txt": """Call with P02, logistics manager at a furniture maker. Made up.

P02: Nobody looks at the fuel surcharge until the quarter is over.
Rep: And who checks the rates today?
P02: It takes us eleven days to close the month and freight is always the last thing.
""",
    "call-03.txt": """Call with P07, transport planner at a parts wholesaler. Made up.

P07: The carriers never answer a dispute.
P07: I send the same dispute three times.
P07: Disputes, disputes, disputes. That is my whole Tuesday.
P07: If you fix disputes I will sign tomorrow.
""",
    "tickets.csv": """ticket,person,text
T-101,P03,"We found a double charge from March in June, can your tool look back that far?"
T-102,P04,"Finance is waiting for freight again, how do I export everything before month end?"
T-103,P05,"Where do I see invoices that are already paid but wrong?"
""",
    "reviews.txt": """Reviews of a competitor. Made up.

P06, 2 stars: It told us about the errors, but only after the money was gone.

P08, 3 stars: Good reports. Month end still takes us forever.
"""}


def research():
    folder = os.path.join(HERE, "b2b/sources")
    os.makedirs(folder, exist_ok=True)
    for name, text in SOURCES.items():
        with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
            handle.write(text)
    late, month, dispute = "errors found after paying", "month end takes too long", "carriers ignore disputes"
    write("b2b/quotes.csv", ["quote", "file", "person", "kind", "theme"],
          [["we only find the wrong invoices after we have paid them", "call-01.txt", "P01", "call", late],
           ["Nobody looks at the fuel surcharge until the quarter is over.", "call-02.txt", "P02", "call", late],
           ["We found a double charge from March in June", "tickets.csv", "P03", "ticket", late],
           ["Where do I see invoices that are already paid but wrong?", "tickets.csv", "P05", "ticket", late],
           ["only after the money was gone", "reviews.txt", "P06", "review", late],
           ["Most customers get their money back in the first month.", "call-01.txt", "P01", "call", late],
           ["month end is a mess", "call-01.txt", "P01", "call", month],
           ["It takes us 11 days to close the month", "call-02.txt", "P02", "call", month],
           ["freight is always the last thing", "call-02.txt", "P02", "call", month],
           ["Finance is waiting for freight again", "tickets.csv", "P04", "ticket", month],
           ["Month end still takes us forever.", "reviews.txt", "P08", "review", month],
           ["The carriers never answer a dispute.", "call-03.txt", "P07", "call", dispute],
           ["I send the same dispute three times.", "call-03.txt", "P07", "call", dispute],
           ["That is my whole Tuesday.", "call-03.txt", "P07", "call", dispute],
           ["If you fix disputes I will sign tomorrow.", "call-03.txt", "P07", "call", dispute]])
    write("b2b/angles.csv", ["idea", "theme", "angle", "proof", "proof_source", "offer"],
          [["idea001", late, "Get back what you already overpaid",
            "Customers recover a median of 2.4% of freight spend in the first 90 days", "Customer study, 38 accounts", "Book a demo"],
           ["", month, "Close the month without waiting for freight", "", "", "Book a demo"],
           ["", dispute, "Send a dispute once", "One customer cut invoice disputes by 60%", "Case study, signed release", "Book a demo"]])
    write("b2b/idea-spend.csv", ["channel", "ad", "spend"],
          [["LinkedIn Ads", "Overpaid | v1 | idea001", 5200], ["Google Ads", "Problem | Overpaid | idea001", 3800],
           ["LinkedIn Ads", "FirstNinetyDays | v1 | idea002", 4100], ["Meta Ads", "FirstNinetyDays | Video | v2 | idea002", 1900],
           ["LinkedIn Ads", "TenDaySetup | v1 | idea003", 1500], ["LinkedIn Ads", "Brand film", 1200]])
    rows = []
    for idea, leads, customers, revenue in (("idea001", 120, 7, 9000), ("idea002", 60, 16, 9000), ("idea003", 14, 2, 9000), ("unknown", 25, 4, 9000)):
        rows += [[idea, "yes" if i < customers else "no", revenue if i < customers else ""] for i in range(leads)]
    write("b2b/idea-customers.csv", ["idea", "customer", "revenue"], rows)


def onboarding(rng, today):
    """Fewer connect a carrier from September. Companies that run a first audit stay more often."""
    rows = []
    for i, start in enumerate(sorted(rng.choice(span(date(2026, 5, 1), date(2026, 12, 6))) for _ in range(840))):
        plan = "Assisted" if rng.random() < .3 else "Self-serve"
        connect = (.70 if start < date(2026, 9, 1) else .45) + (.12 if plan == "Assisted" else 0)
        steps = ["", "", ""]
        if rng.random() < connect:
            steps[0] = start + timedelta(min(int(rng.expovariate(1 / 3)), 40))
            if rng.random() < .75:
                steps[1] = steps[0] + timedelta(1 + int(rng.expovariate(1 / 3)))
                if rng.random() < .6:
                    steps[2] = steps[1] + timedelta(int(rng.expovariate(1 / 4)))
        left = ""
        if rng.random() < (.16 if steps[1] else .46):
            left = start + timedelta(5 + int(rng.expovariate(1 / 30)))
            steps = [s if s and s <= left else "" for s in steps]
        left = left if left and left <= today else ""
        steps = [s if s and s <= today else "" for s in steps]
        rows.append([f"S-{i + 1:04}", start, plan, *steps, left])
    write("b2b/signups.csv", ["id", "signed_up", "plan", "connected_carrier", "first_audit", "invited_finance", "left"], rows)


def subscribers(rng, today):
    """Starter leaves fast, many losses are failed payments, and one large account hides in the money lost."""
    rows = []
    for i in range(620):
        plan = "Starter" if rng.random() < .6 else "Team"
        start = date(2025, 3, 1) + timedelta(rng.randrange((today - date(2025, 3, 1)).days))
        end, monthly, day = "", 120 if plan == "Starter" else 480, 0
        while start + timedelta(day) <= today:
            day += 1
            if rng.random() < {"Starter": .0045 if day <= 60 else .0015, "Team": .0010}[plan]:
                end = start + timedelta(day)
                break
        end = end if end and end <= today else ""
        reason = ("payment" if rng.random() < .36 else "cancel") if end else ""
        rows.append([f"A-{i + 1:03}", start, end, monthly, plan, reason])
    rows.append(["A-621", "2025-04-14", "2026-10-20", 6900, "Team", "cancel"])
    write("b2b/customers.csv", ["id", "started", "ended", "monthly", "plan", "reason"], rows)


def outbound(rng):
    write("b2b/outbound.csv", ["name", "contacted", "bounced", "replies", "positive", "meetings", "optouts", "complaints", "hours"],
          [["New logistics director", 420, 4, 34, 21, 15, 5, 0, 62], ["Bought list, food industry", 2600, 221, 96, 14, 5, 71, 9, 30],
           ["Quick question subject", 610, 7, 67, 9, 6, 24, 1, 41], ["Carrier rate change", 380, 3, 26, 15, 10, 6, 0, 55]])
    reasons = ["Opened a second warehouse in Leeds in November", "Hiring a freight cost analyst since 1 December", "New logistics director since October",
               "Moved to a new carrier, per their press page", "Annual report names freight cost as a risk", "Added refrigerated routes this autumn"]
    rows = []
    for i in range(60):
        country = rng.choice(["US", "US", "US", "GB", "DE", "CA"])
        rows.append([f"K-{i + 1:03}", f"company{i // 2 + 1:02}.example", country, f"{reasons[i % 6]} ({i // 6 + 1})", "Company website",
                     "published address" if country == "CA" else ""])
    rows[4][0], rows[9][4], rows[10][4] = "K-002", "Purchased list", "Purchased list"
    rows[14][3], rows[20][2] = "", ""
    canada = next(r for r in rows[30:] if r[2] == "CA")
    canada[5] = ""
    for r in rows[44:56]:
        r[3] = "They are a leader in their industry"
    write("b2b/contacts.csv", ["id", "domain", "country", "reason", "source", "basis"], rows)
    write("b2b/stop.csv", ["id", "domain"], [["K-007", ""], ["", "company12.example"]])
    write("b2b/customer-domains.csv", ["domain"], [["company09.example"], ["company31.example"]])


def orders(rng, today):
    """People who start with the cleanser come back more. Sunscreen brings more first orders."""
    rows, number = [], 0
    for i in range(1500):
        product = rng.choices(["Sunscreen", "Cleanser", "Gift set"], [.5, .35, .15])[0]
        day = date(2026, 3, 1) + timedelta(rng.randrange((today - date(2026, 3, 1)).days + 1))
        again, item = {"Sunscreen": .22, "Cleanser": .41, "Gift set": .12}[product], product
        while day <= today:
            number += 1
            rows.append([f"C-{i + 1:04}", day, round(rng.uniform(24, 58), 2), item])
            if rng.random() > again:
                break
            day, again, item = day + timedelta(max(5, round(rng.gauss(52, 16)))), .55, "Cleanser"
    rows.sort(key=lambda r: (r[1], r[0]))
    write("b2c/orders.csv", ["customer", "date", "amount", "product"], rows)


if __name__ == "__main__":
    research()
    onboarding(random.Random(41), date(2026, 12, 8))
    subscribers(random.Random(42), date(2026, 12, 8))
    outbound(random.Random(43))
    orders(random.Random(44), date(2026, 12, 8))
    b2b()
    b2c()
    b2b_channels()
    b2c_channels()
