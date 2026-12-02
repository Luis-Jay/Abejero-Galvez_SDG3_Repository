# Visualizing WDI: SDG 3 — Philippines vs. Indonesia, Thailand, and Malaysia

CS ELEC 3C Final Course Project · Fredryk Lloyd Abejero & Luis Jay Galvez · University of Santo Tomas

## Contents
| Path | What it is |
|---|---|
| `data/raw/WDI_Health_Wide_1976_2024.csv` | Cleaned WDI extract (Country × Year, 7 indicators), footer rows removed, ".." converted to blank |
| `data/prepared/wdi_sdg3_long.csv` | Long format for Tableau: Country, Indicator Name/Code, Year, Value + derived fields (UHC Period, SDG Target, Gap to SDG Target, Change Since First Year, Income Group) |
| `data/prepared/wdi_sdg3_wide.csv` | Wide format (one column per indicator) for scatter plots / correlations |
| `data/prepared/wdi_sdg3_complete_2000_2023.csv` | Common window where all 7 indicators exist (96 rows, no missing values) |
| `data/prepared/under5_annual_rate_of_reduction.csv` | Annual rate of reduction (ARR) of under-5 mortality by period |
| `data/prepared/secondary_out_of_pocket_2023.csv` | Secondary WDI indicator SH.XPD.OOPC.CH.ZS (2023) |
| `scripts/prepare_data.py` | Builds all prepared files from the raw extract |
| `scripts/analysis.py` | Prints every statistic used in the paper (ARR, correlations, pre/post UHC, outliers) |
| `scripts/make_charts.py` | Draws the six final figures (Figures 5–10) |
| `figures/` | The rendered figures |
| `scripts/build_tableau_workbook.py` | Builds the Tableau workbook (Policy View and Public View dashboards) and its data extracts |
| `data/prepared/tableau_*.csv` | Tables the dashboard uses (KPIs, correlations, out-of-pocket, ARR, long and complete-window data) |
| `data/tableau_extracts/*.hyper` | Tableau extracts of those tables (Tableau Public requires extracts) |
| `SDG3_Dashboard.twb` | The Tableau workbook published to Tableau Public |

## Setup
Requires Python 3.9+.
```
pip install pandas numpy matplotlib
python scripts/prepare_data.py data/raw/WDI_Health_Wide_1976_2024.csv data/prepared
python scripts/analysis.py data/raw/WDI_Health_Wide_1976_2024.csv
python scripts/make_charts.py data/raw/WDI_Health_Wide_1976_2024.csv figures

# Optional: rebuild the Tableau workbook and extracts
pip install tableauhyperapi
python scripts/build_tableau_workbook.py
```

## Missing data
No values are imputed. Each indicator starts at its first reported year: under-5/infant mortality and life expectancy 1976; measles 1982–1984 (by country); maternal mortality 1985–2023; TB 2000–2024; health spending 2000–2023. Multi-indicator analyses use the complete 2000–2023 window.

## Source
World Bank, World Development Indicators (https://data.worldbank.org/indicator), downloaded via World Bank DataBank. Licensed CC BY 4.0.

## Dashboard
Tableau Public: https://public.tableau.com/app/profile/luis.jay.galvez/viz/SDG3_Dashboard/PublicView

## AI use
Scripts and analysis were developed with help from Claude (Anthropic) and reviewed by the authors.
