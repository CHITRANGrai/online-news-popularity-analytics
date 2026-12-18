# Power BI build guide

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
