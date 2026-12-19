# Editorial reach | Power BI

Author: Chitrang

Open [News.pbix](News.pbix) in Power BI Desktop. The data snapshot is embedded. No refresh or sign-in is required to explore it locally.

Article sharing   /   Popular = at least 1,400 shares   /   Differences are observational, not publishing effects.

- **Executive Summary**: filter the four cards and two charts using the three dropdowns. Select a chart mark to cross-filter.
- **Deep Dive**: compare the distributions and use the segment table to inspect the underlying groups.
- **Details**: filter and sort individual records. Filters are local to each page.

## Validation

Saved with Power BI Desktop and reopened as a PBIX. Checked all three page views, the embedded model, and 12 DAX measures against independent aggregations of the analysis records, overall and in each of 3 dimension filters. Filter definitions, DAX queries and expected results are in [checks.json](checks.json). Displayed values can be rounded.

SHA-256: `047ff8eaa1bdd73cd593bf5891de9a211944fd0654504fc57c6f8c2027d45706`

## Measures and full-sample values

- **Popular rate**: `AVERAGE(Activity[Hit flag])` — 0.533599
- **Articles**: `COUNTROWS(Activity)` — 39,644
- **Median shares**: `MEDIAN(Activity[Share count])` — 1,400
- **Popular articles**: `SUM(Activity[Hit flag])` — 21,154
- **Total shares**: `SUM(Activity[Share count])` — 134,606,452
- **Average shares**: `AVERAGE(Activity[Share count])` — 3,395.380184
- **Total videos**: `SUM(Activity[Videos])` — 49,550
- **Videos per article**: `AVERAGE(Activity[Videos])` — 1.249874
- **Mean headline words**: `AVERAGE(Activity[Title words])` — 10.398749
- **Mean body words**: `AVERAGE(Activity[Body words])` — 546.514731
- **Peak shares**: `MAX(Activity[Share count])` — 843,300
- **Section count**: `DISTINCTCOUNT(Activity[Section])` — 7

## Editable project

The [News.pbip](News.pbip) here is the source for this report. The original scaffold one directory up is separate. The csv folder is a snapshot. To refresh on another computer, update the local File.Contents paths in Power Query or the source TMDL tables to that folder, then use Home → Refresh. Rebuilding the repository's original analysis does not overwrite this release.
