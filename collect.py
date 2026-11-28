"""每次執行抓一次 YouBike 2.0 即時資料，把指定站點附加到 data/log/YYYY-MM.csv（每月一個檔）。
由 GitHub Actions 每 5 分鐘呼叫一次。"""
import csv
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

TW = timezone(timedelta(hours=8))  # GitHub 雲端主機是 UTC，固定用台灣時間記錄
API = "https://apis.youbike.com.tw/json/station-yb2.json"
HERE = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(HERE, "data", "log")

STATIONS = {
    # 出發
    "500401035": "竹蓮國小",
    "500401020": "竹蓮寺",
    # 新竹火車站周邊（後站出口在東南街，旁邊就是轉運站）
    "500401007": "新竹轉運站",
    "500401069": "新竹轉運站(二)",
    "500401027": "新竹火車站(前站一)",
    "500401063": "新竹火車站(前站二)",
    # 清華大學
    "500401008": "清華大學(北校門)",
    "500401004": "清華大學(小吃部)",
    "500401016": "清華大學(台達館)",
    "500401030": "清華大學(南大校區)",
    "500401053": "清大夜市",
}

FIELDS = ["fetched_at", "station_no", "name", "parking_spaces",
          "bikes", "yb2", "eyb", "empty_spaces", "status", "updated_at"]


def main():
    req = urllib.request.Request(API, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)

    now_dt = datetime.now(TW)
    now = now_dt.strftime("%Y-%m-%d %H:%M:%S")
    out = os.path.join(LOG_DIR, now_dt.strftime("%Y-%m") + ".csv")
    rows = []
    for s in data:
        no = s.get("station_no")
        if no not in STATIONS:
            continue
        det = s.get("available_spaces_detail") or {}
        rows.append({
            "fetched_at": now,
            "station_no": no,
            "name": STATIONS[no],
            "parking_spaces": s.get("parking_spaces"),
            "bikes": s.get("available_spaces"),       # API 命名怪：available_spaces = 可借車數
            "yb2": det.get("yb2"),
            "eyb": det.get("eyb"),
            "empty_spaces": s.get("empty_spaces"),    # 可還空位
            "status": s.get("status"),
            "updated_at": s.get("updated_at"),
        })

    os.makedirs(LOG_DIR, exist_ok=True)
    new = not os.path.exists(out)
    with open(out, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # 記錄錯誤但不中斷排程
        os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
        with open(os.path.join(HERE, "data", "errors.log"), "a", encoding="utf-8") as f:
            f.write(f"{datetime.now(TW):%Y-%m-%d %H:%M:%S} {type(e).__name__}: {e}\n")
        sys.exit(1)
