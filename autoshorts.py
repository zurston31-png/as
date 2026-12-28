"""Daily trending YouTube Shorts: research -> script -> voice -> footage -> render -> upload.

Free parts: YouTube Data API, Pixabay, Kokoro voice, ffmpeg. Paid part: one Claude call per video.
Env: ANTHROPIC_API_KEY, PIXABAY_API_KEY, YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
"""
import argparse
import asyncio
import datetime as dt
import functools
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

import anthropic
import edge_tts
import requests
from pydantic import BaseModel

STATE = Path(__file__).with_name("posted.json")
# first voice that returns audio wins; edge-tts sometimes returns nothing for a voice
VOICES = ["en-US-ChristopherNeural", "en-US-GuyNeural"]
YT = "https://www.googleapis.com/youtube/v3"


# ---------- YouTube ----------

def yt_token():
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["YT_CLIENT_ID"].strip(),
        "client_secret": os.environ["YT_CLIENT_SECRET"].strip(),
        # tolerate pasting the whole "YT_REFRESH_TOKEN = 1//..." line
        "refresh_token": os.environ["YT_REFRESH_TOKEN"].split("=")[-1].strip(),
        "grant_type": "refresh_token",
    }, timeout=30)
    if not r.ok:  # Google's body says which value is wrong (invalid_client vs invalid_grant)
        raise SystemExit(f"YouTube login failed: {r.status_code} {r.text}")
    return r.json()["access_token"]


def trending(token, niche, days=14, long=False):
    """Recent Shorts (or 4 min+ videos if long) in the niche, ranked by views relative to channel size (outlier score)."""
    h = {"Authorization": f"Bearer {token}"}
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    items = []
    # each search costs 100 quota units; long days also spend ~9,600 on uploads, so stay at 2 searches
    for length in (["medium", "long"] if long else ["short"]):  # medium = 4-20 min, long = 20 min+
        found = requests.get(f"{YT}/search", headers=h, timeout=30, params={
            "part": "snippet", "q": niche, "type": "video", "videoDuration": length,
            "order": "viewCount", "publishedAfter": since, "maxResults": 25,
        })
        found.raise_for_status()
        items += found.json()["items"]
    if not items:
        return []
    ids = ",".join(i["id"]["videoId"] for i in items)
    stats = requests.get(f"{YT}/videos", headers=h, timeout=30,
                         params={"part": "statistics", "id": ids}).json()["items"]
    views = {v["id"]: int(v["statistics"].get("viewCount", 0)) for v in stats}
    chan_ids = ",".join({i["snippet"]["channelId"] for i in items})
    chans = requests.get(f"{YT}/channels", headers=h, timeout=30,
                         params={"part": "statistics", "id": chan_ids}).json()["items"]
    subs = {c["id"]: int(c["statistics"].get("subscriberCount", 0)) for c in chans}
    return rank([{
        "id": i["id"]["videoId"],
        "title": i["snippet"]["title"],
        "views": views.get(i["id"]["videoId"], 0),
        "subs": subs.get(i["snippet"]["channelId"], 0),
    } for i in items])


def own_performance(token, state, min_age_days=2):
    """Views of our own uploads that are old enough to judge, best first."""
    cutoff = str(dt.date.today() - dt.timedelta(days=min_age_days))
    posted = {p["youtube_id"]: p["title"] for p in state if p.get("youtube_id") and p["date"] <= cutoff}
    ids, views = list(posted), {}
    for i in range(0, len(ids), 50):  # 1 quota unit per 50 videos
        r = requests.get(f"{YT}/videos", headers={"Authorization": f"Bearer {token}"}, timeout=30,
                         params={"part": "statistics,contentDetails", "id": ",".join(ids[i:i + 50])})
        r.raise_for_status()
        views.update({v["id"]: (int(v["statistics"].get("viewCount", 0)), is_long(v["contentDetails"]["duration"]))
                      for v in r.json()["items"]})
    return sorted(({"title": posted[i], "views": n, "long": lg} for i, (n, lg) in views.items()),
                  key=lambda v: -v["views"])


def is_long(iso_duration):
    """True for videos of 3 minutes or more (Shorts are shorter), from YouTube's PT#H#M#S."""
    m = re.fullmatch(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso_duration)
    return bool(m) and int(m[1] or 0) * 60 + int(m[2] or 0) >= 3


def rank(videos):
    for v in videos:
        v["score"] = round(v["views"] / max(v["subs"], 1000), 1)  # floor so tiny channels don't explode the score
    return sorted(videos, key=lambda v: v["score"], reverse=True)


