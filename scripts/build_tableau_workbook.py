"""Build the Tableau workbook (SDG3_Dashboard.twb) with the Policy View and Public View dashboards.

Usage: python scripts/build_tableau_workbook.py
Writes helper tables to data/prepared (tableau_*.csv), packs each table into a Tableau extract
(data/tableau_extracts/*.hyper, needed for publishing to Tableau Public) and writes the workbook
SDG3_Dashboard.twb in the repository root. Requires: pip install tableauhyperapi
"""
import os
from xml.sax.saxutils import escape, quoteattr

import pandas as pd
from tableauhyperapi import (Connection, CreateMode, HyperProcess, Inserter, NULLABLE, SqlType,
                             TableDefinition, TableName, Telemetry)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREP = os.path.join(ROOT, "data", "prepared")
EXTRACTS = os.path.join(ROOT, "data", "tableau_extracts")
PH, GRAYS = "#f47230", {"Indonesia": "#7a7a7a", "Thailand": "#a9a9a9", "Malaysia": "#454545"}
COUNTRIES = ["Philippines", "Indonesia", "Thailand", "Malaysia"]
U5 = "Mortality rate, under-5 (per 1,000 live births)"
TB = "Incidence of tuberculosis (per 100,000 people)"

# ---------------------------------------------------------------- helper tables
long = pd.read_csv(os.path.join(PREP, "wdi_sdg3_long.csv"))
arr = pd.read_csv(os.path.join(PREP, "under5_annual_rate_of_reduction.csv"))
oop = pd.read_csv(os.path.join(PREP, "secondary_out_of_pocket_2023.csv"))
comp = pd.read_csv(os.path.join(PREP, "wdi_sdg3_complete_2000_2023.csv"))


def latest(ind, country):
    d = long[(long.Indicator == ind) & (long.Country == country)].sort_values("Year").iloc[-1]
    return d.Value, int(d.Year)


u5, u5y = latest("Under5_Mortality_per1000", "Philippines")
mm, mmy = latest("Maternal_Mortality_per100k", "Philippines")
tb, tby = latest("TB_Incidence_per100k", "Philippines")
tb_my, _ = latest("TB_Incidence_per100k", "Malaysia")
ph_arr = arr[(arr.Country == "Philippines") & (arr.Period == "2014-2024")]["ARR (%)"].iloc[0]
need = (1 - (25 / u5) ** (1 / (2030 - u5y))) * 100
oop_col = oop.columns[1]
ph_oop = oop.loc[oop.Country == "Philippines", oop_col].iloc[0]
w_oop = oop.loc[oop.Country == "World", oop_col].iloc[0]
kpis = pd.DataFrame([
    (1, "Under-5 mortality vs SDG 3.2", f"{u5 - 25:+.1f} above target", f"{u5:.1f} vs 25 per 1,000 ({u5y})"),
    (2, "Maternal mortality vs SDG 3.1", f"{mm - 70:+.0f} above target", f"{mm:.0f} vs 70 per 100,000 ({mmy})"),
    (3, "Under-5 rate of reduction", f"{ph_arr:.2f}% per year", f"2014-2024; needs ~{need:.1f}% to reach 25 by 2030"),
    (4, "TB incidence", f"{tb:.0f} per 100,000", f"{tby}; {tb / tb_my:.1f}x Malaysia"),
    (5, "Out-of-pocket share of health spending", f"{ph_oop:.1f}%", f"2023; world average {w_oop:.1f}%"),
], columns=["Order", "KPI", "Display", "Note"])
kpis.to_csv(os.path.join(PREP, "tableau_kpis.csv"), index=False)

labels = [("Under5_Mortality_per1000", "Under-5 mort."), ("Infant_Mortality_per1000", "Infant mort."),
          ("Maternal_Mortality_per100k", "Maternal mort."), ("TB_Incidence_per100k", "TB incidence"),
          ("Life_Expectancy_Years", "Life expectancy"), ("Measles_Immunization_Pct", "Measles immun."),
          ("Health_Expenditure_PctGDP", "Health spending")]
cm = comp[[c for c, _ in labels]].corr()
rows = []
for i, (ci, li) in enumerate(labels):
    for j, (cj, lj) in enumerate(labels):
        if j <= i:
            rows.append((li, lj, i + 1, j + 1, round(cm.loc[ci, cj], 2)))
