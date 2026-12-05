"""World Happiness Report 2015-2019: how did happiness change, and which
factors were associated with it?

Run from the project root:
    python analysis.py

Inputs : data/2015.csv ... data/2019.csv  (Kaggle: unsdsn/world-happiness)
Outputs: images/*.png charts, results/*.csv tables, and a printed summary.

The factor columns are the WHR's estimated *contributions* to each country's
score, not independent measurements. Every result here is an association,
not a causal effect.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # render to files, no display needed
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
IMAGES = ROOT / "images"
RESULTS = ROOT / "results"
YEARS = [2015, 2016, 2017, 2018, 2019]

# Expected row counts (verified against the raw files).
EXPECTED_ROWS = {2015: 158, 2016: 157, 2017: 155, 2018: 156, 2019: 156}

# ---------------------------------------------------------------------------
# 1. Column harmonisation: each year's raw name -> one standard name.
#    "Family" (2015-2017) is the same measure as "Social support" (2018-2019).
# ---------------------------------------------------------------------------
COLUMN_MAP = {
    # 2015 / 2016
    "Country": "country",
    "Region": "region",
    "Happiness Score": "score",
    "Economy (GDP per Capita)": "gdp",
    "Family": "social_support",
    "Health (Life Expectancy)": "life_expectancy",
    "Freedom": "freedom",
    "Trust (Government Corruption)": "corruption",
    "Generosity": "generosity",
    # 2017 (dotted names)
    "Happiness.Score": "score",
    "Economy..GDP.per.Capita.": "gdp",
    "Health..Life.Expectancy.": "life_expectancy",
    "Trust..Government.Corruption.": "corruption",
    # 2018 / 2019
    "Country or region": "country",
    "Score": "score",
    "GDP per capita": "gdp",
    "Social support": "social_support",
    "Healthy life expectancy": "life_expectancy",
    "Freedom to make life choices": "freedom",
    "Perceptions of corruption": "corruption",
}

FACTORS = ["gdp", "social_support", "life_expectancy", "freedom",
           "generosity", "corruption"]
FACTOR_LABELS = {
    "gdp": "GDP per capita",
    "social_support": "Social support",
    "life_expectancy": "Healthy life expectancy",
    "freedom": "Freedom",
    "generosity": "Generosity",
    "corruption": "Perceived corruption (trust)",
}
KEEP = ["country", "score"] + FACTORS

# ---------------------------------------------------------------------------
# 2. Country-name mapping: variant spelling -> one canonical name.
#    Found by listing every country that does not appear in all five years.
# ---------------------------------------------------------------------------
NAME_MAP = {
    "Taiwan Province of China": "Taiwan",                 # 2017
    "Hong Kong S.A.R., China": "Hong Kong",               # 2017
    "Trinidad & Tobago": "Trinidad and Tobago",           # 2018, 2019
    "North Cyprus": "Northern Cyprus",                    # 2015-2017
    "Macedonia": "North Macedonia",                       # 2015-2018
    "Somaliland region": "Somaliland Region",             # 2015 (case only)
}


def load_year(year: int) -> pd.DataFrame:
    """Read one year's CSV and return the standard columns."""
    raw = pd.read_csv(DATA / f"{year}.csv")
    assert len(raw) == EXPECTED_ROWS[year], (
        f"{year}: expected {EXPECTED_ROWS[year]} rows, got {len(raw)}")
    df = raw.rename(columns=COLUMN_MAP)
    missing = [c for c in KEEP if c not in df.columns]
    assert not missing, f"{year}: missing columns {missing}"

    cols = KEEP + (["region"] if "region" in df.columns else [])
    df = df[cols].copy()
    df["country"] = df["country"].str.strip().replace(NAME_MAP)
    # Parse numerically; the text "N/A" (2018, UAE corruption) becomes NaN.
    for c in ["score"] + FACTORS:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["year"] = year
    assert df["country"].is_unique, f"{year}: duplicate country names"
    return df


