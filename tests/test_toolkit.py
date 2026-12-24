"""Run with: python3 -m unittest discover tests

Reference values come from SciPy, statsmodels and lifelines, worked out separately.
"""
import csv
import filecmp
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "shared"))
import growth_common as g  # noqa: E402

SCRIPTS = {name: f"skills/growth-{skill}/scripts/{name}.py" for name, skill in {
    "measure": "measure", "funnel": "decide", "pace": "pace", "convert": "pace", "media": "paid-media", "seo": "seo",
    "ai_visibility": "geo", "cro": "cro", "email_check": "email", "copy_check": "copy", "social_check": "social",
    "referrals": "referrals", "quotes": "research", "ideas": "measure", "onboarding": "onboarding",
    "retention": "retention", "outbound": "outbound", "growth_log": "decide"}.items()}


def call(script, *args, cwd=None):
    path = os.path.join(ROOT, SCRIPTS[script])
    return subprocess.run([sys.executable, path, *map(str, args)], capture_output=True, text=True, cwd=cwd or ROOT)


class Case(unittest.TestCase):
    def ok(self, script, *args, cwd=None):
        out = call(script, *args, cwd=cwd)
        self.assertEqual(out.returncode, 0, out.stderr)
        return out.stdout

    def fails(self, script, *args, cwd=None, says=""):
        """Bad input must stop with a plain message, never a traceback or a wrong answer."""
        out = call(script, *args, cwd=cwd)
        self.assertNotEqual(out.returncode, 0, out.stdout)
        self.assertNotIn("Traceback", out.stderr)
        self.assertIn(says.lower(), out.stderr.lower())

    def file(self, name, text):
        path = os.path.join(self.folder, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = temporary.name


class Statistics(unittest.TestCase):
    def test_against_scipy_and_statsmodels(self):
        self.assertAlmostEqual(g.chi2_p(7.3, 3), 0.06292623645904312, 12)
        self.assertAlmostEqual(g.chi2_p(48, 20), 0.00042539677237727523, 12)
        for found, expected in zip(g.poisson_range(12, 0.9), (6.924212513585112, 19.442569329915028)):
            self.assertAlmostEqual(found, expected, 9)
        for found, expected in zip(g.difference_range(68, 1512, 44, 1480, 0.95), (0.0015986580606385456, 0.029104065509671755)):
            self.assertAlmostEqual(found, expected, 12)
        self.assertAlmostEqual(g.compare_rates(68, 1512, 44, 1480), 0.028076154597901054, 12)
        self.assertAlmostEqual(g.rate_change_p(54, 3000, 31, 3500), 0.0014944122774270797, 9)
        self.assertAlmostEqual(g.fisher_p(3, 100, 9, 100), 0.13376254234859514, 10)

    def test_sample_size_and_smallest_lift_agree(self):
        people = g.sample_size(0.03, 0.10, 0.05, 0.80)
        self.assertAlmostEqual(people, 53211, delta=2)
        self.assertAlmostEqual(g.smallest_lift(0.03, people, 0.05, 0.80), 0.10, 3)


class PlantedProblems(Case):
    """Each sample file has a known problem. The matching skill must find it."""

    def test_measure(self):
        self.assertIn("TOO EARLY", self.ok("measure", "read", "examples/b2b/demo-page-test.csv", "--planned", 7000, "--days", 9))
        out = self.ok("measure", "read", "examples/b2c/checkout-test.csv", "--days", 21)
        self.assertIn("FAILED", out.upper())
        out = self.ok("measure", "trust", "examples/b2c/platform-claims.csv", "examples/b2c/store-orders.csv")
        self.assertIn("Paid social claims per dollar changed", out)
        self.assertIn("identical numbers", out)
        self.assertNotIn("Brand search claims per dollar changed", out)
        self.assertIn("IT WORKS", self.ok("measure", "market-read", "examples/b2c/market-test.csv", "--max-cost", 20))
        self.assertIn("Too small", self.ok("measure", "plan", "--rate", .03, "--weekly", 4000, "--lift", .1))

    def test_decide(self):
        out = self.ok("funnel", "read", "examples/b2c/funnel.csv", "--margin", .6)
        self.assertIn("MIX, NOT PERFORMANCE", out)
        self.assertIn("1. Search: Checkout to Orders", out)
        self.assertIn("A different mix of segments: -", out)
        out = self.ok("funnel", "read", "examples/b2b/funnel.csv", "--margin", .8, "--period-end", "2026-11-30", "--as-of", "2026-12-18")
        self.assertIn("1. Inbound: Qualified to Demos", out)

    def test_pace(self):
        out = self.ok("pace", "examples/b2b/spend.csv", "examples/b2b/plan.csv", "--start", "2026-12-01", "--end", "2026-12-31")
        self.assertRegex(out, r"LinkedIn Ads.*ACT, over")
        out = self.ok("pace", "examples/b2c/spend.csv", "examples/b2c/plan.csv", "--start", "2026-10-01", "--end", "2026-10-31")
        self.assertIn("Brand search: HOLD. At its ceiling", out)
        self.assertIn("Video: PROTECT", out)

    def test_paid_media(self):
        out = self.ok("media", "split", "examples/b2b/channels.csv", "--budget", 18000)
        self.assertIn("LEAVE OUT: expected cost is over the limit", out)

    def test_seo(self):
        out = self.ok("seo", "read", "examples/b2b/search.csv", "--brand", "example freight,examplefreight",
                      "--values", "examples/b2b/page-values.csv")
        self.assertIn('1. CLIMB  "freight audit software"', out)
        self.assertIn('SNIPPET  "tms integration"', out)
        self.assertIn('"freight billing software": /freight-audit', out)
        self.assertIn("MAIN CAUSE: people saw these results less often", self.ok("seo", "compare", "examples/b2c/search.csv", "--brand", "example skin"))

    def test_geo(self):
        out = self.ok("ai_visibility", "robots", "examples/b2b/robots.txt")
        self.assertRegex(out, r"OAI-SearchBot +BLOCKED")
        self.assertRegex(out, r"Googlebot +allowed")
        out = self.ok("ai_visibility", "read", "examples/b2b/ai-answers.csv")
        self.assertIn("already name you", out)
        self.assertIn("Could be chance", out)

    def test_cro(self):
        out = self.ok("cro", "pages", "examples/b2c/pages.csv", "--weeks", 8, "--value", 34)
        self.assertRegex(out, r"LIKELY BROKEN[^\n]*\n  /sun on mobile")
        self.assertIn("Do not chase", out)
        self.assertIn("Start with: Phone", self.ok("cro", "form", "examples/b2b/demo-form.csv"))

    def test_limit_with_sales_time(self):
        """Worked by hand: 155.80 a month for 9 months at 4% churn is 1,197.6. Times 15%, less 95, is 84.64."""
        base = ("media", "limit", "--monthly", 190, "--margin", .82, "--payback", 9, "--churn", .04, "--lead-cost", 95)
        google = self.ok(*base, "--close-rate", .15, "--current", 160)
        self.assertIn("84.64 per lead is left", google)
        self.assertIn("TOO DEAR", google)
        self.assertIn("about 15 months", google)
        linkedin = self.ok(*base, "--close-rate", .06, "--current", 170)
        self.assertIn("VERDICT: STOP.", linkedin)
        self.assertIn("never earned back", linkedin)

    def test_pace_daily_amounts(self):
        """100 a day for 10 days leaves 2,000 over 20 days, so 100 a day. Two missing days change it to 90."""
        rows = [f"2027-06-{d:02d},Ads,100" for d in range(1, 11)]
        plan = self.file("p.csv", "channel,budget\nAds,3000\n")
        span = ("--start", "2027-06-01", "--end", "2027-06-30")
        whole = self.ok("pace", self.file("s.csv", "date,channel,spend\n" + "\n".join(rows) + "\n"), plan, *span)
        self.assertRegex(whole, r"Ads +100\.00? +100\.00? +1,300|Ads +100 +100 +1,300")
        del rows[3:5]
        gap = self.ok("pace", self.file("s2.csv", "date,channel,spend\n" + "\n".join(rows) + "\n"), plan, *span)
        self.assertRegex(gap, r"Set 100(\.00)? instead")

    def test_pace_event_and_dearest_campaign(self):
        """900 left over 8 normal days and 2 days at 3 times: 900 / 14 = 64.29, and 192.86 on event days."""
        rows = [f"2027-06-{d:02d},Ads,{c},{s},{w}" for d in range(1, 21) for c, s, w in (("Good", 60, 6), ("Bad", 45, 1))]
        spend = self.file("s.csv", "date,channel,campaign,spend,conversions\n" + "\n".join(rows) + "\n")
        plan = self.file("p.csv", "channel,budget,max_cost\nAds,3000,20\n")
        out = self.ok("pace", spend, plan, "--start", "2027-06-01", "--end", "2027-06-30", "--event", "2027-06-25:2027-06-26:3")
        self.assertRegex(out, r"Ads +105 +64\.29 +193")
        self.assertIn("OVER THE LIMIT", out)
        plan = self.file("p2.csv", "channel,budget,max_cost\nAds,2700,20\n")
        out = self.ok("pace", spend, plan, "--start", "2027-06-01", "--end", "2027-06-30")
        self.assertIn("dearest campaign, Bad, would land it at about 2,700", out)

    def test_pace_forgets_one_odd_weekend(self):
        """100 a day, with one weekend at 200. The forecast stays at 100 a day, so 1,900 and on track."""
        rows = [f"2027-04-{d:02d},Ads,{200 if d in (10, 11) else 100},5" for d in range(1, 18)]
        rows = [f"2027-03-{d:02d},Ads,100,5" for d in range(11, 32)] + rows
        spend = self.file("s.csv", "date,channel,spend,conversions\n" + "\n".join(rows) + "\n")
        plan = self.file("p.csv", "channel,budget,max_cost\nAds,3200,30\n")
        out = self.ok("pace", spend, plan, "--start", "2027-04-01", "--end", "2027-04-30")
        self.assertIn("ODD DAYS", out)
        self.assertIn("On track. Leave it as it is", out)

    def test_pace_flags_a_rising_cost(self):
        rows = [f"2027-05-{d:02d},Ads,Main,100,{5 if d < 15 else 2}" for d in range(1, 29)]
        spend = self.file("s.csv", "date,channel,campaign,spend,conversions\n" + "\n".join(rows + ["2027-05-28,Ads,Side,1,1"]) + "\n")
        plan = self.file("p.csv", "channel,budget,max_cost\nAds,3100,60\n")
        out = self.ok("pace", spend, plan, "--start", "2027-05-01", "--end", "2027-05-31")
        self.assertIn("went from 20.00 to 50.00 in the last 14 days counted. That is more than chance", out)

    def test_plan_profit(self):
        """74 x 319.6 less 14,000 is 9,650. Another 1,000 at 189.19 each brings 5.29 x 319.6 less 1,000, so 10,340."""
        path = self.file("p.csv", "channel,spend,won,worth,plan,target\nShopping,14000,74,319.6,15000,240\nNew,0,0,319.6,6000,240\n")
        out = self.ok("media", "check", path)
        self.assertRegex(out, r"Shopping .*9,650 +10,340")
        self.assertRegex(out, r"New .*-6,000")
        self.assertIn("LOWER total profit", out)

    def test_raise(self):
        """1,500 more at 37.70 needs 39.8 more customers, and 5,500 / 187.8 is 29.29."""
        out = self.ok("media", "step", "--spend", 4000, "--won", 148, "--to", 5500, "--max-cost", 37.7)
        self.assertIn("at least 39.8 more", out)
        self.assertIn("above 29.29", out)

    def test_email(self):
        out = self.ok("email_check", "examples/b2c/email.csv", "--margin", .6, "--subscriber-value", 8)
        self.assertRegex(out, r"LOSES MONEY[^:]*:\n(  - .*\n)*?  - Weekend sale \(lapsed\)")
        self.assertIn("Best open rate: You will not believe this", out)

    def test_copy(self):
        out = self.ok("copy_check", "claims", "examples/b2c/draft.md", "--facts", "examples/b2c/facts.csv", "--today", "2026-12-22")
        self.assertIn("no proof on file for 47%", out)
        self.assertIn("no proof on file for 4.8", out)
        out = self.ok("copy_check", "claims", "examples/b2b/draft.md", "--facts", "examples/b2b/facts.csv", "--today", "2026-12-22")
        self.assertIn("the proof expired", out)

    def test_research(self):
        out = self.ok("quotes", "examples/b2b/quotes.csv", "--sources", "examples/b2b/sources", "--angles", "examples/b2b/angles.csv")
        self.assertIn("14 of 15 found word for word", out)
        self.assertIn("It takes us 11 days", out)
        self.assertIn("LOUD VOICE: 4 of 4 quotes come from P07", out)
        self.assertRegex(out, r"READY[^\n]*\n    - idea001 Get back")
        self.assertRegex(out, r"NEEDS PROOF[^\n]*\n    - Close the month")
        self.assertRegex(out, r"TOO FEW PEOPLE[^\n]*\n    - Send a dispute once")

    def test_ideas(self):
        """9,000 over 7 is 1,286 and 6,000 over 16 is 375. 16 x 9,000 x 0.7 less 6,000 is 94,800."""
        out = self.ok("ideas", "examples/b2b/idea-spend.csv", "examples/b2b/idea-customers.csv", "--margin", .7)
        self.assertRegex(out, r"idea002 +6,000 +60 +16 +375 .*94,800")
        self.assertRegex(out, r"idea001 +9,000 +120 +7 +1,286 ")
        self.assertIn("idea002 against idea003: could be chance", out)
        self.assertIn("idea002 against idea001: a real gap", out)
        self.assertIn("SPEND WITHOUT AN ID: 1,200, 7%", out)
        self.assertIn("4 of 29 customers have no ID", out)

    def test_social(self):
        out = self.ok("social_check", "examples/b2b/social-posts.csv")
        self.assertIn("customer result: DO MORE", out)
        self.assertIn("event: NOT ENOUGH POSTS", out)
        self.assertIn("56% of all impressions", out)

    def test_referrals(self):
        out = self.ok("referrals", "read", "examples/b2b/referral-months.csv", "--launch", "2026-07-01")
        self.assertIn("Everyone else fell", out)
        self.assertNotIn("IT PROBABLY ADDS", out)
        out = self.ok("referrals", "abuse", "examples/b2c/referral-orders.csv")
        self.assertIn("4 of 10 orders", out)


class Research(Case):
    HEAD = "quote,file,person,kind,theme\n"

    def quotes(self, rows, source, *more):
        folder = os.path.join(self.folder, "s")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "a.txt"), "w", encoding="utf-8") as handle:
            handle.write(source)
        return self.file("q.csv", self.HEAD + rows), "--sources", folder, *more

    def test_only_layout_may_differ(self):
        source = "It\u2019s slow\nand the   price went up."
        self.assertIn("1 of 1 found", self.ok("quotes", *self.quotes("It's slow and the price went up,a.txt,P1,call,x\n", source)))
        for words in ("It's slow and the prices went up", "It's slow... went up", "low and the price", "it's slow"):
            self.assertIn("0 of 1 found", self.ok("quotes", *self.quotes(f"{words},a.txt,P1,call,x\n", source)), words)

    def test_repeats_and_contact_details(self):
        out = self.ok("quotes", *self.quotes("call me,a.txt,P1,call,x\ncall me,a.txt,P2,call,x\ncall me at a@b.co,a.txt,P1,call,x\n", "call me at a@b.co"))
        self.assertIn("same quote as", out)
        self.assertIn("PRIVATE DETAILS", out)
        self.assertIn("x: 1 person", out)

    def test_bad_input(self):
        self.fails("quotes", *self.quotes("a,../q.csv,P1,call,x\n", "a"), says="outside the sources folder")
        self.fails("quotes", *self.quotes("a,a.pdf,P1,call,x\n", "a"), says="not a text file")
        self.fails("quotes", *self.quotes("a,a.txt,,call,x\n", "a"), says="person is empty")
        angles = self.file("angles.csv", "idea,theme,angle,proof,proof_source,offer\nidea001,x,a,,,\nidea001,x,b,,,\n")
        self.fails("quotes", *self.quotes("a,a.txt,P1,call,x\n", "a"), "--angles", angles, says="already used")

    def test_ids(self):
        people = self.file("c.csv", "idea,customer\nidea001,yes\nIDEA001,no\nidea1,no\nidea002,yes\n")
        spend = self.file("s.csv", "ad,spend\nA | IDEA001,10\nB | idea01,5\n")
        out = self.ok("ideas", spend, people)
        self.assertRegex(out, r"idea001 +10\.00 +2 +1 ")
        self.assertIn("NOT READ AS AN ID: idea01, idea1.", out)
        self.assertIn("No spend found for: idea002", out)
        self.fails("ideas", self.file("t.csv", "ad,spend\nidea001 idea002,10\n"), people, says="cannot be split")
        self.fails("ideas", spend, people, "--margin", .5, says="revenue column")


