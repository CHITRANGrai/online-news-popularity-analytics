"""Write and execute the news popularity notebook."""
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parents[1]
nb = new_notebook()
nb.metadata["authors"] = [{"name": "Chitrang"}]
nb.cells = [
    new_markdown_cell("""# Online news popularity

Author: Chitrang

## Business problem

An editor needs to know which Mashable articles clear 1,400 shares, the median in this file, and whether weekend publishing changes that rate. The file has no publication date.

## Cleaning

Column names are stripped. A channel is assigned from the channel flags. Popular means shares of at least 1,400."""),
    new_code_cell("""import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

raw = pd.read_csv("data/raw/OnlineNewsPopularity.csv")
raw.columns = [col.strip() for col in raw.columns]
print(raw.shape, int(raw.isna().sum().sum()), raw["timedelta"].min(), raw["timedelta"].max())
df = pd.read_csv("data/clean/news_articles_clean.csv")
print(len(df), round(df["shares"].median(), 1), round(df["popular"].mean(), 4))
print(df.groupby("day_type")["popular"].agg(["count", "mean"]).round(4))
print(df.groupby("channel")["shares"].median().sort_values(ascending=False))"""),
    new_markdown_cell("## Model\n\nThe model predicts whether an article reaches 1,400 shares. Shares are not an input."),
    new_code_cell("""features = ["n_tokens_title", "n_tokens_content", "num_videos"]
# The build script uses a wider feature set. This notebook repeats the same holdout split on the cleaned flags plus content fields.
full = pd.read_csv("data/raw/OnlineNewsPopularity.csv")
full.columns = [col.strip() for col in full.columns]
full["popular"] = (full["shares"] >= 1400).astype(int)
cols = ["n_tokens_title", "n_tokens_content", "num_hrefs", "num_imgs", "num_videos", "num_keywords", "is_weekend", "data_channel_is_socmed", "data_channel_is_tech", "data_channel_is_world", "global_subjectivity", "title_sentiment_polarity", "kw_avg_avg"]
x_train, x_test, y_train, y_test = train_test_split(full[cols], full["popular"], test_size=0.25, random_state=42, stratify=full["popular"])
scaler = StandardScaler()
model = LogisticRegression(max_iter=500)
model.fit(scaler.fit_transform(x_train), y_train)
print(len(y_test), round(roc_auc_score(y_test, model.predict_proba(scaler.transform(x_test))[:, 1]), 4))
print("video median", full.loc[full["num_videos"] > 0, "shares"].median(), "no video", full.loc[full["num_videos"] == 0, "shares"].median())"""),
    new_markdown_cell("""## Business impact

Weekend publishing is the clearest split in this file. Social Media articles sit above World articles on median shares. The model can rank articles, and it is not accurate enough to be the only publishing rule."""),
]
path = ROOT / "notebooks" / "analysis.ipynb"
nbformat.write(nb, path)
client = NotebookClient(nb, timeout=180, kernel_name="python3")
client.execute()
nbformat.write(nb, path)
print("notebook written")
