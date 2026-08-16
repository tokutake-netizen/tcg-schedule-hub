#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
schedule.json → Notion「TCG 商品マスター」DB へ自動同期（upsert）。

「管理ID」プロパティを突合キーにして、
  - Notion に無い商品 … 新規ページ作成
  - 既にある商品     … プロパティを上書き更新（差分比較はしない）
を行う。何度実行しても重複しない。

事前準備:
  1. https://www.notion.so/my-integrations で内部インテグレーションを作成しトークンを取得
  2. Notion の「TCG 商品マスター」DBページ右上 … → 接続 → 作成したインテグレーションを追加
  3. 環境変数を設定

      export NOTION_TOKEN=ntn_xxxxxxxx
      export NOTION_DATA_SOURCE_ID=84020cb5-89d5-482d-a55f-edf9b3ab1c75

使い方:
      python3 tools/sync_notion.py            # 同期実行
      python3 tools/sync_notion.py --dry-run  # 差分の確認だけ
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "schedule.json")

TOKEN = os.environ.get("NOTION_TOKEN")
DS_ID = os.environ.get("NOTION_DATA_SOURCE_ID", "84020cb5-89d5-482d-a55f-edf9b3ab1c75")
API = "https://api.notion.com/v1"
VERSION = "2022-06-28"

TITLE_NAME_FALLBACK = {
    "pokemon": "ポケモンカードゲーム",
    "yugioh": "遊戯王OCG",
    "yugioh-rush": "遊戯王ラッシュデュエル",
    "onepiece": "ONE PIECEカードゲーム",
    "mtg": "マジック：ザ・ギャザリング",
    "duelmasters": "デュエル・マスターズ",
    "dbfw": "ドラゴンボールSCG フュージョンワールド",
    "unionarena": "UNION ARENA",
    "shadowverse": "Shadowverse EVOLVE",
    "vanguard": "カードファイト!! ヴァンガード",
}
TITLE_NAME = dict(TITLE_NAME_FALLBACK)
PRECISION = {"day": "確定", "month": "月内・日未定", "tbd": "未定"}
CONFIDENCE = {"high": "公式一次情報", "medium": "要確認", "low": "未確定情報"}


def req(method, path, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    r = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": "Bearer " + TOKEN,
        "Notion-Version": VERSION,
        "Content-Type": "application/json",
    })
    for attempt in range(5):
        try:
            with urllib.request.urlopen(r, timeout=60) as res:
                return json.loads(res.read().decode("utf-8"))
        except urllib.error.URLError as e:
            if not isinstance(e, urllib.error.HTTPError):
                if attempt < 4:
                    time.sleep(2 ** attempt)
                    continue
                raise SystemExit("Notionに接続できませんでした（ネットワークを確認してください）: %s" % e.reason)
            raise
        except urllib.error.HTTPError as e:
            if e.code in (429, 502, 503) and attempt < 4:
                time.sleep(2 ** attempt)
                continue
            raise SystemExit("Notion APIエラー %s: %s" % (e.code, e.read().decode("utf-8")[:500]))


def rt(v):
    return {"rich_text": ([] if not v else [{"type": "text", "text": {"content": str(v)[:2000]}}])}


def props_for(p):
    """schedule.json の1商品 → Notionプロパティ"""
    prs = sorted(p.get("procurements") or [], key=lambda x: x.get("arrival_date") or "")
    pr = prs[0] if prs else {}
    total = None
    if isinstance(pr.get("unit_cost"), (int, float)) and isinstance(pr.get("quantity"), (int, float)):
        total = pr["unit_cost"] * pr["quantity"]

    out = {
        "商品名": {"title": [{"type": "text", "text": {"content": p["product_name"][:2000]}}]},
        "タイトル": {"select": {"name": TITLE_NAME[p["title_key"]]}},
        "型番": rt(p.get("code")),
        "発売日": {"date": {"start": p["release_date"]}},
        "区分": {"select": {"name": "再販" if p["event_type"] == "restock" else "発売"}},
        "商品種別": rt(p.get("category")),
        "希望小売価格": rt(p.get("msrp")),
        "ステータス": {"select": {"name": p.get("status") or "情報収集"}},
        "日付確度": {"select": {"name": PRECISION[p["date_precision"]]}},
        "情報確度": {"select": {"name": CONFIDENCE[p["confidence"]]}},
        "過去商品": {"checkbox": bool(p.get("archived"))},
        "備考": rt(p.get("note")),
        "管理ID": rt(p["id"]),
        "仕入先": rt(pr.get("supplier")),
        "入荷予定日": {"date": ({"start": pr["arrival_date"]} if pr.get("arrival_date") else None)},
        "仕入単価": {"number": pr.get("unit_cost")},
        "数量": {"number": pr.get("quantity")},
        "想定仕入額": {"number": total},
    }
    url = (p.get("source_url") or "").strip()
    out["出典URL"] = {"url": url if url.startswith("http") else None}
    return out


def fetch_existing():
    """管理ID -> page_id"""
    found, cursor = {}, None
    while True:
        body = {"page_size": 100}
        if cursor:
            body["start_cursor"] = cursor
        res = req("POST", "/data_sources/%s/query" % DS_ID, body)
        for page in res.get("results", []):
            cell = page.get("properties", {}).get("管理ID", {}).get("rich_text") or []
            key = "".join(x.get("plain_text", "") for x in cell).strip()
            if key:
                found[key] = page["id"]
        if not res.get("has_more"):
            return found
        cursor = res["next_cursor"]


def main():
    dry = "--dry-run" in sys.argv
    if not TOKEN and not dry:
        raise SystemExit("環境変数 NOTION_TOKEN が設定されていません（README / 本ファイル冒頭を参照）")

    with open(SRC, encoding="utf-8") as f:
        data = json.load(f)
    # meta.titles を正として補完（schedule.json にタイトルを足しても落ちないように）
    for t in data["meta"]["titles"]:
        TITLE_NAME.setdefault(t["key"], t["name"])
    missing = sorted({p["title_key"] for p in data["products"]} - set(TITLE_NAME))
    if missing:
        raise SystemExit("meta.titles に定義の無い title_key があります: %s" % ", ".join(missing))

    if dry and not TOKEN:
        print("[dry-run] %d 商品を同期対象として検出しました（トークン未設定のため差分照合はスキップ）"
              % len(data["products"]))
        return

    existing = fetch_existing()
    created = updated = 0
    for p in data["products"]:
        payload = {"properties": props_for(p)}
        pid = existing.get(p["id"])
        if pid:
            if not dry:
                req("PATCH", "/pages/" + pid, payload)
            updated += 1
        else:
            if not dry:
                payload["parent"] = {"type": "data_source_id", "data_source_id": DS_ID}
                req("POST", "/pages", payload)
            created += 1
        if not dry:
            time.sleep(0.34)   # Notion APIのレート制限（約3req/秒）に合わせる

    print("%sNotion同期完了: 新規 %d / 更新 %d（合計 %d商品）"
          % ("[dry-run] " if dry else "", created, updated, len(data["products"])))


if __name__ == "__main__":
    main()