class BadInput(Case):
    def test_plain_errors(self):
        self.fails("measure", "read", self.file("a.csv", "version,people\nA,10\n"), says="missing columns")
        self.fails("measure", "read", self.file("b.csv", "version,people,conversions\nA,10,20\nB,10,2\n"))
        self.fails("funnel", "read", self.file("c.csv", ""), says="missing columns")
        self.fails("pace", "missing.csv", "missing.csv", "--start", "2027-01-01", "--end", "2027-01-31", says="cannot read")
        self.fails("seo", "read", self.file("d.csv", "query,page,clicks,impressions,position\na,/,x,10,1\n"), says="not a number")
        self.fails("ai_visibility", "read", self.file("e.csv", "engine,question,mentioned,cited\nX,q,maybe,no\n"))
        self.fails("cro", "form", self.file("f.csv", "field,reached,completed\nEmail,10,20\n"))
        self.fails("email_check", self.file("h.csv", "name,kind\nA,flow\n"), says="missing columns")
        self.fails("copy_check", "claims", os.path.join(self.folder, "none.md"), says="cannot read")
        self.fails("social_check", self.file("i.csv", "date,platform,topic,impressions,engagements,clicks\n2027-01-01,x,a,1,1,1\n"), says="at least 10")
        self.fails("referrals", "read", self.file("j.csv", "month,new_customers,referred\n2027-01-01,5,9\n"), "--launch", "2027-01-01")

    def test_settings(self):
        self.file("growth-settings.json", json.dumps({"max_weeks": 40}))
        self.assertNotIn("Too small", self.ok("measure", "plan", "--rate", .03, "--weekly", 4000, "--lift", .1, cwd=self.folder))
        self.file("growth-settings.json", json.dumps({"max_week": 40}))
        self.fails("measure", "plan", "--rate", .03, "--weekly", 4000, "--lift", .1, cwd=self.folder, says="unknown settings")


