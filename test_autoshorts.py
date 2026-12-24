"""Offline checks: ranking, captions, and a real ffmpeg render of synthetic clips."""
import subprocess
import tempfile
from pathlib import Path

from autoshorts import captions, duration, rank, render


def test_rank_by_outlier_score():
    vids = rank([
        {"id": "a", "title": "big channel", "views": 1_000_000, "subs": 2_000_000},
        {"id": "b", "title": "small channel", "views": 200_000, "subs": 5_000},
        {"id": "c", "title": "tiny channel", "views": 5_000, "subs": 10},
    ])
    assert [v["id"] for v in vids] == ["b", "c", "a"]
    assert vids[1]["score"] == 5.0  # subs floored at 1000


def test_captions_cover_full_audio():
    srt = captions(["one two three four five", "six"], [2.0, 1.0])
    assert srt.startswith("1\n00:00:00,000 --> 00:00:01,600\nONE TWO THREE FOUR\n")
    assert "00:00:02,000 --> 00:00:03,000\nSIX" in srt


import pytest


@pytest.mark.parametrize("w,h", [(1080, 1920), (1920, 1080)])
def test_render_with_audio(w, h):
    work = Path(tempfile.mkdtemp())
    segments = []
    for i, (size, secs) in enumerate([("1920x1080", 1.2), ("720x1280", 0.8)]):
        clip, audio = work / f"c{i}.mp4", work / f"a{i}.mp3"
        # clip shorter than its audio, so the loop path is exercised
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"testsrc=size={size}:rate=25:duration=0.5", str(clip)], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"sine=frequency=440:duration={secs}", str(audio)], check=True)
        segments.append((clip, audio, f"line number {i}"))
    out = work / "out.mp4"
    render(segments, out, work, w, h)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", str(out)],
                           capture_output=True, text=True, check=True).stdout.strip()
    assert probe == f"{w},{h}"
    assert abs(duration(out) - 2.0) < 0.25


def test_speak_falls_back_when_a_voice_returns_no_audio(monkeypatch):
    import edge_tts
    import autoshorts

    class FakeCommunicate:
        def __init__(self, text, voice, rate):
            self.voice = voice

        async def save(self, path):
            if self.voice == autoshorts.VOICES[0]:
                raise edge_tts.exceptions.NoAudioReceived("none")
            Path(path).write_bytes(b"mp3")

    monkeypatch.setattr(edge_tts, "Communicate", FakeCommunicate)
    paths = autoshorts.speak_edge(["hello"], Path(tempfile.mkdtemp()))
    assert paths[0].read_bytes() == b"mp3"


def test_chapter_list_uses_audio_time():
    from autoshorts import Line, chapter_list
    lines = [Line(text="a", footage_query="x", chapter="Intro"), Line(text="b", footage_query="x"),
             Line(text="c", footage_query="x", chapter="Black Holes")]
    assert chapter_list(lines, [30, 45.5, 10]) == "0:00 Intro\n1:15 Black Holes"


def test_speak_uses_backup_voice_when_kokoro_fails(monkeypatch):
    import autoshorts
    monkeypatch.setattr(autoshorts, "speak_kokoro", lambda *a: (_ for _ in ()).throw(RuntimeError("no model")))
    monkeypatch.setattr(autoshorts, "speak_edge", lambda lines, d: ["edge"])
    assert autoshorts.speak(["hi"], Path(".")) == ["edge"]


def test_own_performance_ranks_judged_uploads(monkeypatch):
    import autoshorts

    class R:
        def raise_for_status(self): pass
        def json(self): return {"items": [
            {"id": "a", "statistics": {"viewCount": "5"}, "contentDetails": {"duration": "PT45S"}},
            {"id": "b", "statistics": {"viewCount": "130"}, "contentDetails": {"duration": "PT9M5S"}}]}

    monkeypatch.setattr(autoshorts.requests, "get", lambda *a, **k: R())
    state = [{"date": "2000-01-01", "youtube_id": "a", "title": "A"},
             {"date": "2000-01-01", "youtube_id": "b", "title": "B"},
             {"date": "2999-01-01", "youtube_id": "c", "title": "too new"},
             {"date": "2000-01-01", "youtube_id": None, "title": "not uploaded"}]
    assert autoshorts.own_performance("t", state) == [{"title": "B", "views": 130, "long": True},
                                                       {"title": "A", "views": 5, "long": False}]


def test_is_long():
    from autoshorts import is_long
    assert is_long("PT9M21S") and is_long("PT1H2S") and is_long("PT3M")
    assert not is_long("PT45S") and not is_long("PT2M59S")


def test_make_thumbnail_is_1280x720():
    from autoshorts import make_thumbnail
    work = Path(tempfile.mkdtemp())
    video = work / "v.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc=size=1920x1080:rate=25:duration=2", str(video)], check=True)
    thumb = make_thumbnail(video, "it's moving", work)
    size = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                           str(thumb)], capture_output=True, text=True, check=True).stdout.strip()
    assert size == "1280,720"
