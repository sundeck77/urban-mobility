#!/usr/bin/env python3
"""
CityLife -- Urban Mobility Research Tool

Scans Reddit for urban transportation discussions and produces
data visualizations of commuter sentiment and congestion patterns.
"""

import argparse
import os
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import praw
import seaborn as sns
from dotenv import load_dotenv
from textblob import TextBlob

load_dotenv()

CITY_SUBREDDITS = {
    "berlin": ["berlin", "berlincommuters", "germany"],
    "newyork": ["nyc", "newyorkcity", "nyccommuting"],
    "london": ["london", "ukcommuting", "tfl"],
    "tokyo": ["tokyo", "japanlife"],
    "amsterdam": ["Amsterdam", "thenetherlands"],
}

TRANSIT_KEYWORDS = [
    "commute", "traffic", "congestion", "transit", "subway", "metro",
    "bus", "tram", "bicycle", "cycling", "bike lane", "gridlock",
    "delay", "cancelled", "strike", "overcrowded", "rush hour",
    "parking", "road work", "construction", "detour", "accident",
    "s-bahn", "u-bahn", "bvg", "mta", "tfl", "jr line",
]

OUTPUT_DIR = Path("output")


def get_reddit():
    return praw.Reddit(
        client_id=os.getenv("REDDIT_CLIENT_ID"),
        client_secret=os.getenv("REDDIT_CLIENT_SECRET"),
        user_agent=os.getenv("REDDIT_USER_AGENT", "CityLife:1.0.0"),
    )


def scan_subreddit(reddit, subreddit_name, days=30, limit=500):
    """Scan a subreddit for transit-related posts."""
    sub = reddit.subreddit(subreddit_name)
    cutoff = datetime.utcnow() - timedelta(days=days)
    posts = []

    for post in sub.new(limit=limit):
        created = datetime.utcfromtimestamp(post.created_utc)
        if created < cutoff:
            continue

        text = f"{post.title} {post.selftext}".lower()
        if not any(kw in text for kw in TRANSIT_KEYWORDS):
            continue

        sentiment = TextBlob(post.title).sentiment.polarity

        hour = created.hour
        posts.append({
            "title": post.title,
            "created": created,
            "hour": hour,
            "day_of_week": created.strftime("%A"),
            "score": post.score,
            "num_comments": post.num_comments,
            "sentiment": sentiment,
            "subreddit": subreddit_name,
            "url": post.url,
        })

    return pd.DataFrame(posts)


def detect_transport_mode(title):
    title_lower = title.lower()
    if any(w in title_lower for w in ["bike", "bicycle", "cycling", "bike lane"]):
        return "bicycle"
    if any(w in title_lower for w in ["car", "traffic", "parking", "gridlock", "driving"]):
        return "car"
    if any(w in title_lower for w in ["subway", "metro", "bus", "tram", "train", "s-bahn", "u-bahn", "mta", "tfl"]):
        return "transit"
    return "other"


def plot_sentiment_trend(df, city):
    """Line chart of average daily sentiment."""
    if df.empty:
        return
    daily = df.groupby(df["created"].dt.date)["sentiment"].mean().reset_index()
    daily.columns = ["date", "sentiment"]

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(daily["date"], daily["sentiment"], color="#2196F3", linewidth=2)
    ax.axhline(y=0, color="#888", linestyle="--", alpha=0.5)
    ax.fill_between(daily["date"], daily["sentiment"], 0, alpha=0.15, color="#2196F3")
    ax.set_title(f"Commuter Sentiment Trend -- {city.title()}", fontsize=14)
    ax.set_xlabel("Date")
    ax.set_ylabel("Sentiment (negative < 0 < positive)")
    ax.tick_params(axis="x", rotation=45)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / f"{city}_sentiment_trend.png", dpi=150)
    plt.close()


def plot_congestion_heatmap(df, city):
    """Heatmap of post volume by hour and day of week."""
    if df.empty:
        return
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    pivot = df.pivot_table(index="day_of_week", columns="hour", aggfunc="size", fill_value=0)
    pivot = pivot.reindex(day_order)

    fig, ax = plt.subplots(figsize=(14, 5))
    sns.heatmap(pivot, cmap="YlOrRd", ax=ax, cbar_kws={"label": "Post count"})
    ax.set_title(f"Transit Discussion Heatmap -- {city.title()}", fontsize=14)
    ax.set_xlabel("Hour of Day")
    ax.set_ylabel("")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / f"{city}_congestion_heatmap.png", dpi=150)
    plt.close()


def plot_mode_share(df, city):
    """Pie chart of transport mode mentions."""
    if df.empty:
        return
    df["mode"] = df["title"].apply(detect_transport_mode)
    counts = df["mode"].value_counts()
    counts = counts[counts.index != "other"]
    if counts.empty:
        return

    colors = {"bicycle": "#4CAF50", "car": "#F44336", "transit": "#2196F3"}
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.pie(
        counts.values,
        labels=[m.title() for m in counts.index],
        colors=[colors.get(m, "#999") for m in counts.index],
        autopct="%1.1f%%",
        startangle=90,
    )
    ax.set_title(f"Transport Mode Discussion Share -- {city.title()}", fontsize=14)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / f"{city}_mode_share.png", dpi=150)
    plt.close()


def generate_digest(df, city):
    """Write a markdown weekly digest."""
    if df.empty:
        return "No transit discussions found for this period.\n"

    top_posts = df.nlargest(5, "score")
    avg_sentiment = df["sentiment"].mean()
    tone = "positive" if avg_sentiment > 0.05 else "negative" if avg_sentiment < -0.05 else "neutral"

    lines = [
        f"# {city.title()} -- Weekly Transit Digest",
        f"\n*Generated {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}*\n",
        f"**Posts analyzed:** {len(df)}",
        f"**Average sentiment:** {avg_sentiment:.3f} ({tone})",
        f"**Peak discussion hour:** {df['hour'].mode().iloc[0] if not df['hour'].mode().empty else 'N/A'}:00",
        f"\n## Top Posts\n",
    ]
    for _, row in top_posts.iterrows():
        lines.append(f"- [{row['title']}]({row['url']}) (score: {row['score']}, comments: {row['num_comments']})")

    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="CityLife -- Urban Mobility Research Tool")
    parser.add_argument("--city", required=True, choices=list(CITY_SUBREDDITS.keys()), help="City to analyze")
    parser.add_argument("--days", type=int, default=30, help="Number of days to scan (default: 30)")
    parser.add_argument("--limit", type=int, default=500, help="Max posts per subreddit (default: 500)")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(exist_ok=True)
    reddit = get_reddit()
    subreddits = CITY_SUBREDDITS[args.city]

    print(f"Scanning {len(subreddits)} subreddits for {args.city} transit data ({args.days} days)...")

    all_posts = []
    for sub_name in subreddits:
        print(f"  r/{sub_name}...", end=" ", flush=True)
        try:
            df = scan_subreddit(reddit, sub_name, days=args.days, limit=args.limit)
            print(f"{len(df)} transit posts")
            all_posts.append(df)
        except Exception as e:
            print(f"error: {e}")

    if not all_posts:
        print("No data collected.")
        return

    combined = pd.concat(all_posts, ignore_index=True)
    print(f"\nTotal: {len(combined)} transit-related posts")

    print("Generating visualizations...")
    plot_sentiment_trend(combined, args.city)
    plot_congestion_heatmap(combined, args.city)
    plot_mode_share(combined, args.city)

    digest = generate_digest(combined, args.city)
    digest_path = OUTPUT_DIR / "weekly_digest.md"
    digest_path.write_text(digest)

    print(f"Done. Output in {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