pd.DataFrame(rows, columns=["Row Indicator", "Column Indicator", "Row Order", "Column Order", "r"]).to_csv(
    os.path.join(PREP, "tableau_correlations.csv"), index=False)

oop_t = oop.rename(columns={oop_col: "Out-of-pocket share (%)"})
oop_t["Group"] = oop_t.Country.map(lambda c: "Philippines" if c == "Philippines" else ("World" if c == "World" else "Neighbor"))
COLOR_INDEX = {"Malaysia": 0.0, "Indonesia": 0.2, "Thailand": 0.4, "World": 0.45, "Philippines": 1.0}
oop_t["Color Index"] = oop_t.Country.map(COLOR_INDEX)
oop_t.to_csv(os.path.join(PREP, "tableau_out_of_pocket_2023.csv"), index=False)
long.assign(**{"Color Index": long.Country.map(COLOR_INDEX)}).to_csv(os.path.join(PREP, "tableau_wdi_long.csv"), index=False)
comp.assign(**{"Color Index": comp.Country.map(COLOR_INDEX)}).to_csv(os.path.join(PREP, "tableau_wdi_complete_2000_2023.csv"), index=False)
arr.assign(**{"Period Index": arr.Period.map({"1976-2000": 1, "2000-2014": 2, "2014-2024": 3, "1976-2024": 4})}).to_csv(
    os.path.join(PREP, "tableau_under5_arr.csv"), index=False)
GRAY_TO_ORANGE = ["#454545", "#c8c8c8", PH]  # 0 = dark gray, 0.5 = light gray, 1 = Philippines orange

# ---------------------------------------------------------------- datasources
SOURCES = {  # key: (file, caption)
    "long": ("tableau_wdi_long.csv", "WDI SDG3 (long)"),
    "wide": ("tableau_wdi_complete_2000_2023.csv", "WDI SDG3 complete 2000-2023"),
    "arr": ("tableau_under5_arr.csv", "Under-5 ARR"),
    "oop": ("tableau_out_of_pocket_2023.csv", "Out-of-pocket 2023"),
    "corr": ("tableau_correlations.csv", "Correlations 2000-2023"),
}
TYPES = {}
COUNTRY_COLORS = {"Philippines": PH, **GRAYS}
CAPTIONS = {
    "Health_Expenditure_PctGDP": "Health spending (% of GDP)",
    "Under5_Mortality_per1000": "Under-5 deaths per 1,000 live births",
    "Value": "Value",
    "ARR (%)": "Annual rate of reduction (%)",
    "Out-of-pocket share (%)": "Out-of-pocket share of health spending (%)",
}


def tab_type(s):
    if pd.api.types.is_integer_dtype(s):
        return "integer"
    if pd.api.types.is_float_dtype(s):
        return "real"
    return "string"


HYPER_TYPES = {"integer": SqlType.big_int(), "real": SqlType.double(), "string": SqlType.text()}


def write_extract(key, df, types):
    """Write df to data/tableau_extracts/<key>.hyper as table Extract.Extract (what Tableau Public needs)."""
    os.makedirs(EXTRACTS, exist_ok=True)
    path = os.path.join(EXTRACTS, f"{key}.hyper")
    table = TableDefinition(TableName("Extract", "Extract"),
                            [TableDefinition.Column(c, HYPER_TYPES[t], NULLABLE) for c, t in types.items()])
    rows = [[None if pd.isna(v) else (int(v) if types[c] == "integer" else float(v) if types[c] == "real" else str(v))
             for c, v in zip(df.columns, r)] for r in df.itertuples(index=False)]
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hp:
        with Connection(hp.endpoint, path, CreateMode.CREATE_AND_REPLACE) as con:
            con.catalog.create_schema("Extract")
            con.catalog.create_table(table)
            with Inserter(con, table) as ins:
                ins.add_rows(rows)
                ins.execute()
    return path


