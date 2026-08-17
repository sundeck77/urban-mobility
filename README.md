# CityLife -- Urban Mobility Research Tool

Analyzes Reddit discussions about urban transportation and congestion patterns across major cities. Produces data visualizations of commuter sentiment, transit usage patterns, and congestion hotspots.

## Cities Covered

- Berlin (BVG, S-Bahn, cycling infrastructure)
- New York (MTA, subway delays, bike lanes)
- London (TfL, congestion charge, cycling)
- Tokyo (JR, Metro, commuter density)
- Amsterdam (cycling infrastructure, tram network)

## Features

- Subreddit scanner: reads transit-related posts from city subreddits
- Sentiment analysis: tracks commuter frustration over time
- Congestion heatmaps: visualizes reported congestion by time of day
- Mode share analysis: bicycle vs car vs transit discussion ratios
- Weekly digest: automated summary of urban mobility discussions

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Add your Reddit API credentials to .env
python citylife.py --city berlin --days 30
```

## Data Sources

Reddit subreddits: r/berlin, r/nyc, r/london, r/tokyo, r/Amsterdam, r/urbanplanning, r/transit, r/bicycling, r/fuckcars, r/commuting

## Output

Charts saved to `output/` directory:
- `{city}_sentiment_trend.png` -- commuter sentiment over time
- `{city}_congestion_heatmap.png` -- congestion reports by hour
- `{city}_mode_share.png` -- transport mode discussion ratios
- `weekly_digest.md` -- markdown summary for research review

## License

MIT
