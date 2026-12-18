"""Clean Mashable article features and write the portfolio artifacts."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "OnlineNewsPopularity.csv"
INK = "1E3A5F"
CHANNELS = [
    ("data_channel_is_lifestyle", "Lifestyle"),
    ("data_channel_is_entertainment", "Entertainment"),
    ("data_channel_is_bus", "Business"),
    ("data_channel_is_socmed", "Social Media"),
    ("data_channel_is_tech", "Tech"),
    ("data_channel_is_world", "World"),
]
FEATURES = [
    "n_tokens_title", "n_tokens_content", "num_hrefs", "num_imgs", "num_videos",
    "num_keywords", "is_weekend", "data_channel_is_socmed", "data_channel_is_tech",
    "data_channel_is_world", "global_subjectivity", "title_sentiment_polarity", "kw_avg_avg",
]


def channel_name(row: pd.Series) -> str:
    for col, name in CHANNELS:
        if row[col] == 1:
            return name
    return "Other"


def load() -> pd.DataFrame:
    df = pd.read_csv(RAW)
    df.columns = [col.strip() for col in df.columns]
    df["channel"] = df.apply(channel_name, axis=1)
    df["day_type"] = df["is_weekend"].map({1: "weekend", 0: "weekday"})
    df["popular"] = (df["shares"] >= 1400).astype(int)
    df["article_id"] = range(1, len(df) + 1)
    return df


def model_auc(df: pd.DataFrame) -> tuple[float, int]:
    x_train, x_test, y_train, y_test = train_test_split(
        df[FEATURES], df["popular"], test_size=0.25, random_state=42, stratify=df["popular"]
    )
    scaler = StandardScaler()
    model = LogisticRegression(max_iter=500)
    model.fit(scaler.fit_transform(x_train), y_train)
    auc = float(roc_auc_score(y_test, model.predict_proba(scaler.transform(x_test))[:, 1]))
    return auc, int(len(y_test))


def insights(df: pd.DataFrame) -> dict:
    auc, holdout = model_auc(df)
    weekend = df[df["day_type"] == "weekend"]
    weekday = df[df["day_type"] == "weekday"]
    channels = (
        df.groupby("channel")
        .agg(articles=("shares", "size"), median_shares=("shares", "median"), popular_rate=("popular", "mean"))
        .round(4)
        .to_dict(orient="index")
    )
    return {
        "rows": int(len(df)),
        "median_shares": float(df["shares"].median()),
        "mean_shares": float(df["shares"].mean()),
        "popular_rate": float(df["popular"].mean()),
        "popular_articles": int(df["popular"].sum()),
        "weekend_articles": int(len(weekend)),
        "weekday_articles": int(len(weekday)),
        "weekend_median": float(weekend["shares"].median()),
        "weekday_median": float(weekday["shares"].median()),
        "weekend_popular": float(weekend["popular"].mean()),
        "weekday_popular": float(weekday["popular"].mean()),
        "socmed_median": float(df.loc[df["channel"] == "Social Media", "shares"].median()),
        "world_median": float(df.loc[df["channel"] == "World", "shares"].median()),
        "video_median": float(df.loc[df["num_videos"] > 0, "shares"].median()),
        "no_video_median": float(df.loc[df["num_videos"] == 0, "shares"].median()),
        "timedelta_min": float(df["timedelta"].min()),
        "timedelta_max": float(df["timedelta"].max()),
        "model_auc": auc,
        "model_holdout_rows": holdout,
        "channels": channels,
    }


def write_dictionary(df: pd.DataFrame) -> None:
    rows = [
        ("url", "text", "Article URL. Not used as a predictor.", int(df["url"].isna().sum())),
        ("timedelta", "number", "Days between publication and dataset acquisition on 8 January 2015.", int(df["timedelta"].isna().sum())),
        ("channel", "text", "Data channel derived from the channel flags. Other means no channel flag is set.", 0),
        ("day_type", "text", "weekend or weekday.", 0),
        ("shares", "integer", "Social shares.", int(df["shares"].isna().sum())),
        ("popular", "integer", "1 when shares are at least 1,400, the file median.", 0),
        ("n_tokens_title", "number", "Words in the title.", int(df["n_tokens_title"].isna().sum())),
        ("n_tokens_content", "number", "Words in the content.", int(df["n_tokens_content"].isna().sum())),
        ("num_imgs", "number", "Images in the article.", int(df["num_imgs"].isna().sum())),
        ("num_videos", "number", "Videos in the article.", int(df["num_videos"].isna().sum())),
        ("num_hrefs", "number", "Links in the article.", int(df["num_hrefs"].isna().sum())),
    ]
    lines = [
        "# Data dictionary",
        "",
        f"Rows: {len(df):,}",
        "The file has no publication date. timedelta runs from "
        f"{df['timedelta'].min():.0f} to {df['timedelta'].max():.0f} days before the 8 January 2015 acquisition.",
        "",
        "| Column | Type | Meaning | Blank cells |",
        "|---|---|---|---:|",
    ]
    for name, typ, meaning, missing in rows:
        lines.append(f"| {name} | {typ} | {meaning} | {missing} |")
    (ROOT / "docs" / "data_dictionary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def style_header(ws, cols):
    for col in range(1, cols + 1):
        cell = ws.cell(1, col)
        cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=INK)
        cell.alignment = Alignment(vertical="center")


def write_excel(view: pd.DataFrame) -> None:
    wb = Workbook()
    wb.properties.creator = "Chitrang"
    wb.properties.lastModifiedBy = "Chitrang"
    wb.properties.title = "Online news popularity analytics"
    cover = wb.active
    cover.title = "Cover"
    cover["A1"] = "Online news popularity"
    cover["A1"].font = Font(name="Calibri", size=22, bold=True, color=INK)
    cover["A3"] = "Author: Chitrang"
    cover["A4"] = "Each row is one Mashable article. Popular means at least 1,400 shares."
    cover["A5"] = "The source file has no publication date, so the comparison is weekend against weekday."
    cover["A6"] = "Pivot tables and slicers are not created by this workbook. Add them in Excel if you want them."
    cover.column_dimensions["A"].width = 100
    raw_ws = wb.create_sheet("Raw Data")
    for row in dataframe_to_rows(view, index=False, header=True):
        raw_ws.append(row)
    style_header(raw_ws, view.shape[1])
    raw_ws.add_table(Table(displayName="RawArticles", ref=f"A1:H{len(view)+1}", tableStyleInfo=TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)))
    clean = wb.create_sheet("Cleaned Data")
    for row in dataframe_to_rows(view.drop(columns=["popular"]), index=False, header=True):
        clean.append(row)
    clean.cell(1, 8, "popular")
    style_header(clean, 8)
    for i in range(2, len(view) + 2):
        clean.cell(i, 8, f'=IF(G{i}>=1400,1,0)')
    clean.add_table(Table(displayName="CleanArticles", ref=f"A1:H{len(view)+1}", tableStyleInfo=TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)))
    dictionary = wb.create_sheet("Data Dictionary")
    dictionary.append(["Column", "Meaning"])
    style_header(dictionary, 2)
    for col, meaning in (
        ("article_id", "Row number in the cleaned file"),
        ("channel", "Data channel"),
        ("day_type", "weekend or weekday"),
        ("n_tokens_title", "Title words"),
        ("n_tokens_content", "Content words"),
        ("num_videos", "Videos"),
        ("shares", "Social shares"),
        ("popular", "Formula: 1 when shares are at least 1400"),
    ):
        dictionary.append([col, meaning])
    lists = wb.create_sheet("Lists")
    channels = ["All"] + sorted(view["channel"].unique())
    days = ["All", "weekend", "weekday"]
    for i, value in enumerate(channels, start=2):
        lists.cell(i, 1, value)
    for i, value in enumerate(days, start=2):
        lists.cell(i, 2, value)
    lists.sheet_state = "hidden"
    calc = wb.create_sheet("Calculations")
    channel = 'IF(Dashboard!$B$2="All",CleanArticles[channel],Dashboard!$B$2)'
    day = 'IF(Dashboard!$B$3="All",CleanArticles[day_type],Dashboard!$B$3)'
    match = f"(CleanArticles[channel]={channel})*(CleanArticles[day_type]={day})"
    calc["A5"] = "Articles"
    calc["B5"] = f"=SUMPRODUCT({match})"
    calc["A6"] = "Popular articles"
    calc["B6"] = f"=SUMPRODUCT((CleanArticles[popular])*{match})"
    calc["A7"] = "Popular rate"
    calc["B7"] = "=IF(B5=0,NA(),B6/B5)"
    calc["A8"] = "Median shares"
    calc["B8"] = f'=MEDIAN(IF({match},CleanArticles[shares]))'
    calc["B7"].number_format = "0.0%"
    dash = wb.create_sheet("Dashboard", 1)
    dash["A1"] = "News popularity"
    dash["A1"].font = Font(name="Calibri", size=20, bold=True, color=INK)
    dash["A2"] = "Channel"
    dash["B2"] = "All"
    dash["A3"] = "Day"
    dash["B3"] = "All"
    dash["A5"] = "Articles"
    dash["B5"] = "=Calculations!B5"
    dash["A6"] = "Popular rate"
    dash["B6"] = "=Calculations!B7"
    dash["B6"].number_format = "0.0%"
    dash["A7"] = "Popular articles"
    dash["B7"] = "=Calculations!B6"
    channel_dv = DataValidation(type="list", formula1=f"=Lists!$A$2:$A${1+len(channels)}", allow_blank=False)
    day_dv = DataValidation(type="list", formula1="=Lists!$B$2:$B$4", allow_blank=False)
    dash.add_data_validation(channel_dv)
    dash.add_data_validation(day_dv)
    channel_dv.add(dash["B2"])
    day_dv.add(dash["B3"])
    dash["A9"] = "Channel"
    dash["B9"] = "Articles"
    for i, name in enumerate(sorted(view["channel"].unique()), start=10):
        dash.cell(i, 1, name)
        dash.cell(i, 2, f'=COUNTIF(CleanArticles[channel],A{i})')
    chart = BarChart()
    chart.title = "Articles by channel"
    data = Reference(dash, min_col=2, min_row=9, max_row=9 + len(channels) - 1)
    cats = Reference(dash, min_col=1, min_row=10, max_row=9 + len(channels) - 1)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    dash.add_chart(chart, "D9")
    dash.conditional_formatting.add(f"B10:B{9+len(channels)-1}", ColorScaleRule(start_type="min", start_color="E8EEF5", mid_type="percentile", mid_value=50, mid_color="8AA4C4", end_type="max", end_color="1E3A5F"))
    dash["A20"] = "Built by Chitrang"
    dash.column_dimensions["A"].width = 24
    dash.sheet_view.showGridLines = False
    wb.save(ROOT / "excel" / "online-news-popularity-analytics.xlsx")


def write_powerbi(view: pd.DataFrame) -> None:
    csv_dir = ROOT / "powerbi" / "csv"
    csv_dir.mkdir(parents=True, exist_ok=True)
    view.to_csv(csv_dir / "fact_articles.csv", index=False)
    channels = pd.DataFrame({"channel": sorted(view["channel"].unique())})
    channels.insert(0, "channel_key", range(1, len(channels) + 1))
    channels.to_csv(csv_dir / "dim_channel.csv", index=False)
    days = pd.DataFrame({"day_type": ["weekday", "weekend"]})
    days.insert(0, "day_key", [1, 2])
    days.to_csv(csv_dir / "dim_day.csv", index=False)
    (ROOT / "powerbi" / "measures.dax").write_text("""# News measures