def datasource_xml(key):
    fname, caption = SOURCES[key]
    df = pd.read_csv(os.path.join(PREP, fname))
    TYPES[key] = {c: tab_type(df[c]) for c in df.columns}
    hyper = write_extract(key, df, TYPES[key])
    cols = "\n".join(
        f"      <column{' caption=' + quoteattr(CAPTIONS[c]) if c in CAPTIONS else ''} datatype='{t}' "
        f"name={quoteattr('[' + c + ']')} role='{'measure' if t == 'real' else 'dimension'}' "
        f"type='{'quantitative' if t == 'real' else 'ordinal' if t == 'integer' else 'nominal'}' />"
        for c, t in TYPES[key].items())
    return f"""    <datasource caption={quoteattr(caption)} inline='true' name='federated.{key}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption={quoteattr(caption)} name='hyper.{key}'>
            <connection authentication='auth-none' author-locale='en_US' class='hyper' dbname={quoteattr(hyper)} default-settings='yes' port='' sslmode='' username='tableau_internal_user' />
          </named-connection>
        </named-connections>
        <relation connection='hyper.{key}' name='Extract' table='[Extract].[Extract]' type='table' />
      </connection>
{cols}
    </datasource>"""


DS_XML = "\n".join(datasource_xml(k) for k in SOURCES)


# ---------------------------------------------------------------- worksheet builder
class Sheet:
    def __init__(self, name, ds, title):
        self.name, self.ds, self.title = name, ds, title
        self.deps, self.filters, self.sorts, self.slices, self.enc, self.style = {}, [], [], [], [], []
        self.mark, self.rows, self.cols, self.label, self.pane_style = "Automatic", "", "", "", ""

    def f(self, field, agg="none", kind=None):
        """Register a field use and return its qualified instance name."""
        t = TYPES[self.ds][field]
        if kind is None:
            kind = "qk" if t == "real" else "nk"
        itype = {"qk": "quantitative", "nk": "nominal", "ok": "ordinal"}[kind]
        inst = f"{agg}:{field}:{kind}"
        der = {"none": "None", "sum": "Sum", "avg": "Avg", "attr": "Attribute"}[agg]
        self.deps[inst] = (field, t, der, itype)
        return f"[federated.{self.ds}].[{inst}]"

    def keep(self, field, *members, kind="nk"):
        col = self.f(field, kind=kind)
        lvl = col.split("].[", 1)[1][:-1]
        if len(members) == 1:
            g = (f"            <groupfilter function='member' level='[{lvl}]' member={quoteattr(chr(34) + members[0] + chr(34))} "
                 "user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' />")
        else:
            inner = "\n".join(f"              <groupfilter function='member' level='[{lvl}]' member={quoteattr(chr(34) + m + chr(34))} />"
                              for m in members)
            g = ("            <groupfilter function='union' user:ui-domain='database' user:ui-enumeration='inclusive' "
                 f"user:ui-marker='enumerate'>\n{inner}\n            </groupfilter>")
        self.filters.append(f"          <filter class='categorical' column='{col}'>\n{g}\n          </filter>")
        self.slices.append(col)
        return col

    def keep_all(self, field):
        col = self.f(field)
        lvl = col.split("].[", 1)[1][:-1]
        self.filters.append(f"          <filter class='categorical' column='{col}'>\n            <groupfilter function='level-members' "
                            f"level='[{lvl}]' user:ui-enumeration='all' user:ui-marker='enumerate' />\n          </filter>")
        self.slices.append(col)
        return col

    def year_range(self, lo, hi):
        col = self.f("Year", kind="qk")
        self.filters.append(f"          <filter class='quantitative' column='{col}' included-values='in-range'>\n"
                            f"            <min>{lo}</min>\n            <max>{hi}</max>\n          </filter>")
        self.slices.append(col)
        return col

    def order(self, field, members):
        col = self.f(field)
        b = "\n".join(f"              <bucket>{escape(chr(34) + m + chr(34))}</bucket>" for m in members)
        self.sorts.append(f"          <sort class='manual' column='{col}' direction='ASC'>\n            <dictionary>\n{b}\n"
                          "            </dictionary>\n          </sort>")

    def palette(self, field, mapping):
        col = self.f(field)
        maps = "\n".join(f"            <map to='{c}'>\n              <bucket>{escape(chr(34) + k + chr(34))}</bucket>\n            </map>"
                         for k, c in mapping.items())
        self.style.append(f"          <encoding attr='color' field='{col}' type='palette'>\n{maps}\n          </encoding>")

    def diverging(self, col, colors, center=None):
        cs = "".join(f"<color>{c}</color>" for c in colors)
        ctr = f" center='{center}' symmetric='false'" if center is not None else ""
        self.style.append(f"          <encoding attr='color'{ctr} field='{col}' type='custom-interpolated'>\n"
                          f"            <color-palette custom='true' name='' type='ordered-diverging'>{cs}</color-palette>\n"
                          "          </encoding>")

    def xml(self):
        deps, seen = [], set()
        for inst, (field, t, der, itype) in self.deps.items():
            if field not in seen:
                seen.add(field)
                role = "measure" if t == "real" else "dimension"
                ctype = "quantitative" if t == "real" else ("ordinal" if t == "integer" else "nominal")
                deps.append(f"            <column datatype='{t}' name={quoteattr('[' + field + ']')} role='{role}' type='{ctype}' />")
        for inst, (field, t, der, itype) in self.deps.items():
            deps.append(f"            <column-instance column={quoteattr('[' + field + ']')} derivation='{der}' "
                        f"name={quoteattr('[' + inst + ']')} pivot='key' type='{itype}' />")
        slices = "\n".join(f"            <column>{escape(s)}</column>" for s in dict.fromkeys(self.slices))
        slices = f"          <slices>\n{slices}\n          </slices>\n" if slices else ""
        style = ("        <style>\n          <style-rule element='mark'>\n" + "\n".join(self.style) +
                 "\n          </style-rule>\n        </style>") if self.style else "        <style />"
        enc = "\n".join(f"              {e}" for e in self.enc)
        return f"""    <worksheet name={quoteattr(self.name)}>
      <layout-options>
        <title>
          <formatted-text>
            <run bold='true' fontsize='12'>{escape(self.title)}</run>
          </formatted-text>
        </title>
      </layout-options>
      <table>
        <view>
          <datasources>
            <datasource caption={quoteattr(SOURCES[self.ds][1])} name='federated.{self.ds}' />
          </datasources>
          <datasource-dependencies datasource='federated.{self.ds}'>
{chr(10).join(deps)}
          </datasource-dependencies>
{chr(10).join(self.filters + self.sorts)}
{slices}          <aggregation value='true' />
        </view>
{style}
        <panes>
          <pane selection-relaxation-option='selection-relaxation-allow'>
            <view>
              <breakdown value='auto' />
            </view>
            <mark class='{self.mark}' />
            <encodings>
{enc}
            </encodings>{self.label}{self.pane_style}
          </pane>
        </panes>
        <rows>{escape(self.rows)}</rows>
        <cols>{escape(self.cols)}</cols>
      </table>
    </worksheet>"""




