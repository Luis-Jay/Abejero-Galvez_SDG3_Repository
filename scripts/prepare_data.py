"""Builds analysis-ready files from the cleaned wide WDI extract.
Usage: python3 prepare_data.py <wide_csv> <out_dir>
Missing values are NOT imputed: each indicator starts at its first reported year.
"""
import sys, os, pandas as pd, numpy as np
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
w = pd.read_csv(src)
meta = {
 "Under5_Mortality_per1000": ("SH.DYN.MORT", "Mortality rate, under-5 (per 1,000 live births)", 25),
 "Infant_Mortality_per1000": ("SP.DYN.IMRT.IN", "Mortality rate, infant (per 1,000 live births)", None),
 "Maternal_Mortality_per100k": ("SH.STA.MMRT", "Maternal mortality ratio (per 100,000 live births)", 70),
 "TB_Incidence_per100k": ("SH.TBS.INCD", "Incidence of tuberculosis (per 100,000 people)", None),
 "Life_Expectancy_Years": ("SP.DYN.LE00.IN", "Life expectancy at birth, total (years)", None),
 "Health_Expenditure_PctGDP": ("SH.XPD.CHEX.GD.ZS", "Current health expenditure (% of GDP)", None),
 "Measles_Immunization_Pct": ("SH.IMM.MEAS", "Immunization, measles (% of children ages 12-23 months)", None),
}
codes = {"Philippines": "PHL", "Indonesia": "IDN", "Thailand": "THA", "Malaysia": "MYS"}
income = {"Philippines": "Lower middle income", "Indonesia": "Upper middle income", "Thailand": "Upper middle income", "Malaysia": "Upper middle income"}
long = w.melt(id_vars=["Country", "Year"], var_name="Indicator", value_name="Value").dropna(subset=["Value"])
long["Indicator Code"] = long.Indicator.map(lambda k: meta[k][0])
long["Indicator Name"] = long.Indicator.map(lambda k: meta[k][1])
long["Country Code"] = long.Country.map(codes)
long["Income Group"] = long.Country.map(income)
long["UHC Period"] = np.where(long.Year >= 2019, "Post-UHC Act (2019+)", "Pre-UHC Act (to 2018)")
long["SDG Target"] = long.Indicator.map(lambda k: meta[k][2])
long["Gap to SDG Target"] = (long.Value - long["SDG Target"]).round(2)
first = long.groupby(["Country", "Indicator"]).Year.transform("min")
base = long.merge(long[long.Year == first][["Country", "Indicator", "Value"]].rename(columns={"Value": "Base"}), on=["Country", "Indicator"])
long["Change Since First Year (%)"] = ((base.Value / base.Base - 1) * 100).round(1).values
long = long[["Country", "Country Code", "Income Group", "Indicator", "Indicator Name", "Indicator Code", "Year", "Value",
             "UHC Period", "SDG Target", "Gap to SDG Target", "Change Since First Year (%)"]].sort_values(["Country", "Indicator", "Year"])
long.to_csv(os.path.join(out, "wdi_sdg3_long.csv"), index=False)
w.to_csv(os.path.join(out, "wdi_sdg3_wide.csv"), index=False)
w[(w.Year >= 2000) & (w.Year <= 2023)].to_csv(os.path.join(out, "wdi_sdg3_complete_2000_2023.csv"), index=False)
rows = []
for c in codes:
    for y0, y1 in [(1976, 2000), (2000, 2014), (2014, 2024), (1976, 2024)]:
        a = w[(w.Country == c) & (w.Year == y0)].Under5_Mortality_per1000.iloc[0]; b = w[(w.Country == c) & (w.Year == y1)].Under5_Mortality_per1000.iloc[0]
        rows.append({"Country": c, "Period": f"{y0}-{y1}", "Start": a, "End": b, "ARR (%)": round((1 - (b / a) ** (1 / (y1 - y0))) * 100, 2)})
pd.DataFrame(rows).to_csv(os.path.join(out, "under5_annual_rate_of_reduction.csv"), index=False)
pd.DataFrame({"Country": ["Philippines", "Malaysia", "Indonesia", "Thailand", "World"],
              "Out-of-pocket expenditure (% of current health expenditure), 2023": [44.36, 37.09, 31.08, 9.93, 17.33],
              "Indicator Code": "SH.XPD.OOPC.CH.ZS"}).to_csv(os.path.join(out, "secondary_out_of_pocket_2023.csv"), index=False)
print(len(long), "long rows")
