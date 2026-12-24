# Shared formats

Four small formats connect the skills. [google-ads-toolkit](https://github.com/mwinyitopping/google-ads-toolkit) already names campaigns the same way. A toolkit for another ad platform only needs to follow this page to work with Measure, Decide and Pace.

Nothing here is required by a platform. These are house formats.

There is also one page about the business, `about-business.md`. The [setup skill](../skills/business-setup/SKILL.md) holds its format.

## 1. Campaign names

```
Type | Mode | Segment | Market
```

- One separator: space, pipe, space.
- **Segment** and **Market** use the same values on every platform. That is what lets you compare `NonBrand-Footwear` in `US` across all of them.
- **Type** and **Mode** belong to the platform. Each platform toolkit keeps its own list.
- The platform itself is not in the name. It has its own column in the spend file.
- The name goes on the level where the platform sets and judges the budget. In Google Ads that is the campaign. In Meta Ads, with a campaign budget, it is also the campaign. Where budgets sit one level lower, such as an ad set, name that level and put it in the `campaign` column.

| Part | Shared by all platforms | Examples |
|-|-|-|
| Type | No | `Search`, `PMax`, `DemandGen` |
| Mode | No | `Exact`, `AIMax`, `Feed` |
| Segment | Yes | `Brand`, `NonBrand`, `Competitor`, `Prospecting`, `Retargeting`, or a product line. Join two with a hyphen: `NonBrand-Footwear` |
| Market | Yes | ISO country code (`US`, `GB`), a city or region (`Toronto`), or `MultiMarket` |

Tests add three parts: `Base name | TEST | Variable | YYYYMM`. Agencies that report several clients together put a client code first. The converter reads names without a client code, so remove the code from the export or use `--channel`.

Never put budgets or targets in a name. They go stale.

## 2. The spend file

One row per campaign per day, or one row per channel per day. "Campaign" here means whichever level carries the shared name.

| Column | Needed | Meaning |
|-|-|-|
| `date` | Yes | `2027-01-31` |
| `channel` | Yes | The name your budget plan uses, such as `Google Ads` or `Brand search` |
| `spend` | Yes | In one currency. Include days with zero |
| `platform` | No | Where it ran |
| `campaign` | No | The campaign name. With this column, several rows a day per channel are expected |
| `segment`, `market` | No | Read from the campaign name if it follows the format |
| `currency` | No | Three letter code. The converter stops if it finds two |
| `clicks`, `impressions` | No | |
| `conversions` | No | What the platform claims. Compare with your real numbers in Measure |
| `revenue` | No | |

`growth-pace/scripts/convert.py` makes this file from a CSV or tab separated export:

```
python3 convert.py export.csv --columns
python3 convert.py export.csv --date Day --spend Cost --conversions Conversions \
    --campaign Campaign --channel "Google Ads" --out spend.csv
```

Add the next platform with `--append`. It skips title and total rows, refuses to add the same day twice, and asks when a date could be read two ways.

## 3. The decision log

`growth-log.csv`, in the folder you work in. Every skill carries `scripts/growth_log.py`, and they all write to the same file. A platform toolkit can copy that script as it is.

| Column | Meaning |
|-|-|
| `id`, `logged` | Filled in for you |
| `kind` | `move`, `test` or `budget` |
| `status` | `needs approval`, `open` or `closed` |
| `area`, `segment` | Funnel step or channel, and who it covers |
| `change` | What will be different |
| `metric`, `baseline`, `target` | The one number that decides it |
| `stop_rule` | What makes you stop early |
| `decision_date`, `owner` | When you decide, and who does |
| `risk` | 0 to 4. At 3 or 4 it waits for a named person's approval |
| `evidence` | 1 to 5 |
| `approved_by`, `approved_on` | Who said yes |
| `closed_on`, `outcome`, `result`, `learning` | `won`, `lost`, `unclear` or `stopped`, and what you learned |

The levels are explained in [evidence-and-risk.md](../shared/evidence-and-risk.md).

## 4. Campaign IDs

One idea, one ID such as `idea014`, in the link, the ad name, the form and the CRM. The rules and the setup for each platform and form tool are in [campaign-id.md](../shared/campaign-id.md). It is the same file in every toolkit.

- The ID goes at the end of the ad, ad group or asset group name. Campaign names stay as they are in section 1.
- A lead without an ID is `unknown`.
- In the decision log, start `change` with the ID.
- `growth-measure/scripts/ideas.py` adds up spend and customers by ID.

## Adding your own skill

1. Make `skills/your-skill/SKILL.md` with a `name` and a `description` that says when to use it.
2. Run `./sync-shared.sh`. It copies the log, the calculator library, the scales and the dated facts into your skill.
3. Copy the line about `about-business.md` from another skill, so yours reads the business file too.
4. End your skill with a log step, so its decisions show up with the rest.
5. Add a sample file with a known problem in it, and a test that checks your skill finds it. See `tests/`.