class Convert(Case):
    BASE = ("--date", "Day", "--spend", "Cost", "--channel", "Google Ads")

    def test_export_with_title_and_total(self):
        path = self.file("g.csv", 'Report\nDay,Campaign,Cost,Conversions\n2027-01-01,Search | Exact | Brand | US,"1,234.50",10\n'
                         '2027-01-01,PMax | Feed | Shoes | US,500,--\nTotal,,"1,734.50",10\n')
        out = os.path.join(self.folder, "spend.csv")
        self.ok("convert", path, *self.BASE, "--campaign", "Campaign", "--conversions", "Conversions", "--out", out)
        with open(out) as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(sum(float(r["spend"]) for r in rows), 1734.5)
        self.assertEqual({r["segment"] for r in rows}, {"Brand", "Shoes"})
        self.fails("convert", path, *self.BASE, "--campaign", "Campaign", "--out", out, "--append", says="count the spend twice")

    def test_channel_column_and_copied_rows(self):
        path = self.file("c.csv", "Day,Where,Cost\n2027-01-01,Meta,10\n2027-01-01,TikTok,5\n2027-01-01,Meta,10\n")
        out = os.path.join(self.folder, "s.csv")
        said = self.ok("convert", path, "--date", "Day", "--spend", "Cost", "--channel-column", "Where", "--out", out)
        self.assertIn("Left out 1 rows", said)
        with open(out) as handle:
            self.assertEqual({r["channel"]: float(r["spend"]) for r in csv.DictReader(handle)}, {"Meta": 10, "TikTok": 5})

    def test_unclear_dates_and_currencies_stop(self):
        path = self.file("d.csv", "Day,Cost\n03/04/2027,5\n")
        out = os.path.join(self.folder, "s.csv")
        self.fails("convert", path, *self.BASE, "--out", out, says="month first or day first")
        self.ok("convert", path, *self.BASE, "--date-order", "dmy", "--out", out)
        with open(out) as handle:
            self.assertIn("2027-04-03", handle.read())
        path = self.file("m.csv", "Day,Cost,Cur\n2027-01-01,5,USD\n2027-01-02,5,EUR\n")
        self.fails("convert", path, *self.BASE, "--currency", "Cur", "--out", out + "2", says="more than one currency")


