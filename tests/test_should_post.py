from datetime import date, datetime

from src.should_post import JST, MAX_WAIT, in_window, is_post_day, wait_seconds

LAST = date(2026, 12, 18)


def at(d, h, m=0):
    return datetime(2026, 12, d, h, m, tzinfo=JST)


def test_every_other_day():
    assert not is_post_day(at(19, 19), LAST)
    assert is_post_day(at(20, 19), LAST)
    assert is_post_day(at(20, 19), None)


def test_window():
    assert not in_window(at(20, 18, 59))
    assert in_window(at(20, 19, 0))
    assert in_window(at(20, 20, 54))
    assert not in_window(at(20, 21, 0))


def test_wait():
    assert wait_seconds(at(20, 17, 40), LAST) == 80 * 60 + 1
    assert wait_seconds(at(20, 8, 8), LAST) == MAX_WAIT      # 2つめの job が続きを待つ
    assert wait_seconds(at(20, 13, 40), LAST) == 320 * 60 + 1
    assert wait_seconds(at(20, 4), LAST) == 0
    assert wait_seconds(at(20, 19, 30), LAST) == 0
    assert wait_seconds(at(19, 17), LAST) == 0               # お休みの日は待たない