def main() -> None:
    IMAGES.mkdir(exist_ok=True)
    RESULTS.mkdir(exist_ok=True)

    frames = {y: load_year(y) for y in YEARS}
    print("=== Rows loaded per year ===")
    for y, df in frames.items():
        print(f"  {y}: {len(df)} countries")

    missing_values = {y: int(df[FACTORS].isna().sum().sum())
                      for y, df in frames.items()}
    print("\n=== Missing factor values after numeric parsing ===")
    for y, n in missing_values.items():
        if n:
            rows = frames[y][frames[y][FACTORS].isna().any(axis=1)]
            print(f"  {y}: {n} missing -> {', '.join(rows['country'])}")

    # -----------------------------------------------------------------------
    # 3. Region: only in 2015/2016. Build a lookup (2016 first, 2015 fills
    #    gaps) and map it onto every year by country name.
    # -----------------------------------------------------------------------
    region_lookup = (pd.concat([frames[2016], frames[2015]])
                     .drop_duplicates("country")
                     .set_index("country")["region"])
    conflicts = (pd.concat([frames[2015], frames[2016]])
                 .groupby("country")["region"].nunique())
    assert (conflicts <= 1).all(), "region differs between 2015 and 2016"

    unmapped = {}
    for y in YEARS:
        frames[y]["region"] = frames[y]["country"].map(region_lookup)
        miss = sorted(frames[y].loc[frames[y]["region"].isna(), "country"])
        if miss:
            unmapped[y] = miss
    print("\n=== Countries with no 2015/2016 region (left as 'Unmapped') ===")
    for y, names in unmapped.items():
        print(f"  {y}: {', '.join(names)}")
    for y in YEARS:
        frames[y]["region"] = frames[y]["region"].fillna("Unmapped")

    data = pd.concat(frames.values(), ignore_index=True)
    data.to_csv(RESULTS / "happiness_clean_2015_2019.csv", index=False)

    # -----------------------------------------------------------------------
    # 4. Global trend on a balanced panel (countries present in all 5 years).
    # -----------------------------------------------------------------------
    all_countries = set(data["country"])
    panel_countries = set.intersection(
        *[set(frames[y]["country"]) for y in YEARS])
    panel = data[data["country"].isin(panel_countries)]
    trend = panel.groupby("year")["score"].agg(["mean", "median", "count"])
    trend.round(4).to_csv(RESULTS / "global_trend_balanced_panel.csv")

    print("\n=== Global trend (balanced panel) ===")
    print(f"  Distinct countries across all years: {len(all_countries)}")
    print(f"  Present in all 5 years: {len(panel_countries)} "
          f"(dropped {len(all_countries - panel_countries)}: "
          f"{', '.join(sorted(all_countries - panel_countries))})")
    for y, row in trend.iterrows():
        print(f"  {y}: mean {row['mean']:.3f}, median {row['median']:.3f}")
    change_mean = trend.loc[2019, "mean"] - trend.loc[2015, "mean"]
    print(f"  Mean change 2015->2019: {change_mean:+.3f}")

    # -----------------------------------------------------------------------
    # 5. Country change 2015 -> 2019 (countries present in both years).
    # -----------------------------------------------------------------------
    s15 = frames[2015].set_index("country")
    s19 = frames[2019].set_index("country")
    both = s15.index.intersection(s19.index)
    only15 = sorted(set(s15.index) - set(both))
    only19 = sorted(set(s19.index) - set(both))
    change = pd.DataFrame({
        "region": s15.loc[both, "region"],
        "score_2015": s15.loc[both, "score"],
        "score_2019": s19.loc[both, "score"],
    })
    change["change"] = change["score_2019"] - change["score_2015"]
    change = change.sort_values("change", ascending=False)
    change.round(3).to_csv(RESULTS / "country_change_2015_2019.csv")

    improved = int((change["change"] > 0).sum())
    declined = int((change["change"] < 0).sum())
    print("\n=== Country change 2015 -> 2019 ===")
    print(f"  Compared: {len(both)} countries "
          f"(dropped {len(only15)} only in 2015: {', '.join(only15)}; "
          f"{len(only19)} only in 2019: {', '.join(only19)})")
    print(f"  Improved: {improved}, declined: {declined}, "
          f"unchanged: {len(both) - improved - declined}")
    print("  Top 10 improvers:")
    for c, r in change.head(10).iterrows():
        print(f"    {c:<28} {r['score_2015']:.3f} -> "
              f"{r['score_2019']:.3f} ({r['change']:+.3f})")
    print("  Top 10 decliners:")
    for c, r in change.tail(10).iloc[::-1].iterrows():
        print(f"    {c:<28} {r['score_2015']:.3f} -> "
              f"{r['score_2019']:.3f} ({r['change']:+.3f})")

    # -----------------------------------------------------------------------
    # 6. Factor-score correlation (Pearson) by year, all countries that year.
    #    Missing values are dropped pairwise (only UAE corruption 2018).
    # -----------------------------------------------------------------------
    corr = pd.DataFrame({
        y: frames[y][FACTORS].corrwith(frames[y]["score"]) for y in YEARS})
    corr.round(3).to_csv(RESULTS / "factor_correlation_by_year.csv")
    print("\n=== Pearson correlation of each factor with score ===")
    print(corr.rename(index=FACTOR_LABELS).round(3).to_string())

    # Mean factor value per year: shows that the WHR's estimation scale
    # changes between editions, so absolute levels are not comparable
    # across years (correlations within a year are unaffected).
    factor_means = data.groupby("year")[FACTORS].mean().T
    factor_means.round(3).to_csv(RESULTS / "factor_mean_by_year.csv")
    print("\n=== Mean factor contribution by year (all countries) ===")
    print(factor_means.rename(index=FACTOR_LABELS).round(3).to_string())

    # -----------------------------------------------------------------------
    # 7. Regions: mean score and mean factor contributions, 2015 vs 2019,
    #    using only countries present in both years.
    # -----------------------------------------------------------------------
    pair = data[data["country"].isin(both) & data["year"].isin([2015, 2019])]
    region_score = (pair.pivot_table(index="region", columns="year",
                                     values="score", aggfunc="mean"))
    region_n = pair[pair["year"] == 2015].groupby("region").size()
    region_score["n_countries"] = region_n
    region_score["change"] = region_score[2019] - region_score[2015]
    region_score = region_score.sort_values(2019, ascending=False)
    region_score.round(3).to_csv(RESULTS / "region_score_2015_2019.csv")

    region_factors = (pair[pair["year"] == 2019]
                      .groupby("region")[FACTORS].mean()
                      .loc[region_score.index])
    region_factors.round(3).to_csv(RESULTS / "region_factors_2019.csv")

    print("\n=== Regional mean score (countries in both 2015 and 2019) ===")
    for reg, r in region_score.iterrows():
        print(f"  {reg:<34} n={int(r['n_countries']):>2}  "
              f"{r[2015]:.3f} -> {r[2019]:.3f} ({r['change']:+.3f})")
    print("\n=== Regional mean factor contributions, 2019 ===")
    print(region_factors.rename(columns=FACTOR_LABELS).round(3).to_string())

    make_charts(trend, change, corr, region_score, len(panel_countries),
                len(both))
    print(f"\nCharts saved to {IMAGES.relative_to(ROOT)}/, "
          f"tables to {RESULTS.relative_to(ROOT)}/")