class Onboarding(Case):
    STEPS = ("--steps", "a,b", "--as-of", "2026-12-08")

    def test_sample(self):
        out = self.ok("onboarding", "examples/b2b/signups.csv", "--steps", "connected_carrier,first_audit,invited_finance",
                      "--as-of", "2026-12-08")
        self.assertIn("BIGGEST LOSS: connected_carrier. 285 of 788", out)
        self.assertIn("CHANGED: connected_carrier, from about 2026-09. 74% before, 47% since", out)
        self.assertEqual(out.count("CHANGED:"), 1)
        self.assertIn("STRONGEST SIGN: first_audit", out)

    def test_time_is_fair(self):
        """A step done late does not count, a recent signup is left out, and an early leaver is not compared."""
        path = self.file("s.csv", "id,signed_up,a,b,left\n1,2026-09-01,2026-09-02,2026-09-30,\n2,2026-09-01,2026-09-01,2026-09-03,2027-01-01\n"
                         "3,2026-09-01,,,2026-09-04\n4,2026-12-01,2026-12-01,2026-12-01,\n")
        out = self.ok("onboarding", path, *self.STEPS)
        self.assertIn("4 signups. 3 have had their full 14 days, 1 are too recent", out)
        self.assertIn("LATE: 1 do b after day 14", out)
        self.assertIn("67% of 3 ", out)
        self.assertIn("1 left in the first 14 days", out)

    def test_bad_files(self):
        head = "id,signed_up,a,b\n"
        self.fails("onboarding", self.file("a.csv", head + "1,2026-09-02,2026-09-01,\n"), *self.STEPS, says="before signed_up")
        self.fails("onboarding", self.file("b.csv", head + "1,2026-09-02,,\n1,2026-09-02,,\n"), *self.STEPS, says="already on")
        self.fails("onboarding", self.file("c.csv", head + "1,2026-12-07,,\n"), *self.STEPS, says="14 days old")