# Author: Chitrang

Articles = COUNTROWS ( fact_articles )
Shares = SUM ( fact_articles[shares] )
Median Shares = MEDIAN ( fact_articles[shares] )
Popular Articles = CALCULATE ( [Articles], fact_articles[popular] = 1 )
Popular Rate = DIVIDE ( [Popular Articles], [Articles] )
Weekend Articles = CALCULATE ( [Articles], fact_articles[day_type] = "weekend" )
Weekend Popular Rate = CALCULATE ( [Popular Rate], fact_articles[day_type] = "weekend" )
Weekday Popular Rate = CALCULATE ( [Popular Rate], fact_articles[day_type] = "weekday" )
Weekend Lift = [Weekend Popular Rate] - [Weekday Popular Rate]
Average Title Words = AVERAGE ( fact_articles[n_tokens_title] )
Average Content Words = AVERAGE ( fact_articles[n_tokens_content] )
Share of Articles = DIVIDE ( [Articles], CALCULATE ( [Articles], ALLSELECTED ( fact_articles ) ) )
Channel Rank = RANKX ( ALLSELECTED ( dim_channel ), [Median Shares], , DESC, DENSE )
""", encoding="utf-8")
    (ROOT / "powerbi" / "theme.json").write_text(json.dumps({"name": "Chitrang News", "dataColors": ["#1E3A5F", "#C2410C", "#0F6E56", "#7A1F2B", "#B45309", "#334155"], "background": "#F4F7FB", "foreground": "#142033", "tableAccent": "#1E3A5F"}, indent=2), encoding="utf-8")
    (ROOT / "powerbi" / "NewsPopularity.pbip").write_text(json.dumps({"version": "1.0", "artifacts": [{"report": {"path": "NewsPopularity.Report"}}], "settings": {}}, indent=2), encoding="utf-8")
    report = ROOT / "powerbi" / "NewsPopularity.Report"
    model = ROOT / "powerbi" / "NewsPopularity.SemanticModel"
    (report / "definition" / "pages").mkdir(parents=True, exist_ok=True)
    (model / "definition" / "tables").mkdir(parents=True, exist_ok=True)
    (report / "definition.pbir").write_text(json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": "../NewsPopularity.SemanticModel"}}}, indent=2), encoding="utf-8")
    (model / "definition.pbism").write_text(json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.0", "settings": {}}, indent=2), encoding="utf-8")
    (model / "definition" / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1567\n\n\tmodel Model\n\t\tculture: en-US\n\t\tdefaultPowerBIDataSourceVersion: powerBI_V3\n", encoding="utf-8")
    (model / "definition" / "model.tmdl").write_text("model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\nref table fact_articles\nref table dim_channel\nref table dim_day\n", encoding="utf-8")

    def table_tmdl(name, columns, csv_name):
        lines = [f"table {name}", ""]
        for col, dtype in columns:
            lines += [f"\tcolumn {col}", f"\t\tdataType: {dtype}", f"\t\tsourceColumn: {col}", ""]
        path = str(csv_dir / csv_name).replace("\\", "\\\\")
        lines += [f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =", "\t\t\tlet", f'\t\t\t\tSource = Csv.Document(File.Contents("{path}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),', "\t\t\t\tPromoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true])", "\t\t\tin", "\t\t\t\tPromoted", ""]
        return "\n".join(lines)

    (model / "definition" / "tables" / "fact_articles.tmdl").write_text(table_tmdl("fact_articles", [("article_id", "int64"), ("channel", "string"), ("day_type", "string"), ("n_tokens_title", "double"), ("n_tokens_content", "double"), ("num_videos", "double"), ("shares", "int64"), ("popular", "int64")], "fact_articles.csv") + "\n\tmeasure Articles = COUNTROWS(fact_articles)\n\tmeasure Popular Rate = DIVIDE(CALCULATE(COUNTROWS(fact_articles), fact_articles[popular] = 1), COUNTROWS(fact_articles))\n", encoding="utf-8")
    (model / "definition" / "tables" / "dim_channel.tmdl").write_text(table_tmdl("dim_channel", [("channel_key", "int64"), ("channel", "string")], "dim_channel.csv"), encoding="utf-8")
    (model / "definition" / "tables" / "dim_day.tmdl").write_text(table_tmdl("dim_day", [("day_key", "int64"), ("day_type", "string")], "dim_day.csv"), encoding="utf-8")
    (model / "definition" / "relationships.tmdl").write_text("relationship channel\n\tfromColumn: fact_articles.channel\n\ttoColumn: dim_channel.channel\n\nrelationship day\n\tfromColumn: fact_articles.day_type\n\ttoColumn: dim_day.day_type\n", encoding="utf-8")
    pages = report / "definition" / "pages"
    (pages / "pages.json").write_text(json.dumps({"pageOrder": ["executive", "deepdive", "details"], "activePageName": "executive"}, indent=2), encoding="utf-8")
    for name, display in (("executive", "Executive Summary"), ("deepdive", "Deep Dive"), ("details", "Details")):
        page_dir = pages / name
        page_dir.mkdir(exist_ok=True)
        (page_dir / "page.json").write_text(json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.0.0/schema.json", "name": name, "displayName": display, "displayOption": "FitToPage", "height": 720, "width": 1280}, indent=2), encoding="utf-8")
    (report / "definition" / "version.json").write_text(json.dumps({"version": "2.0.0"}, indent=2), encoding="utf-8")
    (report / "definition" / "report.json").write_text(json.dumps({"themeCollection": {"baseTheme": {"name": "CY24SU10"}}}, indent=2), encoding="utf-8")
    (ROOT / "powerbi" / "BUILD_GUIDE.md").write_text("""# Power BI build guide