def make_charts(trend, change, corr, region_score, n_panel, n_both):
    plt.rcParams.update({"font.size": 11, "axes.titleweight": "bold"})

    # Chart 1: global mean score by year.
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(trend.index, trend["mean"], marker="o", color="#1f77b4",
            linewidth=2, label="Mean score")
    ax.plot(trend.index, trend["median"], marker="s", color="#ff7f0e",
            linewidth=2, linestyle="--", label="Median score")
    ax.axhline(trend.loc[2015, "mean"], color="grey", linestyle=":",
               label=f"2015 mean (baseline, {trend.loc[2015, 'mean']:.3f})")
    for y, v in trend["mean"].items():
        ax.annotate(f"{v:.3f}", (y, v), textcoords="offset points",
                    xytext=(0, 8), ha="center", fontsize=9)
    lo = trend[["mean", "median"]].min().min()
    hi = trend[["mean", "median"]].max().max()
    ax.set_ylim(lo - 0.03, hi + 0.04)
    ax.set_xticks(trend.index)
    ax.set_xlabel("Year")
    ax.set_ylabel("Happiness score (0-10 scale)\n"
                  "axis zoomed in, does not start at 0")
    ax.set_title(f"Global happiness score by year, 2015-2019\n"
                 f"({n_panel} countries present in all five years)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(IMAGES / "global_score_by_year.png", dpi=150)
    plt.close(fig)

    # Chart 2: top 10 improvers and decliners.
    top = pd.concat([change.head(10), change.tail(10)]).sort_values("change")
    colors = ["#d62728" if v < 0 else "#2ca02c" for v in top["change"]]
    fig, ax = plt.subplots(figsize=(9, 7))
    ax.barh(top.index, top["change"], color=colors)
    for i, v in enumerate(top["change"]):
        ax.text(v + (0.02 if v > 0 else -0.02), i, f"{v:+.2f}",
                va="center", ha="left" if v > 0 else "right", fontsize=9)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("Change in happiness score, 2019 minus 2015 (points)")
    ax.set_title(f"Top 10 improvers and decliners, 2015 vs 2019\n"
                 f"({n_both} countries present in both years)")
    lim = top["change"].abs().max() * 1.25
    ax.set_xlim(-lim, lim)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color="#2ca02c", label="Improved"),
                       Patch(color="#d62728", label="Declined")],
              loc="lower right")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(IMAGES / "top_changes_2015_2019.png", dpi=150)
    plt.close(fig)

    # Chart 3: correlation heatmap, factor x year.
    fig, ax = plt.subplots(figsize=(8, 5))
    labels = [FACTOR_LABELS[f] for f in corr.index]
    im = ax.imshow(corr.values, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(corr.columns)), corr.columns)
    ax.set_yticks(range(len(labels)), labels)
    for i in range(corr.shape[0]):
        for j in range(corr.shape[1]):
            v = corr.values[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center",
                    color="white" if v > 0.6 else "black", fontsize=10)
    ax.set_xlabel("Year")
    ax.set_title("Correlation of each factor with happiness score, by year")
    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label("Pearson correlation coefficient (r)")
    fig.tight_layout()
    fig.savefig(IMAGES / "factor_correlation_by_year.png", dpi=150)
    plt.close(fig)

    # Chart 4: regional mean score, 2015 vs 2019.
    rs = region_score.sort_values(2019)
    fig, ax = plt.subplots(figsize=(9, 6))
    yidx = range(len(rs))
    ax.barh([i + 0.2 for i in yidx], rs[2015], height=0.4,
            color="#9ecae1", label="2015")
    ax.barh([i - 0.2 for i in yidx], rs[2019], height=0.4,
            color="#08519c", label="2019")
    ax.set_yticks(list(yidx),
                  [f"{r} (n={int(n)})" for r, n in
                   zip(rs.index, rs["n_countries"])])
    ax.set_xlabel("Mean happiness score (0-10 Cantril ladder)")
    ax.set_title("Mean happiness score by region, 2015 vs 2019\n"
                 "(countries present in both years)")
    ax.legend(loc="lower right")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(IMAGES / "region_score_2015_2019.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
