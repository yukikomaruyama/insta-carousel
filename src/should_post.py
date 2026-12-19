"""今日が投稿日かを決め、日本時間の19時まで待つ(1日おき・19〜21時)。

GitHub の予約実行は、1時間ごとに頼んでも実際には4〜7時間おきにしか動かない。
そこで、投稿日の朝8時以降に動いた回が19時まで待ってから投稿する。
1つの job は6時間までなので、待つ job を2つつなげている(publish.yml)。
投稿日かどうかは、Notion の「最後に投稿した日」から2日以上たったかで決める。

使い方: python -m src.should_post wait  … 19時まで待つ(最長5時間半)
        python -m src.should_post       … 投稿するかを決める
"""
from __future__ import annotations

import os
import sys
import time
from datetime import date, datetime, timedelta, timezone

from . import notion
from .common import CONFIG

JST = timezone(timedelta(hours=9))
INTERVAL_DAYS = 2
WAIT_FROM_HOUR = 8              # これより前に動いた回は待たない(次の回にまかせる)
START = (19, 0)
END = (20, 55)                  # 投稿の作業に数分かかるので、21時より少し手前で締め切る
MAX_WAIT = int(5.5 * 3600)


def last_posted_on() -> date | None:
    body = {
        "filter": {"property": "ステータス", "select": {"equals": "投稿済み"}},
        "sorts": [{"property": "投稿日", "direction": "descending"}],
        "page_size": 1,
    }
    path = f"/data_sources/{CONFIG['notion_data_source_id']}/query"
    rows = notion._call("POST", path, body)["results"]
    if not rows:
        return None
    d = (rows[0]["properties"].get("投稿日", {}).get("date") or {}).get("start")
    return date.fromisoformat(d[:10]) if d else None


def is_post_day(now: datetime, last: date | None) -> bool:
    return last is None or (now.date() - last).days >= INTERVAL_DAYS


def in_window(now: datetime) -> bool:
    return START <= (now.hour, now.minute) < END


def wait_seconds(now: datetime, last: date | None) -> int:
    """19時までの残り秒数(待たなくてよいときは0、最長5時間半)。"""
    start = now.replace(hour=START[0], minute=START[1], second=0, microsecond=0)
    if now >= start or now.hour < WAIT_FROM_HOUR or not is_post_day(now, last):
        return 0
    return min(int((start - now).total_seconds()) + 1, MAX_WAIT)


def main() -> None:
    now = datetime.now(JST)
    last = last_posted_on()
    if "wait" in sys.argv[1:]:
        sec = wait_seconds(now, last)
        print(f"今 {now:%m/%d %H:%M} / 前回の投稿日 {last} → {sec // 60}分待つ", flush=True)
        time.sleep(sec)
        return
    go = is_post_day(now, last) and in_window(now)
    print(f"今 {now:%m/%d %H:%M} / 前回の投稿日 {last} → {'投稿する' if go else 'お休み'}")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write(f"go={'true' if go else 'false'}\n")


if __name__ == "__main__":
    main()