LINE_END_LABELS = """
            <style>
              <style-rule element='mark'>
                <format attr='mark-labels-show' value='true' />
                <format attr='mark-labels-mode' value='line-ends' />
                <format attr='mark-labels-cull' value='true' />
              </style-rule>
            </style>"""


def trend(name, title, indicator, filters_shown):
    s = Sheet(name, "long", title)
    s.keep("Indicator Name", indicator)
    if filters_shown:
        s.keep_all("Country")
        s.year_range(1976, 2024)
    s.mark = "Line"
    s.cols, s.rows = s.f("Year", kind="qk"), s.f("Value", "sum")
    c, ci = s.f("Country"), s.f("Color Index", "avg")
    s.enc = [f"<color column='{ci}' />", f"<lod column='{c}' />", f"<text column='{c}' />",
             f"<tooltip column='{s.f('Indicator Code', 'attr')}' />"]
    s.diverging(ci, GRAY_TO_ORANGE, 0.5)
    s.pane_style = LINE_END_LABELS
    return s


sheets = []

# Policy View -----------------------------------------------------------

sheets.append(trend("Fig 5 Under-5 Trend", "Under-5 mortality: the Philippines stalls after 2013 (SDG 3.2 target = 25)", U5, False))
sheets.append(trend("Fig 6 Indicator Explorer", "Explore any indicator (default: TB incidence per 100,000)", TB, True))

sc = Sheet("Fig 7 Spending vs Under-5", "wide", "Higher spending, but not lower child mortality (2000-2023, r = -0.32)")
sc.mark = "Shape"
sc.cols, sc.rows = sc.f("Health_Expenditure_PctGDP", "sum"), sc.f("Under5_Mortality_per1000", "sum")
cc = sc.f("Country")
sci = sc.f("Color Index", "avg")
sc.enc = [f"<color column='{sci}' />", f"<shape column='{cc}' />", f"<lod column='{sc.f('Year', kind='ok')}' />"]
sc.diverging(sci, GRAY_TO_ORANGE, 0.5)
sheets.append(sc)