def upload(token, path, script, privacy):
    meta = {
        "snippet": {"title": script.title[:100], "description": script.description,
                    "tags": script.tags[:15], "categoryId": "28"},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False,
                   "containsSyntheticMedia": True},
    }
    start = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos",
        params={"uploadType": "resumable", "part": "snippet,status"},
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "X-Upload-Content-Type": "video/mp4"},
        data=json.dumps(meta), timeout=60)
    if not start.ok:  # YouTube's body names the reason (uploadLimitExceeded, quotaExceeded, invalid title...)
        raise RuntimeError(f"YouTube rejected upload: {start.status_code} {start.text[:500]}")
    with open(path, "rb") as f:
        done = requests.put(start.headers["Location"], data=f, timeout=600,
                            headers={"Content-Type": "video/mp4"})
    done.raise_for_status()
    return done.json()["id"]


# ---------- Script (Claude) ----------

SHORT_RULES = """- 100-120 spoken words in 8-12 lines. The first line is the hook: a concrete, surprising detail.
- title under 70 characters; description of 1-2 sentences ending with 3-4 hashtags including #shorts; 5-10 tags."""
LONG_RULES = """- A deep dive on ONE specific subject our audience already loves (see the Shorts that did best
  below: expand one of those into a full video), told in 5-7 chapters. Not a generic list of facts.
- 900-1200 spoken words (6-8 minutes) in 45-65 lines of 1-3 sentences each (one stock clip plays per line).
- COLD OPEN: half our viewers leave in the first 26 seconds, so the first 2-3 lines state the single most
  shocking fact of the video immediately and promise something even stranger later. Never open with
  "In this video", a greeting, background, or a slow build-up.
- Every chapter is a self-contained surprise that rewards watching; save the strangest for last.
  No "smash the like button" filler, no recap.
- chapter: on the FIRST line of each chapter set a short chapter name (e.g. "What Is a Black Hole?");
  leave it "" on every other line. The first line must have a chapter (name it after its fact, not "Intro").
- title under 70 characters that STARTS with the searchable subject people type (e.g. "Pluto", "Saturn's
  Rings", "Black Holes") followed by a specific, surprising promise
  (e.g. "Pluto's Frozen Heart Is Alive, and We Still Don't Know Why"), never "N facts/mysteries" or
  "Space Facts So Strange..."; thumbnail_text: 2-4 punchy words for the thumbnail, different from the
  title (e.g. "IT'S MOVING"); description of 3-5 sentences ending
  with 3-4 hashtags (chapter timestamps are added automatically); 10-15 tags."""


class Line(BaseModel):
    text: str
    footage_query: str
    chapter: str = ""


class Script(BaseModel):
    source_video_id: str
    title: str
    thumbnail_text: str = ""
    description: str
    tags: list[str]
    lines: list[Line]


def write_script(niche, videos, used_ids, recent_titles=(), long=False, performance=()):
    pool = [v for v in videos if v["id"] not in used_ids][:12]
    if not pool:
        return None
    kind = "8-10 minute YouTube videos" if long else "~45-second YouTube Shorts"
    perf = [{"title": v["title"], "views": v["views"]} for v in performance if v.get("long", False) == long]
    shorts_best = [v["title"] for v in performance if not v.get("long", False)][:10]
    perf_block = (f"- Our best {'long videos' if long else 'Shorts'} so far (model new ones on these): "
                  f"{json.dumps(perf[:8])}\n"
                  f"- Our worst (avoid these kinds of topics and titles): {json.dumps(perf[-8:])}\n"
                  if len(perf) >= 10 else "")
    if long:
        perf_block += f"- Shorts that did best (topics our audience already loves): {json.dumps(shorts_best)}\n"
    rules = LONG_RULES if long else SHORT_RULES
    prompt = f"""You write {kind} for a channel about {niche}.
These videos are breaking out right now (score = views divided by channel subscribers):
{json.dumps(pool, indent=1)}

Pick ONE and write an original video on the same topic or angle, not a copy of its title.
The channel already posted these. Pick a clearly DIFFERENT subject from all of them (not the same object, event or fact in new words):
{json.dumps(list(recent_titles), indent=1)}
{rules}
- WHAT WORKS ON THIS CHANNEL (from our own view counts): strange, extreme cosmic objects and unsolved
  mysteries (rogue planets, vanishing stars, signals that never came back, mind-bending scale).
  What flops: stories about people or history, astronaut body/life topics, and "how/why" explainers.
  Best so far: strange planets and moons in our own solar system (Pluto's frozen heart, Saturn raining
  its rings, Enceladus spraying its ocean) and sky events viewers can see soon (meteor showers).
  Weaker: distant abstract cosmology (shape of the universe, oldest light).
  Titles: short, one surprising claim about an object; no person's name, no "How"/"Why" opener.
{perf_block}- Only state facts that are well established. Use no numbers you are unsure of.
- footage_query: 2-4 plain words that find matching stock footage on Pixabay (e.g. "galaxy stars", "sun surface").
- source_video_id: the id of the video you picked."""
    resp = anthropic.Anthropic().messages.parse(
        model="claude-opus-5-5",
        max_tokens=16000,
        messages=[{"role": "user", "content": prompt}],
        output_format=Script,
    )
    if resp.stop_reason == "refusal":
        return None
    return resp.parsed_output


