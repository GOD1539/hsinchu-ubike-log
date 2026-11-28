"""把 data/log/*.csv 彙總成網頁用的 summary.json，並組出要部署的 _site/ 資料夾。

統計方式：每個 (星期, 站點, 15 分鐘時段) 先算每一天的平均，再跨天平均（每天權重相同）；
「借得到機率」=樣本中可借車數 >= 2 的比例；另外輸出「全部日期」與「近 8 週」兩個期間。
"""
import csv
import glob
import json
import os
import shutil
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "_site")
SLOT = 15
RECENT_DAYS = 56
TW = timezone(timedelta(hours=8))
FIELDS = ("bikes", "yb2", "eyb", "empty")


def read_rows():
    rows = []
    for path in sorted(glob.glob(os.path.join(HERE, "data", "log", "*.csv"))):
        with open(path, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                try:
                    ts = r["fetched_at"]
                    d = date.fromisoformat(ts[:10])
                    hh, mm = int(ts[11:13]), int(ts[14:16])
                    rows.append({
                        "ts": ts, "date": ts[:10], "dow": (d.weekday() + 1) % 7,  # 0=週日，和 JS 一致
                        "slot": (hh * 60 + mm) // SLOT * SLOT, "id": r["station_no"],
                        "bikes": int(r["bikes"]), "yb2": int(r["yb2"] or 0), "eyb": int(r["eyb"] or 0),
                        "empty": int(r["empty_spaces"]), "cap": int(r["parking_spaces"]),
                    })
                except (KeyError, ValueError):
                    continue
    return rows


def summarize(rows):
    # key -> date -> [n, sums...] ; key -> [n, low, min]
    per_day = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0, 0]))
    stats = defaultdict(lambda: [0, 0, 10**9])
    dates_by_dow = defaultdict(set)
    for r in rows:
        for dow in (str(r["dow"]), "all"):
            k = f'{dow}|{r["id"]}|{r["slot"]}'
            d = per_day[k][r["date"]]
            d[0] += 1
            for i, f in enumerate(FIELDS, 1):
                d[i] += r[f]
            s = stats[k]
            s[0] += 1
            s[1] += r["bikes"] <= 1
            s[2] = min(s[2], r["bikes"])
            dates_by_dow[dow].add(r["date"])
    cells = {}
    for k, days in per_day.items():
        avgs = [sum(d[i] / d[0] for d in days.values()) / len(days) for i in range(1, 5)]
        n, low, mn = stats[k]
        # [平均可借, 2.0, 2.0E, 空位, 借得到機率, 最少, 天數]
        cells[k] = [round(avgs[0], 1), round(avgs[1], 1), round(avgs[2], 1), round(avgs[3], 1),
                    round(1 - low / n, 3), mn, len(days)]
    all_dates = sorted(dates_by_dow["all"])
    return {
        "days": {dow: len(v) for dow, v in dates_by_dow.items()},
        "from": all_dates[0] if all_dates else None,
        "to": all_dates[-1] if all_dates else None,
        "cells": cells,
    }


def main():
    rows = read_rows()
    today = datetime.now(TW).date()
    cutoff = (today - timedelta(days=RECENT_DAYS)).isoformat()
    last = {}
    last_ts = ""
    for r in rows:
        last[r["id"]] = {k: r[k] for k in ("bikes", "yb2", "eyb", "empty", "cap")} | {"at": r["ts"]}
        last_ts = max(last_ts, r["ts"])
    summary = {
        "generated": datetime.now(TW).strftime("%Y-%m-%d %H:%M"),
        "samples": len(rows),
        "last_ts": last_ts,
        "last": last,
        "periods": {
            "recent": summarize([r for r in rows if r["date"] >= cutoff]),
            "all": summarize(rows),
        },
    }
    os.makedirs(SITE, exist_ok=True)
    with open(os.path.join(SITE, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, separators=(",", ":"))
    shutil.copy(os.path.join(HERE, "index.html"), os.path.join(SITE, "index.html"))
    print(f"{len(rows)} rows -> {os.path.getsize(os.path.join(SITE, 'summary.json')):,} bytes")


if __name__ == "__main__":
    main()