a = Sheet("Fig 9 Rate of Reduction", "arr", "Annual rate of reduction in under-5 mortality: the Philippines slows to 0.55%")
a.keep("Period", "1976-2000", "2000-2014", "2014-2024")
a.order("Country", COUNTRIES)
a.mark = "Bar"
a.cols, a.rows = f"({a.f('Country')} / {a.f('Period')})", a.f("ARR (%)", "sum")
pi = a.f("Period Index", "avg", kind="qk")
a.enc = [f"<color column='{pi}' />"]
a.diverging(pi, ["#c6dbef", "#6baed6", "#08519c"], 2)
sheets.append(a)

h = Sheet("Fig 10 Correlations", "corr", "Correlations, 2000-2023 (blue = negative, red = positive)")
h.order("Row Indicator", [l for _, l in labels])
h.order("Column Indicator", [l for _, l in labels])
h.mark = "Square"
h.rows, h.cols = h.f("Row Indicator"), h.f("Column Indicator")
r = h.f("r", "sum")
h.enc = [f"<color column='{r}' />", f"<text column='{r}' />"]
h.diverging(r, ["#2166ac", "#f7f7f7", "#b2182b"])
sheets.append(h)

# Public View -----------------------------------------------------------
sheets.append(trend("Public Under-5 Trend", "Fewer children are dying, but the Philippines (orange) is now last of the four", U5, False))

o = Sheet("Fig 8 Out-of-Pocket", "oop", "Who pays? Families pay 44% of health costs in the Philippines")
o.order("Country", list(oop_t.sort_values("Out-of-pocket share (%)", ascending=False).Country))
o.mark = "Bar"
o.rows, o.cols = o.f("Country"), o.f("Out-of-pocket share (%)", "sum")
oci = o.f("Color Index", "avg")
o.enc = [f"<color column='{oci}' />", f"<text column='{o.f('Out-of-pocket share (%)', 'sum')}' />"]
o.diverging(oci, GRAY_TO_ORANGE, 0.5)
sheets.append(o)


# ---------------------------------------------------------------- dashboards
def text_zone(zid, x, y, w, h, runs):
    rs = "\n".join(f"            <run{attrs}>{escape(t)}</run>" if t != "\n" else "            <run>Æ&#10;</run>"
                   for t, attrs in runs)
    return (f"          <zone h='{h}' id='{zid}' type-v2='text' w='{w}' x='{x}' y='{y}'>\n"
            f"            <formatted-text>\n{rs}\n            </formatted-text>\n          </zone>")


def sheet_zone(zid, name, x, y, w, h):
    return f"          <zone h='{h}' id='{zid}' name={quoteattr(name)} w='{w}' x='{x}' y='{y}' />"


def dashboard(name, title, size, zones):
    w, hgt = size
    return f"""    <dashboard name={quoteattr(name)}>
      <layout-options>
        <title>
          <formatted-text>
            <run bold='true' fontsize='16'>{escape(title)}</run>
          </formatted-text>
        </title>
      </layout-options>
      <style />
      <size maxheight='{hgt}' maxwidth='{w}' minheight='{hgt}' minwidth='{w}' sizing-mode='fixed' />
      <zones>
        <zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>
{chr(10).join(zones)}
        </zone>
      </zones>
    </dashboard>"""