# ---------- Voice, footage, render ----------

KOKORO_VOICE = "bm_george"  # free British narrator, picked by the channel owner


def speak(lines, out_dir):
    """Kokoro (George) for the whole video; free edge-tts if Kokoro can't run."""
    try:
        return speak_kokoro(lines, out_dir)
    except Exception as e:  # e.g. model download failed: keep making videos
        print("Kokoro failed, using backup voice:", e)
        return speak_edge(lines, out_dir)


@functools.cache
def kokoro_pipeline():
    from kokoro import KPipeline  # heavy import (torch), only when speaking
    return KPipeline(lang_code="b", repo_id="hexgrad/Kokoro-82M")  # "b" = British English


def speak_kokoro(lines, out_dir):
    import numpy as np
    import soundfile as sf
    paths = []
    for i, line in enumerate(lines):
        audio = np.concatenate([chunk[2] for chunk in kokoro_pipeline()(line, voice=KOKORO_VOICE, speed=1.05)])
        p = out_dir / f"line{i}.wav"
        sf.write(p, audio, 24000)
        paths.append(p)
    return paths


def speak_edge(lines, out_dir):
    async def run():
        paths = []
        for i, line in enumerate(lines):
            p = out_dir / f"line{i}.mp3"
            for voice in VOICES:
                try:
                    await edge_tts.Communicate(line, voice, rate="+10%").save(str(p))
                    break
                except edge_tts.exceptions.NoAudioReceived:
                    print(f"no audio from {voice}, trying next voice")
            else:
                raise RuntimeError("no voice returned audio")
            paths.append(p)
        return paths
    return asyncio.run(run())


def find_clip(query, out_path, skip, vertical=True):
    r = requests.get("https://pixabay.com/api/videos/", timeout=30, params={
        "key": os.environ["PIXABAY_API_KEY"], "q": query, "per_page": 20, "safesearch": "true"})
    r.raise_for_status()
    time.sleep(0.7)  # Pixabay allows 100 requests a minute; long videos need ~60+
    hits = [h for h in r.json()["hits"] if h["id"] not in skip and h["videos"]["large"]["url"]]
    # Pixabay has no orientation filter: prefer the wanted orientation, render() crops the rest
    hits.sort(key=lambda h: (h["videos"]["large"]["height"] > h["videos"]["large"]["width"]) != vertical)
    if not hits:
        return None
    hit = hits[0]
    out_path.write_bytes(requests.get(hit["videos"]["large"]["url"], timeout=120).content)
    skip.add(hit["id"])
    return hit["user"]


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout)


