"""TubeIQ: a small vidIQ-style YouTube research CLI (uses the same YouTube login as autoshorts).

python tubeiq.py outliers "space facts"     # recent videos beating their channel size
python tubeiq.py keyword "space facts"      # demand vs competition score
python tubeiq.py seo VIDEO_ID               # SEO checklist + score for one video
python tubeiq.py channel CHANNEL_ID         # channel stats + top recent videos
"""
import argparse
import re

import requests

from autoshorts import YT, rank, trending, yt_token


def get(token, path, **params):
    r = requests.get(f"{YT}/{path}", headers={"Authorization": f"Bearer {token}"}, params=params, timeout=30)
    r.raise_for_status()
    return r.json()["items"]


def keyword_score(views, subs):
    """0-100: high when top videos get many views (demand) from small channels (low competition)."""
    if not views:
        return 0
    demand = sum(views) / len(views)
    competition = max(sum(subs) / len(subs), 1000)
    return min(100, round(20 * (demand / competition) ** 0.5))


def seo_checks(snip, keyword=None):
    title, desc, tags = snip["title"], snip.get("description", ""), snip.get("tags", [])
    kw = (keyword or (tags[0] if tags else title.split()[0])).lower()
    checks = {
        "title 30-70 chars": 30 <= len(title) <= 70,
        "keyword in title": kw in title.lower(),
        "keyword early in description": kw in desc[:200].lower(),
        "description 250+ chars": len(desc) >= 250,
        "5+ tags": len(tags) >= 5,
        "has hashtags": bool(re.search(r"#\w", desc)),
        "has timestamps/chapters": bool(re.search(r"\b\d{1,2}:\d{2}\b", desc)),
    }
    return checks, round(100 * sum(checks.values()) / len(checks))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["outliers", "keyword", "seo", "channel"])
    p.add_argument("arg")
    p.add_argument("--keyword")
    p.add_argument("--long", action="store_true", help="outliers: 4 min+ videos instead of Shorts")
    a = p.parse_args()
    t = yt_token()

    if a.cmd == "outliers":
        for v in trending(t, a.arg, long=a.long)[:15]:
            print(f"{v['score']:>7}x  {v['views']:>10,} views  {v['subs']:>9,} subs  {v['title']}  https://youtu.be/{v['id']}")
    elif a.cmd == "keyword":
        found = get(t, "search", part="snippet", q=a.arg, type="video", order="relevance", maxResults=20)
        ids = ",".join(i["id"]["videoId"] for i in found)
        vids = get(t, "videos", part="statistics,snippet", id=ids)
        chans = get(t, "channels", part="statistics", id=",".join({v["snippet"]["channelId"] for v in vids}))
        subs = {c["id"]: int(c["statistics"].get("subscriberCount", 0)) for c in chans}
        views = [int(v["statistics"].get("viewCount", 0)) for v in vids]
        csubs = [subs.get(v["snippet"]["channelId"], 0) for v in vids]
        print(f"Keyword score: {keyword_score(views, csubs)}/100")
        print(f"Avg views of top results: {sum(views) // max(len(views), 1):,}   avg channel subs: {sum(csubs) // max(len(csubs), 1):,}")
        tags = {}
        for v in vids:
            for tag in v["snippet"].get("tags", []):
                tags[tag.lower()] = tags.get(tag.lower(), 0) + 1
        print("Related tags:", ", ".join(sorted(tags, key=tags.get, reverse=True)[:20]))
    elif a.cmd == "seo":
        v = get(t, "videos", part="snippet,statistics", id=a.arg)
        if not v:
            raise SystemExit("Video not found")
        checks, score = seo_checks(v[0]["snippet"], a.keyword)
        print(f"{v[0]['snippet']['title']}\nSEO score: {score}/100")
        for name, ok in checks.items():
            print(("  ✓ " if ok else "  ✗ ") + name)
    else:
        c = get(t, "channels", part="snippet,statistics,contentDetails", id=a.arg)
        if not c:
            raise SystemExit("Channel not found")
        s = c[0]["statistics"]
        print(f"{c[0]['snippet']['title']}: {int(s.get('subscriberCount', 0)):,} subs, "
              f"{int(s['viewCount']):,} views, {s['videoCount']} videos")
        uploads = c[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        ids = ",".join(i["contentDetails"]["videoId"] for i in get(t, "playlistItems", part="contentDetails", playlistId=uploads, maxResults=25))
        vids = rank([{"id": v["id"], "title": v["snippet"]["title"], "views": int(v["statistics"].get("viewCount", 0)),
                      "subs": int(s.get("subscriberCount", 0))} for v in get(t, "videos", part="snippet,statistics", id=ids)])
        print("Best of last 25 uploads:")
        for v in vids[:10]:
            print(f"  {v['views']:>10,} views  {v['title']}  https://youtu.be/{v['id']}")


if __name__ == "__main__":
    main()