class Retention(Case):
    def test_survival_against_lifelines(self):
        sys.path.insert(0, os.path.join(ROOT, "skills/growth-retention/scripts"))
        import retention
        rows, _, _ = retention.load_subs(os.path.join(ROOT, "examples/b2b/customers.csv"), "plan", g.day("2026-12-08", ""))
        share, limits, _ = retention.survival(rows, 365)
        self.assertAlmostEqual(share, 0.606942508853333, 10)
        self.assertAlmostEqual(limits[0], 0.5673968141094955, 6)
        self.assertAlmostEqual(limits[1], 0.6440645343583171, 6)
        starter, team = ([r for r in rows if r["group"] == name] for name in ("Starter", "Team"))
        self.assertAlmostEqual(retention.logrank_p(starter, team), 7.301434876790536e-05, 10)

    def test_samples(self):
        out = self.ok("retention", "subs", "examples/b2b/customers.csv", "--as-of", "2026-12-08", "--margin", 0.7, "--by", "plan")
        for text in ("7 joined and left inside one month", "ONE CUSTOMER is 24%", "charge failed: 34 (36%)", "FASTEST LOSS: month 1.",
                     "different from the rest"):
            self.assertIn(text, out)
        self.assertRegex(out, r"2026-10 +373 +13 +3.5% +9,780 +8.6%")
        out = self.ok("retention", "orders", "examples/b2c/orders.csv", "--as-of", "2026-12-08", "--by", "product")
        self.assertIn("502 customers are too new", out)
        self.assertRegex(out, r"Cleanser +40% of 371")
        self.assertRegex(out, r"Sunscreen +24% of 490")

    def test_offer(self):
        base = ("offer", "--monthly", 120, "--margin", 0.7, "--discount", 0.5, "--months", 3)
        self.assertIn("breaks even if 36%", self.ok("retention", *base, "--stay", 6, "--extra", 0.4))
        self.assertIn("VERDICT: LOSES MONEY.", self.ok("retention", *base, "--stay", 6, "--extra", 0.2))
        self.assertIn("even on people it really saves", self.ok("retention", *base[:6], 0.9, *base[7:], "--stay", 3))
        self.fails("retention", *base, "--stay", 2, says="cannot be shorter")

    def test_bad_files_and_future_ends(self):
        head = "id,started,ended,monthly,reason\n"
        when = ("--as-of", "2026-12-08")
        self.fails("retention", "subs", self.file("a.csv", head + "1,2026-05-02,2026-05-01,5,\n"), *when, says="ended before")
        self.fails("retention", "subs", self.file("b.csv", head + "1,2026-05-02,,5,angry\n"), *when, says="payment, cancel")
        out = self.ok("retention", "subs", self.file("c.csv", head + "1,2026-05-02,2027-01-31,5,\n2,2026-05-02,,5,\n"), *when)
        self.assertIn("1 have an end date in the future", out)
        self.assertIn("2 customers, 2 still here", out)
        path = self.file("d.csv", "customer,date,amount\n1,2026-05-01,5\n1,2026-05-01,6\n2,2026-05-01,5\n2,2026-05-20,5\n")
        out = self.ok("retention", "orders", path, *when)
        self.assertIn("1 orders on the same day", out)
        self.assertIn("50% of 2", out)