def srt_time(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def captions(lines, durations, words_per_caption=4):
    """SRT with short chunks; each line's time is split by word count."""
    out, t, n = [], 0.0, 1
    for text, d in zip(lines, durations):
        words = text.split()
        chunks = [words[i:i + words_per_caption] for i in range(0, len(words), words_per_caption)]
        for chunk in chunks:
            span = d * len(chunk) / len(words)
            out.append(f"{n}\n{srt_time(t)} --> {srt_time(t + span)}\n{' '.join(chunk).upper()}\n")
            t, n = t + span, n + 1
    return "\n".join(out)


def chapter_list(lines, durations):
    """YouTube chapter timestamps ("0:00 Intro") from each chapter's first line."""
    out, t = [], 0.0
    for line, d in zip(lines, durations):
        if line.chapter:
            out.append(f"{int(t // 60)}:{int(t % 60):02} {line.chapter}")
        t += d
    return "\n".join(out)


def make_thumbnail(video, text, work):
    """1280x720 JPEG: a vivid frame a third of the way in, with big outlined text."""
    (work / "thumb.txt").write_text(text.upper())
    out = work / "thumb.jpg"
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    ff("-ss", f"{duration(video) / 3:.2f}", "-i", str(video), "-frames:v", "1", "-vf",
       "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,eq=saturation=1.4:contrast=1.15,"
       f"drawtext=fontfile={font}:textfile={work / 'thumb.txt'}:fontcolor=yellow:fontsize=130:"
       "borderw=10:bordercolor=black:x=(w-text_w)/2:y=h-text_h-70", "-q:v", "2", str(out))
    return out


def set_thumbnail(token, video_id, path):
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set",
                      params={"videoId": video_id}, data=path.read_bytes(), timeout=60,
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "image/jpeg"})
    if not r.ok:
        raise RuntimeError(f"{r.status_code} {r.text[:300]}")


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def render(segments, out_path, work, w=1080, h=1920):
    """segments: [(clip_path, audio_path, text)] -> w x h mp4 with burned captions."""
    durs = [duration(a) for _, a, _ in segments]
    parts = []
    for i, ((clip, _, _), d) in enumerate(zip(segments, durs)):
        part = work / f"part{i}.mp4"
        ff("-stream_loop", "-1", "-i", str(clip), "-t", f"{d:.3f}", "-an",
           "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=30,setsar=1",
           "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(part))
        parts.append(part)
    (work / "v.txt").write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    (work / "a.txt").write_text("".join(f"file '{Path(a).resolve()}'\n" for _, a, _ in segments))
    ff("-f", "concat", "-safe", "0", "-i", str(work / "v.txt"), "-c", "copy", str(work / "video.mp4"))
    ff("-f", "concat", "-safe", "0", "-i", str(work / "a.txt"), "-c:a", "aac", str(work / "audio.m4a"))
    (work / "subs.srt").write_text(captions([t for _, _, t in segments], durs))
    size = 16 if h > w else 11  # landscape: smaller subtitle-style captions
    style = f"FontName=DejaVu Sans,FontSize={size},Bold=1,Outline=3,Shadow=0,Alignment=2,MarginV=25"
    ff("-i", str(work / "video.mp4"), "-i", str(work / "audio.m4a"),
       "-vf", f"subtitles={work / 'subs.srt'}:force_style='{style}'",
       "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac",
       "-shortest", str(out_path))


# ---------- Main ----------

def make_one(token, niche, videos, state, privacy, out_dir, long=False, performance=()):
    script = write_script(niche, videos, {p["source"] for p in state}, [p["title"] for p in state[-60:]],
                          long, performance)
    if not script:
        return None
    work = Path(tempfile.mkdtemp())
    texts = [l.text for l in script.lines]
    audios = speak(texts, work)
    used, credits, segments = set(), set(), []
    for i, (line, audio) in enumerate(zip(script.lines, audios)):
        clip = work / f"clip{i}.mp4"
        who = (find_clip(line.footage_query, clip, used, not long)
               or find_clip(niche, clip, used, not long))
        if not who:
            raise RuntimeError(f"no footage for {line.footage_query!r}")
        credits.add(who)
        segments.append((clip, audio, line.text))
    if long:
        script.description += "\n\n" + chapter_list(script.lines, [duration(a) for a in audios])
    script.description += f"\n\nFootage: Pixabay ({', '.join(sorted(credits))}). Voice: AI."
    out = out_dir / f"{dt.date.today()}-{script.source_video_id}.mp4"
    render(segments, out, work, *((1920, 1080) if long else (1080, 1920)))
    video_id = upload(token, out, script, privacy) if privacy != "none" else None
    if long:
        thumb = make_thumbnail(out, script.thumbnail_text or " ".join(script.title.split()[:3]), work)
        if video_id:
            try:
                set_thumbnail(token, video_id, thumb)
            except Exception as e:  # custom thumbnails need a phone-verified channel
                print("thumbnail not set:", e)
    state.append({"date": str(dt.date.today()), "source": script.source_video_id,
                  "title": script.title, "youtube_id": video_id})
    STATE.write_text(json.dumps(state, indent=1))
    print(f"made {out}" + (f" -> https://youtu.be/{video_id}" if video_id else " (not uploaded)"))
    return video_id


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--niche", default="space universe facts")
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--privacy", default="public", choices=["public", "unlisted", "private", "none"],
                    help="'none' renders without uploading")
    ap.add_argument("--out", default="out")
    ap.add_argument("--long", action="store_true", help="8-10 minute landscape video instead of a Short")
    a = ap.parse_args()
    out_dir = Path(a.out)
    out_dir.mkdir(exist_ok=True)
    state = json.loads(STATE.read_text()) if STATE.exists() else []
    token = yt_token()
    videos = trending(token, a.niche, days=30 if a.long else 14, long=a.long)  # long videos trend slower
    print("trending:", *[f"  {v['score']:>6}x  {v['title']}" for v in videos[:8]], sep="\n")
    try:
        performance = own_performance(token, state)
        print("our best:", *[f"  {v['views']:>5}  {v['title']}" for v in performance[:5]], sep="\n")
    except Exception as e:  # stats are a bonus; never block making videos
        print("could not read our own stats:", e)
        performance = []
    failures = 0
    for _ in range(a.count):
        try:
            make_one(token, a.niche, videos, state, a.privacy, out_dir, a.long, performance)
        except Exception as e:  # one bad video shouldn't stop the rest
            print("failed:", e)
            failures += 1
    if failures:  # red run, so GitHub emails the owner
        raise SystemExit(f"{failures} of {a.count} videos failed")


if __name__ == "__main__":
    main()
