# Data dictionary

Rows: 39,644
The file has no publication date. timedelta runs from 8 to 731 days before the 8 January 2015 acquisition.

| Column | Type | Meaning | Blank cells |
|---|---|---|---:|
| url | text | Article URL. Not used as a predictor. | 0 |
| timedelta | number | Days between publication and dataset acquisition on 8 January 2015. | 0 |
| channel | text | Data channel derived from the channel flags. Other means no channel flag is set. | 0 |
| day_type | text | weekend or weekday. | 0 |
| shares | integer | Social shares. | 0 |
| popular | integer | 1 when shares are at least 1,400, the file median. | 0 |
| n_tokens_title | number | Words in the title. | 0 |
| n_tokens_content | number | Words in the content. | 0 |
| num_imgs | number | Images in the article. | 0 |
| num_videos | number | Videos in the article. | 0 |
| num_hrefs | number | Links in the article. | 0 |
