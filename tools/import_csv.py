#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSV から schedule.json へ取り込むツール。2種類のCSVに対応。

1) 入荷（仕入）予定  templates/入荷予定_テンプレート.csv
   列: product_id, supplier, arrival_date, unit, quantity, unit_cost, status, note
   -> 該当商品の procurements に追加/更新（supplier + arrival_date が同じなら上書き）

2) 商品（発売・再販）  templates/商品_テンプレート.csv
   列: id, title_key, product_name, category, release_date, date_precision,
       event_type, msrp, source_url, confidence, note, status
   -> products に追加/更新（id が同じなら上書き）

使い方:
    python3 tools/import_csv.py 入荷予定.csv
    python3 tools/import_csv.py 商品.csv
（ヘッダー行を見て自動判別します。UTF-8 / BOM付きUTF-8 / Shift_JIS に対応）
"""
import csv
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "schedule.json")

PROC_COLS = {"product_id", "supplier", "arrival_date"}
PROD_COLS = {"id", "product_name", "release_date"}


def read_rows(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "utf-8", "cp932"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise SystemExit("文字コードを判別できませんでした: %s" % path)
    return list(csv.DictReader(io.StringIO(text)))


def num(v):
    if v is None:
        return None
    v = str(v).strip().replace(",", "").replace("円", "")
    if v == "":
        return None
    try:
        return int(v)
    except ValueError:
        try:
            return float(v)
        except ValueError:
            return None


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    rows = read_rows(sys.argv[1])
    if not rows:
        raise SystemExit("CSVに行がありません")
    cols = set(rows[0].keys())

    with open(SRC, encoding="utf-8") as f:
        data = json.load(f)
    by_id = {p["id"]: p for p in data["products"]}

    added = updated = skipped = 0

    if PROC_COLS <= cols:
        for r in rows:
            pid = (r.get("product_id") or "").strip()
            if not pid:
                continue
            if pid not in by_id:
                print("  ! product_id が見つかりません: %s（スキップ）" % pid)
                skipped += 1
                continue
            p = by_id[pid]
            p.setdefault("procurements", [])
            rec = {
                "supplier": (r.get("supplier") or "").strip(),
                "arrival_date": (r.get("arrival_date") or "").strip(),
                "unit": (r.get("unit") or "BOX").strip(),
                "quantity": num(r.get("quantity")),
                "unit_cost": num(r.get("unit_cost")),
                "status": (r.get("status") or "打診中").strip(),
                "note": (r.get("note") or "").strip(),
            }
            hit = next((x for x in p["procurements"]
                        if x.get("supplier") == rec["supplier"]
                        and x.get("arrival_date") == rec["arrival_date"]), None)
            if hit:
                hit.update(rec)
                updated += 1
            else:
                p["procurements"].append(rec)
                added += 1
            p["procurements"].sort(key=lambda x: (x.get("arrival_date") or "", x.get("supplier") or ""))
        # 仕入先マスタを更新
        sup = set(data["meta"].get("suppliers") or [])
        for p in data["products"]:
            for pr in p.get("procurements") or []:
                if pr.get("supplier"):
                    sup.add(pr["supplier"])
        data["meta"]["suppliers"] = sorted(sup)
        kind = "入荷予定"

    elif PROD_COLS <= cols:
        for r in rows:
            pid = (r.get("id") or "").strip()
            if not pid:
                continue
            rec = {
                "id": pid,
                "title_key": (r.get("title_key") or "").strip(),
                "product_name": (r.get("product_name") or "").strip(),
                "category": (r.get("category") or "").strip(),
                "release_date": (r.get("release_date") or "").strip(),
                "date_precision": (r.get("date_precision") or "day").strip(),
                "event_type": (r.get("event_type") or "release").strip(),
                "msrp": (r.get("msrp") or "").strip() or None,
                "source_url": (r.get("source_url") or "").strip(),
                "confidence": (r.get("confidence") or "medium").strip(),
                "note": (r.get("note") or "").strip(),
                "status": (r.get("status") or "情報収集").strip(),
            }
            if pid in by_id:
                by_id[pid].update(rec)
                updated += 1
            else:
                rec["procurements"] = []
                data["products"].append(rec)
                by_id[pid] = rec
                added += 1
        data["products"].sort(key=lambda p: (p.get("release_date") or "", p.get("id") or ""))
        kind = "商品"
    else:
        raise SystemExit("列が想定と違います。テンプレートを確認してください。検出した列: %s" % sorted(cols))

    with open(SRC, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print("取り込み完了（%s）: 追加 %d / 更新 %d / スキップ %d" % (kind, added, updated, skipped))
    print("続けて `python3 tools/build.py` を実行してください。")


if __name__ == "__main__":
    main()