class Outbound(Case):
    MONEY = ("--hour-cost", 45, "--value", 9000, "--margin", 0.7, "--close", 0.2)

    def test_plan(self):
        out = self.ok("outbound", "plan", "--meetings", 12, "--rate", 0.015, "--accounts", 900, *self.MONEY)
        for text in ("800 new people", "2.2 months. Too fast", "500 for each meeting", "contact 200 people", "breaks even at 0.60%"):
            self.assertIn(text, out)
        self.assertIn("DOES NOT COVER", self.ok("outbound", "plan", "--meetings", 12, "--rate", 0.004, *self.MONEY))
        self.fails("outbound", "plan", "--meetings", 12, "--rate", 1.5, says="between 0 and 1")

    def test_results(self):
        out = self.ok("outbound", "read", "examples/b2b/outbound.csv", *self.MONEY)
        for text in ("clearly brings more meetings than: Quick question subject, Bought list", "TOO CLOSE TO CALL against New logistics director: Carrier",
                     "MOST REPLIES IS NOT MOST MEETINGS: Quick question", "STOP Bought list, food industry: 8.5% bounced", "0.35% pressed spam"):
            self.assertIn(text, out)
        path = self.file("r.csv", "name,contacted,replies,positive,meetings\nA,10,2,3,1\n")
        self.fails("outbound", "read", path, says="more positive replies")

    def test_list(self):
        out_path = os.path.join(self.folder, "ready.csv")
        out = self.ok("outbound", "list", "examples/b2b/contacts.csv", "--stop", "examples/b2b/stop.csv",
                      "--customers", "examples/b2b/customer-domains.csv", "--out", out_path)
        self.assertIn("38 ready for a person to read, 16 on hold, 6 to remove", out)
        with open(out_path) as handle:
            ready = list(csv.DictReader(handle))
        self.assertEqual(len(ready), 38)
        self.assertFalse({"K-007"} & {r["id"] for r in ready})
        self.assertFalse({"company12.example", "company09.example"} & {r["domain"] for r in ready})

    def test_list_details(self):
        head = "id,domain,country,reason,source\n"
        path = self.file("l.csv", head + "1,https://www.Acme.example/about,us,Moved,Website\n2,beta.example,CA,Moved,Website\n3,c.example,UK,Moved,Website\n")
        out = self.ok("outbound", "list", path, "--stop", self.file("s.csv", "domain\nacme.example\n"))
        self.assertIn("1 asked not to be contacted", out)
        self.assertIn("Canada", out)
        self.assertIn("GB 1", out)
        self.assertIn("NO STOP LIST", self.ok("outbound", "list", path))
        self.fails("outbound", "list", self.file("p.csv", head + "ana@x.example,x.example,US,Moved,Website\n"), says="not an email address")


