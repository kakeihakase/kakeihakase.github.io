#!/usr/bin/env python3
"""読み取り専用リンク切れチェック。HEAD、失敗時はGETで確認する。サイト変更はしない。"""
import argparse, csv, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

JST = timezone(timedelta(hours=9))
UA = "kakeihakase-link-check/1.0 (read-only)"

def check(url, timeout):
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                if method == "GET":
                    r.read(2048)
                return r.status, r.geturl(), method, ""
        except urllib.error.HTTPError as e:
            if method == "HEAD" and e.code in (403, 405, 501):
                continue
            return e.code, e.geturl() or url, method, str(e.reason)
        except Exception as e:
            if method == "HEAD":
                continue
            return 0, url, method, f"{type(e).__name__}: {e}"
    return 0, url, "", "unknown"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--urls", default=str(Path(__file__).with_name("urls.csv")))
    ap.add_argument("--limit", type=int, default=0, help="先頭N件だけ確認")
    ap.add_argument("--timeout", type=float, default=15)
    ap.add_argument("--delay", type=float, default=0.5, help="相手先へ配慮した間隔(秒)")
    ap.add_argument("--out", default="", help="結果CSVの保存先。省略時は標準出力のみ")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.urls, encoding="utf-8")))
    if a.limit:
        rows = rows[:a.limit]
    results, bad = [], 0
    for i, row in enumerate(rows):
        if i:
            time.sleep(a.delay)
        status, final, method, err = check(row["url"].strip(), a.timeout)
        ok = 200 <= status < 400
        bad += 0 if ok else 1
        rec = {**row, "checked_at": datetime.now(JST).isoformat(timespec="seconds"),
               "status": status, "result": "OK" if ok else "NG",
               "method": method, "final_url": final, "error": err}
        results.append(rec)
        print(f"{rec['result']} {status} {row['category']} {row['name']} {row['url']}" + (f" -> {final}" if final != row['url'] else "") + (f" ({err})" if err else ""))
    print(f"合計 {len(results)}件 OK {len(results)-bad}件 NG {bad}件")
    if a.out:
        with open(a.out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
            w.writeheader(); w.writerows(results)
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
