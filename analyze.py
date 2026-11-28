"""分析收集到的資料：各站在指定星期幾、每 15 分鐘時段的平均可借車數與「<=1 台」的比例。

用法：
  python analyze.py                 # 預設：禮拜五、17:00-22:00
  python analyze.py --weekday 4 --start 17 --end 22
  python analyze.py --all-days      # 不限星期
"""
import argparse
import csv
import glob
import os
from collections import defaultdict
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_GLOB = os.path.join(HERE, "data", "log", "*.csv")
WEEKDAYS = "一二三四五六日"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--weekday", type=int, default=4, help="0=週一 ... 4=週五 ... 6=週日")
    p.add_argument("--all-days", action="store_true")
    p.add_argument("--start", type=int, default=17)
    p.add_argument("--end", type=int, default=22)
    p.add_argument("--bucket", type=int, default=15, help="時段分鐘數")
    p.add_argument("--station", default=None, help="只看名稱包含此字串的站")
    a = p.parse_args()

    # (站名, 時段) -> list of bikes ; 也記錄有幾天的資料
    agg = defaultdict(list)
    days = set()
    for path in sorted(glob.glob(LOG_GLOB)):
      with open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            t = datetime.strptime(r["fetched_at"], "%Y-%m-%d %H:%M:%S")
            if not a.all_days and t.weekday() != a.weekday:
                continue
            if not (a.start <= t.hour < a.end):
                continue
            if a.station and a.station not in r["name"]:
                continue
            m = (t.minute // a.bucket) * a.bucket
            slot = f"{t.hour:02d}:{m:02d}"
            agg[(r["name"], slot)].append(int(r["bikes"]))
            days.add(t.date())

    if not agg:
        print("還沒有符合條件的資料，等排程多收集幾個禮拜再看。")
        return

    label = "全部日期" if a.all_days else f"週{WEEKDAYS[a.weekday]}"
    print(f"{label} {a.start}:00-{a.end}:00，共 {len(days)} 天資料：{', '.join(map(str, sorted(days)))}\n")
    names = sorted({k[0] for k in agg})
    for n in names:
        print(f"== {n} ==")
        print(f"{'時段':<7}{'平均':>6}{'最少':>6}{'<=1台比例':>10}  樣本")
        for (name, slot) in sorted(k for k in agg if k[0] == n):
            v = agg[(name, slot)]
            low = sum(1 for x in v if x <= 1) / len(v)
            bar = "#" * round(sum(v) / len(v))
            print(f"{slot:<7}{sum(v)/len(v):>6.1f}{min(v):>6}{low:>9.0%}   {len(v):>3}  {bar}")
        print()


if __name__ == "__main__":
    main()
