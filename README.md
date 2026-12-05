# World Happiness 2015–2019: Change, Movers and Associated Factors

A data science project for **CISC7204 (University of Macau)** by Karthik Babu Thelukuntla.

## Research question

How did national happiness scores change from 2015 to 2019, which countries changed the most, and how did the factors associated with happiness compare across years and regions?

## Dataset

| | |
|---|---|
| **Source** | World Happiness Report (Gallup World Poll data, published by the UN Sustainable Development Solutions Network) |
| **Distributed via** | Kaggle, [*World Happiness Report*](https://www.kaggle.com/datasets/unsdsn/world-happiness) (`unsdsn/world-happiness`, version updated 2019-11-27) |
| **License** | **CC0: Public Domain**, as listed on the Kaggle dataset page |
| **Files** | `data/2015.csv` … `data/2019.csv`, one file per report year |
| **Rows** | 2015 = 158, 2016 = 157, 2017 = 155, 2018 = 156, 2019 = 156 countries |

The CC0 license allows redistribution, so the five CSV files are included in `data/` unchanged. No personal data is involved: every row is a country-level aggregate.

**Score**: each country's average answer to the Cantril ladder question (0 = worst possible life, 10 = best possible life).
**Factor columns**: the WHR's *estimate of how much each factor contributes* to the score (GDP per capita, social support, healthy life expectancy, freedom, generosity, perceived corruption). They are model outputs, not independent measurements.

## Methods and tools

- **Python 3.12**, **pandas** (loading, cleaning, joining, aggregation) and **matplotlib** (charts). Versions are pinned in `requirements.txt`.
- All work is in one reproducible script, [`analysis.py`](analysis.py). It prints every number quoted below, saves the charts to [`images/`](images/) and saves the tables to [`results/`](results/).
- Analyses:
  1. **Global trend**: mean and median score per year on a *balanced panel* (only countries present in all five years).
  2. **Country change**: score in 2019 minus score in 2015, for countries present in both years. Top 10 improvers and decliners.
  3. **Factor associations**: Pearson correlation between each factor and the score, computed separately for each year.
  4. **Regions**: mean score per region in 2015 and 2019, plus mean factor contributions per region in 2019. Both use countries present in both years.

## Cleaning steps

All steps are in `analysis.py` (functions `load_year` and `main`).

1. **Row-count check.** Each file is asserted to have the expected number of rows (158/157/155/156/156).
2. **Column harmonisation.** The three naming schemes are mapped to one set of names:

   | Standard name | 2015 / 2016 | 2017 | 2018 / 2019 |
   |---|---|---|---|
   | `country` | Country | Country | Country or region |
   | `score` | Happiness Score | Happiness.Score | Score |
   | `gdp` | Economy (GDP per Capita) | Economy..GDP.per.Capita. | GDP per capita |
   | `social_support` | Family | Family | Social support |
   | `life_expectancy` | Health (Life Expectancy) | Health..Life.Expectancy. | Healthy life expectancy |
   | `freedom` | Freedom | Freedom | Freedom to make life choices |
   | `generosity` | Generosity | Generosity | Generosity |
   | `corruption` | Trust (Government Corruption) | Trust..Government.Corruption. | Perceptions of corruption |

   "Family" and "Social support" are the same measure under different names.
3. **Columns dropped.** Only the eight columns above (plus Region) are kept. Rank, standard error, confidence intervals, whiskers and Dystopia Residual are dropped because they are not common to all five years.
4. **Numeric parsing.** All score and factor columns are converted with `pd.to_numeric(errors="coerce")`. The text `N/A` in the 2018 corruption column (United Arab Emirates) becomes a missing value. It is the only missing value in the data. Correlations drop it pairwise, and no value is imputed.
5. **Country-name mapping.** Every country not present in all five years was listed and checked by hand. Variant spellings are mapped to one canonical name:

   | Variant in raw data | Year(s) | Canonical name |
   |---|---|---|
   | Taiwan Province of China | 2017 | Taiwan |
   | Hong Kong S.A.R., China | 2017 | Hong Kong |
   | Trinidad & Tobago | 2018, 2019 | Trinidad and Tobago |
   | North Cyprus | 2015–2017 | Northern Cyprus |
   | Macedonia | 2015–2018 | North Macedonia |
   | Somaliland region | 2015 | Somaliland Region |

   Whitespace is stripped, and the script asserts that each year has no duplicate country names after mapping.
6. **Region mapping.** Region exists only in 2015 and 2016. A lookup is built from 2016, with 2015 filling the gaps, and the script checks that no country has different regions in those two years. The lookup is then applied to 2017–2019 by country name. **One country is left unmapped: Gambia (2019 only).** It is labelled "Unmapped". Gambia appears only in 2019, so it is not part of any 2015-vs-2019 or all-years comparison.
7. **Matching countries for comparisons.** Each comparison uses only the countries present in the years being compared:
   - All five years: **146 of 164** distinct countries kept, **18 dropped** (Angola, Belize, Central African Republic, Comoros, Djibouti, Gambia, Laos, Lesotho, Mozambique, Namibia, Oman, Puerto Rico, Somalia, Somaliland Region, South Sudan, Sudan, Suriname, Swaziland).
   - 2015 vs 2019: **152** countries kept. **6 dropped** because they appear only in 2015 (Angola, Djibouti, Oman, Somaliland Region, Sudan, Suriname). **4 dropped** because they appear only in 2019 (Gambia, Namibia, Somalia, South Sudan).
   - Per-year correlations use every country in that year.

## Key findings

All numbers come from running `python analysis.py`. They are associations, not causes.

**1. Global happiness rose slightly, mostly after 2017.** On the 146-country balanced panel, the mean score was 5.418 (2015), 5.411 (2016), 5.422 (2017), 5.453 (2018) and 5.497 (2019), **+0.079 points** over the period. The median rose from 5.346 to 5.495.

![Global happiness score by year](images/global_score_by_year.png)

**2. Country changes were large and went in both directions.** Of the 152 countries compared, **80 improved and 72 declined**.
- Biggest improvers: **Benin +1.543** (3.340 → 4.883), Ivory Coast +1.289, Togo +1.246, Honduras +1.072, Burkina Faso +1.000. Six of the top 10 are in Sub-Saharan Africa.
- Biggest decliners: **Venezuela −2.103** (6.810 → 4.707), which fell about twice as far as the next country. Then Lesotho −1.096, Zambia −1.022, Zimbabwe −0.947, Haiti −0.921. Venezuela and Brazil (6.983 → 6.300, −0.683) are the only top-10 decliners with a 2015 score above 6.

![Top 10 improvers and decliners](images/top_changes_2015_2019.png)

**3. The same three factors were most strongly associated with happiness every year.** GDP per capita (r = 0.781 to 0.812), social support (0.739 to 0.777) and healthy life expectancy (0.724 to 0.782) had the strongest correlations with the score in all five years. Freedom was moderate (0.544 to 0.570) and perceived corruption weaker (0.386 to 0.429). **Generosity was the weakest, and its correlation fell from 0.180 in 2015 to 0.076 in 2019.**

![Correlation of factors with score by year](images/factor_correlation_by_year.png)

**4. Regions kept the same order, but moved in different directions.** Australia and New Zealand (7.268 in 2019) and North America (7.085) stayed highest, and Sub-Saharan Africa (4.315) stayed lowest. Central and Eastern Europe gained the most (**+0.229**, n = 29), followed by Western Europe (+0.153) and Sub-Saharan Africa (+0.145). Latin America and the Caribbean fell by −0.184 and North America by −0.188 (only 2 countries). In 2019, Sub-Saharan Africa had the lowest mean contributions from GDP (0.452), social support (0.921) and healthy life expectancy (0.412). Australia and New Zealand had the highest from social support (1.552) and life expectancy (1.031). Southeastern Asia had the second-highest mean generosity contribution (0.302, after Australia and New Zealand at 0.331) despite a mid-table score (5.274).

![Mean happiness score by region](images/region_score_2015_2019.png)

## Limitations

- **Association, not causation.** The factor columns are the WHR's *estimated contributions* to each country's score, produced by a regression model. They are not independent measurements, so their correlation with the score is partly built in. None of these results show that a factor *causes* higher happiness.
- **Factor scales change between report editions.** For example, the mean social-support contribution is 0.794 in 2016 but 1.189 in 2017. Comparing a factor's absolute level across years would be misleading, so this project compares factors *within* each year (correlations) and does not compare factor levels across years.
- **Uneven samples.** Some regions are very small (North America and Australia/New Zealand have 2 countries each), and 18 countries are missing from at least one year. These are mostly lower-scoring African countries, so the balanced panel slightly over-represents higher-scoring countries.
- **Region labels come from 2015/2016** and are assumed not to change. Gambia could not be assigned a region.
- Each score is an average from a survey sample (the Gallup World Poll), and each WHR edition averages several survey years. Small year-to-year changes may be within sampling error, and consecutive editions partly share the same underlying survey data, so they are not fully independent.

## Improvement after peer review

A classmate reviewed the project and could identify its purpose, main finding and limitation. Their suggestion was that the global trend chart made readers compare the numbers themselves to see how far the mean had moved. In response, I added a **grey dotted baseline at the 2015 mean (5.418)** to `images/global_score_by_year.png` (one `ax.axhline` call in `analysis.py`). The rise to 5.497 in 2019, and the small 2016 dip to 5.411 below the 2015 level, are now visible at a glance. No numbers or tables changed.

## How to run

Tested on macOS with Python 3.12.

1. **Get the code** (the data is included in `data/`):
   ```bash
   git clone https://github.com/karthikbabuthelukuntla/data-science-project.git
   cd data-science-project
   ```
2. **Create and activate a virtual environment, then install dependencies:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. **Data.** The five CSVs are already in `data/`. To download them again yourself, go to <https://www.kaggle.com/datasets/unsdsn/world-happiness>, click **Download** (a free Kaggle account is required), unzip, and put `2015.csv` … `2019.csv` in `data/`.
4. **Run the analysis:**
   ```bash
   python analysis.py
   ```
   The summary is printed to the terminal, and `images/` and `results/` are regenerated.

## Repository layout

```
data-science-project/
├── analysis.py          # full pipeline: load, clean, analyse, plot
├── requirements.txt     # pinned dependencies
├── data/                # raw CSVs, 2015–2019 (CC0)
├── images/              # 4 charts (PNG)
└── results/             # output tables (CSV), incl. cleaned combined data
```
