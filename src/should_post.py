"""今日が投稿日かを決める(1日おき)。

GitHub の予約実行は何時間もおくれることがあるので、「実行された時刻」ではなく
Notion の「最後に投稿した日」から数える。前回の投稿日から2日以上たっていれば投稿する。
"""
from __future__ import annotations

import os
from datetime import date, datetime, timedelta, timezone

from . import notion
from .common import CONFIG

JST = timezone(timedelta(hours=9))
INTERVAL_DAYS = 2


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


def main() -> None:
    today = datetime.now(JST).date()
    last = last_posted_on()
    go = last is None or (today - last).days >= INTERVAL_DAYS
    print(f"今日 {today} / 前回の投稿日 {last} → {'投稿する' if go else 'お休み'}")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write(f"go={'true' if go else 'false'}\n")


if __name__ == "__main__":
    main()