class Log(Case):
    def add(self, risk, change="Shorten checkout form"):
        return self.ok("growth_log", "--today", "2027-01-01", "add", "--area", "checkout", "--change", change, "--metric", "orders",
                       "--baseline", "5%", "--target", "6%", "--stop-rule", "orders fall 10%", "--decision-date", "2027-02-01",
                       "--owner", "Ana", "--risk", risk, "--evidence", 2, cwd=self.folder)

    def test_life_of_an_entry(self):
        self.add(2)
        self.assertIn("needs", self.add(3, "=SUM(A1)").lower() + " needs")
        self.fails("growth_log", "close", "G-002", "--outcome", "won", "--result", "x", "--learning", "y", cwd=self.folder, says="never approved")
        self.ok("growth_log", "approve", "G-002", "--by", "Sam", cwd=self.folder)
        self.assertIn("OVERDUE", self.ok("growth_log", "--today", "2027-02-05", "due", cwd=self.folder))
        self.assertIn("G-001", self.ok("growth_log", "check", "shorter checkout forms", cwd=self.folder))
        with open(os.path.join(self.folder, "growth-log.csv")) as handle:
            text = handle.read()
        self.assertIn("'=SUM", text, "a spreadsheet must not run a logged cell as a formula")


class Package(unittest.TestCase):
    def test_shared_files_match(self):
        for folder in glob.glob(os.path.join(ROOT, "skills/growth-*/")):
            for name, place in (("growth_common.py", "scripts"), ("growth_log.py", "scripts"),
                                ("facts.md", "references"), ("evidence-and-risk.md", "references")):
                self.assertTrue(filecmp.cmp(os.path.join(ROOT, "shared", name), os.path.join(folder, place, name), False),
                                f"{folder}{place}/{name} is out of date. Run ./sync-shared.sh")

    def test_campaign_id_page(self):
        text = Path(ROOT, "shared/campaign-id.md").read_text(encoding="utf-8")
        for name in ("growth-research", "growth-measure"):
            self.assertEqual(Path(ROOT, "skills", name, "references/campaign-id.md").read_text(encoding="utf-8"), text, name)

    def test_skills_are_complete(self):
        found = glob.glob(os.path.join(ROOT, "skills/*/SKILL.md"))
        self.assertEqual(len(found), 16)
        for path in found:
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            name = os.path.basename(os.path.dirname(path))
            self.assertTrue(text.startswith(f"---\nname: {name}\ndescription: "), path)
            self.assertRegex(text.split("\n")[2], r'^description: "[^"]+"$', f"{path}: quote the description, or a colon in it breaks the header")
            for script in re.findall(r"SKILL/scripts/(\w+\.py)", text):
                self.assertTrue(os.path.exists(os.path.join(os.path.dirname(path), "scripts", script)), f"{path}: {script}")
            if name == "business-setup":
                continue
            for part in ("## Log the decision", "## B2B and B2C", "## Limits"):
                self.assertIn(part, text, path)

    def test_gemini_and_copilot_zips(self):
        """Both apps want SKILL.md at the top level of the ZIP."""
        import zipfile
        root = Path(ROOT)
        for skill in root.glob("skills/*/SKILL.md"):
            self.assertLess(len(skill.read_text(encoding="utf-8")), 20000, skill)
            with zipfile.ZipFile(root / "downloads/gemini-copilot" / f"{skill.parent.name}.zip") as archive:
                self.assertEqual(archive.read("SKILL.md"), skill.read_bytes())

    def test_business_file(self):
        """Every skill reads the business file with the same words, and only the setup skill writes it."""
        lines = set()
        for path in Path(ROOT).glob("skills/*/SKILL.md"):
            text = path.read_text(encoding="utf-8")
            if path.parent.name == "business-setup":
                self.assertEqual([p.name for p in path.parent.iterdir()], ["SKILL.md"])
                continue
            found = [line for line in text.split("\n") if "about-business.md" in line]
            self.assertEqual(len(found), 1, path)
            self.assertLess(text.index(found[0]), text.index("\n## "), path)
            lines.add(found[0])
        self.assertEqual(len(lines), 1)

    def test_downloads_are_up_to_date_and_work(self):
        """Each ZIP must match the skills, open to one folder, and hold a calculator that runs from somewhere else."""
        run = subprocess.run([sys.executable, os.path.join(ROOT, "build-zips.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        zips = glob.glob(os.path.join(ROOT, "downloads/*.zip"))
        self.assertEqual(len(zips), 18)
        for path in zips:
            with tempfile.TemporaryDirectory() as away, zipfile.ZipFile(path) as archive:
                self.assertEqual({n.split("/")[0] for n in archive.namelist()}, {os.path.basename(path)[:-4]})
                archive.extractall(away)
                for script in glob.glob(os.path.join(away, "**/scripts/*.py"), recursive=True):
                    if not script.endswith("growth_common.py"):
                        done = subprocess.run([sys.executable, script, "-h"], capture_output=True, text=True, cwd=away)
                        self.assertEqual(done.returncode, 0, script + done.stderr)

    def test_links_in_pages_work(self):
        def anchors(path):
            with open(path, encoding="utf-8") as handle:
                heads = re.findall(r"^#+ (.+)$", handle.read(), re.M)
            return {re.sub(r"[^\w\- ]", "", h.lower()).strip().replace(" ", "-") for h in heads}
        for path in [os.path.join(ROOT, "README.md"), os.path.join(ROOT, "examples/README.md"), *glob.glob(os.path.join(ROOT, "docs/*.md"))]:
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            for link in re.findall(r'\]\(([^)\s]+)\)|href="([^"]+)"', text):
                link = link[0] or link[1]
                if link.startswith("http"):
                    continue
                name, _, anchor = link.partition("#")
                target = os.path.normpath(os.path.join(os.path.dirname(path), name)) if name else path
                self.assertTrue(os.path.exists(target), f"{path}: {link}")
                if anchor:
                    self.assertIn(anchor, anchors(target), f"{path}: {link}")


if __name__ == "__main__":
    unittest.main()