Author: Chitrang

This package is generated and NOT verified. Open `NewsPopularity.pbip` in Power BI Desktop and save a `.pbix` yourself. No `.pbix` file is included.

The source file has no publication date. Use day_type for the weekend comparison.

## Relationships

- fact_articles[channel] to dim_channel[channel]
- fact_articles[day_type] to dim_day[day_type]

## Executive Summary

Cards: Articles, Popular Rate, Median Shares, Weekend Lift. Bar chart of channel and median shares. Slicers: channel, day_type.

## Deep Dive

Matrix of channel and day_type with articles, median shares and popular rate.

## Details

Table of article_id, channel, day_type, shares, popular.
""", encoding="utf-8")


def main() -> None:
    df = load()
    info = insights(df)
    view = df[["article_id", "channel", "day_type", "n_tokens_title", "n_tokens_content", "num_videos", "shares", "popular"]].copy()
    view.to_csv(ROOT / "data" / "clean" / "news_articles_clean.csv", index=False)
    (ROOT / "docs" / "insights.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    write_dictionary(df)
    write_excel(view)
    write_powerbi(view)
    payload = {
        "rows": view.to_dict(orient="records"),
        "insights": {key: info[key] for key in ["rows", "median_shares", "popular_rate", "weekend_popular", "weekday_popular", "weekend_median", "weekday_median", "socmed_median", "world_median", "model_auc", "video_median", "no_video_median"]},
    }
    (ROOT / "dashboard" / "data" / "articles.json").write_text(json.dumps(payload), encoding="utf-8")
    print(json.dumps({k: info[k] for k in ["rows", "popular_rate", "weekend_popular", "weekday_popular", "model_auc", "socmed_median", "world_median"]}, indent=2))


if __name__ == "__main__":
    main()