EX = "[federated.long]"
B, G = " bold='true' fontsize='13'", " fontcolor='#666666' fontsize='9'"
policy = dashboard("Policy View", "SDG 3 Policy View: Philippines vs Indonesia, Thailand and Malaysia", (1400, 1050), [
    "          <zone h='5000' id='2' type-v2='title' w='100000' x='0' y='0' />",
    *[text_zone(20 + i, i * 20000, 5000, 20000, 12000, [
        (r.KPI, " bold='true' fontsize='10'"), ("\n", ""), (r.Display, " bold='true' fontcolor='" + PH + "' fontsize='18'"),
        ("\n", ""), (r.Note, G)]) for i, r in enumerate(kpis.itertuples())],
    sheet_zone(4, "Fig 5 Under-5 Trend", 0, 17000, 39000, 28000),
    sheet_zone(5, "Fig 6 Indicator Explorer", 39000, 17000, 39000, 28000),
    sheet_zone(6, "Fig 7 Spending vs Under-5", 0, 45000, 39000, 28000),
    sheet_zone(7, "Fig 9 Rate of Reduction", 39000, 45000, 39000, 28000),
    sheet_zone(8, "Fig 10 Correlations", 0, 73000, 78000, 27000),
    f"          <zone h='22000' id='9' mode='radiolist' name='Fig 6 Indicator Explorer' param='{EX}.[none:Indicator Name:nk]' type-v2='filter' w='22000' x='78000' y='17000' />",
    f"          <zone h='14000' id='10' mode='checklist' name='Fig 6 Indicator Explorer' param='{EX}.[none:Country:nk]' type-v2='filter' w='22000' x='78000' y='39000' />",
    f"          <zone h='12000' id='11' name='Fig 6 Indicator Explorer' param='{EX}.[none:Year:qk]' type-v2='filter' w='22000' x='78000' y='53000' />",
    text_zone(12, 78000, 65000, 22000, 11000, [
        ("How to read the colors", " bold='true' fontsize='10'"), ("\n", ""),
        ("Orange = Philippines. Gray = Indonesia, Thailand, Malaysia (names at the end of each line; hover for values).", " fontsize='9'")]),
    text_zone(13, 78000, 76000, 22000, 24000, [
        ("Call to action", B), ("\n", ""),
        ("Prioritize TB control and financial protection: expand TB case finding, cut out-of-pocket costs through PhilHealth, and track the under-5 rate of reduction as a headline KPI.", " fontsize='10'"),
        ("\n", ""), ("Source: World Bank WDI. Hover over a line for the WDI indicator code. Modeled estimates may be revised.", G)]),
])

card = lambda zid, y, big, small: text_zone(zid, 0, y, 100000, 8500, [(big, " bold='true' fontcolor='" + PH + "' fontsize='18'"), ("\n", ""), (small, " fontsize='11'")])
public = dashboard("Public View", "Is health in the Philippines getting better?", (420, 1500), [
    "          <zone h='4500' id='2' type-v2='title' w='100000' x='0' y='0' />",
    card(3, 4500, f"1 in {round(1000 / u5)}", "Filipino children dies before age 5. Our neighbors have done better."),
    card(4, 13000, f"{tb / tb_my:.1f}x", "TB is that much more common here than in Malaysia."),
    card(5, 21500, f"{ph_oop:.0f}%", "of health costs are paid by families themselves."),
    sheet_zone(6, "Public Under-5 Trend", 0, 30000, 100000, 30000),
    sheet_zone(7, "Fig 8 Out-of-Pocket", 0, 60000, 100000, 27000),
    text_zone(8, 0, 87000, 100000, 13000, [
        ("What you can do", B), ("\n", ""),
        ("Keep your child's vaccinations complete. Get tested if a cough lasts more than two weeks: TB testing and treatment are free in public health centers. Register with PhilHealth to lower what you pay.", " fontsize='10'"),
        ("\n", ""), ("Source: World Bank World Development Indicators.", G)]),
])

CARDS = """
      <cards>
        <edge name='left'>
          <strip size='160'>
            <card type='pages' />
            <card type='filters' />
            <card type='marks' />
          </strip>
        </edge>
      </cards>
      <viewpoint>
        <zoom type='entire-view' />
      </viewpoint>"""
windows = "\n".join(f"    <window class='worksheet' name={quoteattr(s.name)}>{CARDS}\n    </window>" for s in sheets)
for dname, names in [("Policy View", ["Fig 5 Under-5 Trend", "Fig 6 Indicator Explorer", "Fig 7 Spending vs Under-5",
                                      "Fig 9 Rate of Reduction", "Fig 10 Correlations"]),
                     ("Public View", ["Public Under-5 Trend", "Fig 8 Out-of-Pocket"])]:
    vps = "\n".join(f"        <viewpoint name={quoteattr(n)}>\n          <zoom type='entire-view' />\n        </viewpoint>" for n in names)
    windows += (f"\n    <window class='dashboard' maximized='true' name={quoteattr(dname)}>\n      <viewpoints>\n{vps}\n"
                "      </viewpoints>\n      <active id='-1' />\n      <device-preview />\n    </window>")

xml = f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook original-version='18.1' source-build='2026.2.0' source-platform='mac' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
  <datasources>
{DS_XML}
  </datasources>
  <worksheets>
{chr(10).join(s.xml() for s in sheets)}
  </worksheets>
  <dashboards>
{policy}
{public}
  </dashboards>
  <windows source-height='30'>
{windows}
  </windows>
</workbook>
"""
out = os.path.join(ROOT, "SDG3_Dashboard.twb")
with open(out, "w", encoding="utf-8") as fh:
    fh.write(xml)
print("wrote", out)
