#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
schedule.json をシングルソースとして、以下を生成する。

  docs/data.js            ... ビュアーが読み込むデータ (file:// でも動くよう JS 形式)
  docs/tcg-schedule.ics   ... Googleカレンダー等に「URLで追加」して購読できるICS
  build/calendar_plan.json... Googleカレンダー登録用の中間ファイル

使い方:
    python3 tools/build.py
"""
import json
import os
import re
import sys
import hashlib
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "schedule.json")
# 仕入先・仕入単価などの機微データはこちらに分離する（.gitignore 済み・公開リポジトリに載らない）
LOCAL = os.path.join(ROOT, "data", "procurement.local.json")
DOCS = os.path.join(ROOT, "docs")
BUILD = os.path.join(ROOT, "build")

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VALID_PRECISION = {"day", "month", "tbd"}
VALID_EVENT_TYPE = {"release", "restock"}
VALID_CONFIDENCE = {"high", "medium", "low"}


def load():
    with open(SRC, encoding="utf-8") as f:
        data = json.load(f)
    merge_local_procurements(data)
    return data


def merge_local_procurements(data):
    """data/procurement.local.json があれば入荷（仕入）予定をマージする。

    schedule.json には仕入先・仕入単価を書かない運用にすることで、
    公開リポジトリに取引条件が載らないようにしている。
    """
    if not os.path.exists(LOCAL):
        return 0
    with open(LOCAL, encoding="utf-8") as f:
        local = json.load(f)
    by_id = {p["id"]: p for p in data["products"]}
    n = 0
    for pid, rows in (local.get("procurements") or local).items():
        if pid not in by_id or not isinstance(rows, list):
            continue
        cur = by_id[pid].setdefault("procurements", [])
        for r in rows:
            hit = next((x for x in cur if x.get("supplier") == r.get("supplier")
                        and x.get("arrival_date") == r.get("arrival_date")), None)
            if hit:
                hit.update(r)
            else:
                cur.append(r)
            n += 1
        cur.sort(key=lambda x: (x.get("arrival_date") or "", x.get("supplier") or ""))
    sup = set(data["meta"].get("suppliers") or [])
    for p in data["products"]:
        for pr in p.get("procurements") or []:
            if pr.get("supplier"):
                sup.add(pr["supplier"])
    data["meta"]["suppliers"] = sorted(sup)
    return n


def validate(data):
    errors, warnings = [], []
    title_keys = {t["key"] for t in data["meta"]["titles"]}
    statuses = set(data["meta"]["statuses"])
    seen_ids = set()

    for p in data["products"]:
        pid = p.get("id", "<no id>")
        if not p.get("id"):
            errors.append("id がありません: %s" % p.get("product_name"))
        if pid in seen_ids:
            errors.append("id が重複しています: %s" % pid)
        seen_ids.add(pid)
        if p.get("title_key") not in title_keys:
            errors.append("%s: 未定義の title_key '%s'" % (pid, p.get("title_key")))
        if not DATE_RE.match(p.get("release_date") or ""):
            errors.append("%s: release_date が YYYY-MM-DD ではありません: %r" % (pid, p.get("release_date")))
        if p.get("date_precision") not in VALID_PRECISION:
            errors.append("%s: date_precision が不正: %r" % (pid, p.get("date_precision")))
        if p.get("event_type") not in VALID_EVENT_TYPE:
            errors.append("%s: event_type が不正: %r" % (pid, p.get("event_type")))
        if p.get("confidence") not in VALID_CONFIDENCE:
            errors.append("%s: confidence が不正: %r" % (pid, p.get("confidence")))
        if p.get("status") not in statuses:
            errors.append("%s: status が不正: %r" % (pid, p.get("status")))
        for i, pr in enumerate(p.get("procurements") or []):
            tag = "%s procurement[%d]" % (pid, i)
            if not pr.get("supplier"):
                errors.append("%s: supplier(仕入先) がありません" % tag)
            if not DATE_RE.match(pr.get("arrival_date") or ""):
                errors.append("%s: arrival_date が YYYY-MM-DD ではありません: %r" % (tag, pr.get("arrival_date")))
            if (not p.get("archived") and pr.get("arrival_date") and p.get("release_date")
                    and pr["arrival_date"] > p["release_date"]):
                warnings.append("%s: 入荷日が発売日より後です（入荷遅延なら問題ありません）" % tag)
    return errors, warnings


# ---------------------------------------------------------------- ICS

def ics_escape(s):
    if s is None:
        return ""
    return (str(s).replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def fold(line):
    """RFC5545: 75オクテットで折り返す（UTF-8境界を壊さないように）"""
    raw = line.encode("utf-8")
    if len(raw) <= 73:
        return line
    out, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        if len(cur) + len(b) > 73:
            out.append(cur.decode("utf-8"))
            cur = b" " + b
        else:
            cur += b
    out.append(cur.decode("utf-8"))
    return "\r\n".join(out)


def _arrival_event(p, pr, short, idx=0):
    qty = pr.get("quantity")
    unit = pr.get("unit") or ""
    cost = pr.get("unit_cost")
    amount = None
    if isinstance(cost, (int, float)) and isinstance(qty, (int, float)):
        amount = int(round(cost * qty))
    lines = [
        "【入荷予定】%s" % p["product_name"],
        "仕入先: %s" % pr["supplier"],
        "入荷予定日: %s（正規発売日: %s）" % (pr["arrival_date"], p["release_date"]),
        "数量: %s%s" % (qty if qty is not None else "未定", unit),
        "仕入単価: %s" % ("%s円" % format(int(cost), ",") if isinstance(cost, (int, float)) else "未定"),
        "想定仕入総額: %s" % ("%s円" % format(amount, ",") if amount is not None else "未定"),
        "ステータス: %s" % (pr.get("status") or ""),
    ]
    if pr.get("note"):
        lines.append("備考: %s" % pr["note"])
    return {
        "uid": "arrival-%s-%d-%s@tcg-schedule-hub" % (
            p["id"], idx,
            hashlib.md5(("%s|%s" % (pr["supplier"], pr["arrival_date"])).encode("utf-8")).hexdigest()[:8]),
        "product_id": p["id"],
        "kind": "arrival",
        "date": pr["arrival_date"],
        "summary": "【%s/入荷】%s ＠%s" % (short, p["product_name"], pr["supplier"]),
        "description": "\n".join(lines),
        "location": pr["supplier"],
    }


def build_events(data):
    """カレンダー登録用イベント一覧を作る（発売/再販イベント＋入荷イベント）"""
    titles = {t["key"]: t for t in data["meta"]["titles"]}
    events = []
    for p in data["products"]:
        t = titles.get(p["title_key"], {})
        short = t.get("short", p["title_key"])
        # 過去商品（マスター用アーカイブ）は発売イベントをカレンダーに出さない。
        # ただし入荷予定が入っていればそれは出す。
        if p.get("archived") and p.get("event_type") != "restock":
            for i, pr in enumerate(p.get("procurements") or []):
                events.append(_arrival_event(p, pr, short, i))
            continue
        kind = "発売" if p["event_type"] == "release" else "再販"
        prec = {"day": "", "month": "（月内・日付未確定）", "tbd": "（日付未定・仮）"}[p["date_precision"]]
        conf = {"high": "", "medium": " ※要確認", "low": " ※未確定情報"}[p["confidence"]]

        desc_lines = [
            "【%s】%s" % (kind, p["product_name"]),
            "タイトル: %s" % t.get("name", p["title_key"]),
            "種別: %s" % p.get("category", ""),
            "希望小売価格: %s" % (p.get("msrp") or "未発表"),
            "情報の確度: %s%s" % (p["confidence"], prec),
        ]
        if p.get("note"):
            desc_lines.append("備考: %s" % p["note"])
        if p.get("source_url"):
            desc_lines.append("出典: %s" % p["source_url"])
        desc_lines.append("ステータス: %s" % p.get("status", ""))

        events.append({
            "uid": "release-%s@tcg-schedule-hub" % p["id"],
            "product_id": p["id"],
            "kind": "release",
            "date": p["release_date"],
            "summary": "【%s/%s】%s%s%s" % (short, kind, p["product_name"], prec, conf),
            "description": "\n".join(desc_lines),
            "location": "",
        })

        for i, pr in enumerate(p.get("procurements") or []):
            events.append(_arrival_event(p, pr, short, i))
    events = _merge_restock_batches(data, events, titles)
    events.sort(key=lambda e: (e["date"], e["kind"], e["summary"]))
    return events


def _merge_restock_batches(data, events, titles):
    """同じ再販ロット(batch)で merge_calendar=true のものは、カレンダー上1件にまとめる。"""
    batches = {}
    for p in data["products"]:
        if p.get("event_type") == "restock" and p.get("batch") and p.get("merge_calendar"):
            # 日付もキーに含める。ロット内の一部だけ日付を直しても取りこぼさない
            batches.setdefault((p["batch"], p["release_date"]), []).append(p)

    drop, add = set(), []
    for (batch, bdate), items in batches.items():
        if len(items) < 2:
            continue
        items.sort(key=lambda p: (p["title_key"], p["product_name"]))
        for p in items:
            drop.add("release-%s@tcg-schedule-hub" % p["id"])

        head = items[0]
        shorts = []
        for p in items:
            s = titles.get(p["title_key"], {}).get("short", p["title_key"])
            if s not in shorts:
                shorts.append(s)
        prec = {"day": "", "month": "（月内・日付未確定）", "tbd": "（日付未定・仮）"}[head["date_precision"]]
        conf = {"high": "", "medium": " ※要確認", "low": " ※未確定情報"}[head["confidence"]]

        lines = ["【再販】%d点（%s）" % (len(items), "/".join(shorts)), ""]
        for p in items:
            s = titles.get(p["title_key"], {}).get("short", p["title_key"])
            lines.append("・[%s] %s%s" % (s, p["product_name"],
                                         "（%s）" % p["msrp"] if p.get("msrp") else ""))
        if head.get("note"):
            lines += ["", "備考: %s" % head["note"]]
        if head.get("source_url"):
            lines.append("出典: %s" % head["source_url"])

        add.append({
            "uid": "restock-batch-%s-%s@tcg-schedule-hub" % (batch, bdate.replace("-", "")),
            "product_id": head["id"],
            "kind": "release",
            "date": head["release_date"],
            "summary": "【%s/再販】%d点まとめ（%s ほか）%s%s"
                       % ("/".join(shorts), len(items), items[0]["product_name"], prec, conf),
            "description": "\n".join(lines),
            "location": "",
        })

    return [e for e in events if e["uid"] not in drop] + add


def write_ics(events, path, stamp=None):
    stamp = stamp or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ["BEGIN:VCALENDAR", "VERSION:2.0",
           "PRODID:-//tcg-schedule-hub//JP//JA",
           "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
           "X-WR-CALNAME:カードゲーム 発売・再販・入荷スケジュール",
           "X-WR-TIMEZONE:Asia/Tokyo"]
    for e in events:
        d = date.fromisoformat(e["date"])
        out += [
            "BEGIN:VEVENT",
            "UID:%s" % e["uid"],
            "DTSTAMP:%s" % stamp,
            "DTSTART;VALUE=DATE:%s" % d.strftime("%Y%m%d"),
            "DTEND;VALUE=DATE:%s" % (d + timedelta(days=1)).strftime("%Y%m%d"),
            fold("SUMMARY:%s" % ics_escape(e["summary"])),
            fold("DESCRIPTION:%s" % ics_escape(e["description"])),
        ]
        if e.get("location"):
            out.append(fold("LOCATION:%s" % ics_escape(e["location"])))
        out += ["TRANSP:TRANSPARENT", "END:VEVENT"]
    out.append("END:VCALENDAR")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(out) + "\r\n")


def main():
    data = load()
    errors, warnings = validate(data)
    for w in warnings:
        print("  ! 警告: " + w, file=sys.stderr)
    if errors:
        print("バリデーションエラー:", file=sys.stderr)
        for e in errors:
            print("  - " + e, file=sys.stderr)
        sys.exit(1)

    os.makedirs(DOCS, exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)

    with open(os.path.join(DOCS, "data.js"), "w", encoding="utf-8") as f:
        f.write("// 自動生成ファイル。編集しないでください（data/schedule.json を編集して build.py を実行）\n")
        f.write("window.TCG_DATA = ")
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write(";\n")

    # 単体配布用（データを埋め込んだ1ファイル版。メール添付やローカル閲覧用）
    with open(os.path.join(DOCS, "index.html"), encoding="utf-8") as f:
        html = f.read()
    inline = ("<script>window.TCG_DATA = %s;</script>"
              % json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    with open(os.path.join(BUILD, "viewer_standalone.html"), "w", encoding="utf-8") as f:
        f.write(html.replace('<script src="data.js"></script>', inline))

    events = build_events(data)
    write_ics(events, os.path.join(DOCS, "tcg-schedule.ics"))
    with open(os.path.join(BUILD, "calendar_plan.json"), "w", encoding="utf-8") as f:
        json.dump(events, f, ensure_ascii=False, indent=2)

    n_arr = sum(1 for e in events if e["kind"] == "arrival")
    if os.path.exists(LOCAL):
        print("  (data/procurement.local.json をマージしました)")
    print("OK: 商品 %d件 / イベント %d件（発売・再販 %d、入荷 %d）"
          % (len(data["products"]), len(events), len(events) - n_arr, n_arr))
    print("  -> docs/data.js")
    print("  -> docs/tcg-schedule.ics")
    print("  -> build/calendar_plan.json")


if __name__ == "__main__":
    main()
