from lab.canary import StickyRouter


def _find(r, pred):
    return next(f"s{i}" for i in range(10000) if pred(r.bucket(f"s{i}")))


def test_session_stays_after_percent_increase():
    r = StickyRouter()
    sid = _find(r, lambda b: 5 <= b < 25)
    r.set_percent(5)
    assert r.assign(sid) == "stable"
    r.set_percent(50)
    assert r.assign(sid) == "stable"          # không đổi bundle giữa chừng
    assert r.assign(_find(r, lambda b: 5 <= b < 25) + "x") in ("canary", "stable")


def test_abort_drains_canary_and_new_sessions_stable():
    r = StickyRouter()
    r.set_percent(100)
    r.assign("b"); r.assign("a")
    assert r.abort() == ["a", "b"]
    assert r.assign("a") == "canary"          # session cũ giữ cohort
    assert r.assign("new") == "stable"
    r.set_percent(100)
    assert r.assign("new2") == "stable"       # aborted vẫn chặn
