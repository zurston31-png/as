from tubeiq import keyword_score, seo_checks


def test_keyword_score_prefers_small_competition():
    assert keyword_score([], []) == 0
    assert keyword_score([100_000] * 3, [5_000] * 3) > keyword_score([100_000] * 3, [5_000_000] * 3)
    assert keyword_score([10**9], [1]) == 100


def test_seo_checks():
    snip = {"title": "Space Facts That Will Blow Your Mind Tonight", "tags": ["space facts", "a", "b", "c", "d"],
            "description": "space facts you never knew. " * 10 + "#space 0:00 intro"}
    checks, score = seo_checks(snip)
    assert score == 100
    checks, score = seo_checks(snip, keyword="space")
    assert score == 100
