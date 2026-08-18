# TCG 発売・再販・入荷スケジュール共有ツール

カードゲーム（TCG）商品の **発売日・再販日** に加えて、法人卸で発生する **正規発売日より前の入荷（仕入）予定** までを一元管理し、
**Googleカレンダーへの記帳** と **社内共有ビュアー** をワンソースで回すためのツールです。

- 📋 **ビュアー（GitHub Pages）** … カンバンボード／カレンダー／一覧／入荷集計／商品マスターの5ビュー
- 📅 **Googleカレンダー連携** … 発売・再販・入荷を終日予定として登録（ICS購読 or 直接登録）
- 🗂 **シングルソース** … すべて `data/schedule.json` が正。CSVからの一括取り込みにも対応

---

## 1. ディレクトリ構成

```
data/schedule.json              ← ★ 発売・再販の正データ（これを編集する／公開OK）
data/procurement.local.json     ← 仕入先・仕入単価（.gitignore 済み／公開しない）
docs/index.html                 ← ビュアー本体（GitHub Pages で公開）
docs/data.js                    ← 自動生成（ビュアーが読む）
docs/tcg-schedule.ics           ← 自動生成（Googleカレンダーが購読する）
tools/build.py                  ← data.js と .ics を生成＋バリデーション
tools/import_csv.py             ← CSVから一括取り込み
templates/入荷予定_テンプレート.csv
templates/商品_テンプレート.csv
build/calendar_plan.json        ← 自動生成（カレンダー登録用の中間データ）
```

## 2. 毎回の運用フロー

```
① 情報を追加・修正
     ├─ ビュアー上で入力 →（初回だけ「保存」で保存先を選ぶ）→ 以降は操作するたび自動保存
     ├─ CSVで一括 → python3 tools/import_csv.py 入荷予定.csv
     └─ 直接 data/schedule.json を編集

② python3 tools/build.py     ← バリデーション＋ docs/ の再生成

③ git add -A && git commit -m "update" && git push
     ※ data/procurement.local.json は .gitignore 済みなので push されません
     └─ GitHub Pages のビュアーと ICS が自動更新 → 社内全員に反映
```

## 3. Googleカレンダーへの取り込み（推奨：ICS購読）

一度設定すれば **以後は push するだけで全員のカレンダーが自動更新** されます。

1. Googleカレンダー左メニューの「他のカレンダー」→ **＋ → URLで追加**
2. 次のURLを貼り付け（下記はこのリポジトリの場合）

   ```
   https://tokutake-netizen.github.io/tcg-schedule-hub/tcg-schedule.ics
   ```

3. 追加後、そのカレンダーを社内メンバーに共有（設定 → 特定のユーザーとの共有）

> Google側の取り込み間隔は数時間〜1日程度です。即時反映が必要な予定は手動で追加してください。

**直接登録したい場合**は `build/calendar_plan.json` に登録用データ（終日イベント）が出力されるので、
これを Google Calendar API / Apps Script / Claude 経由でそのまま登録できます。

## 4. データの書き方

### 商品（発売・再販）

| フィールド | 説明 |
|---|---|
| `id` | 一意のID（英数字とハイフン） |
| `title_key` | `meta.titles` のキー（`pokemon` / `yugioh` / `onepiece` / `mtg` …） |
| `product_name` | 商品名 |
| `category` | 拡張パック／構築済みデッキ／サプライ など |
| `release_date` | `YYYY-MM-DD`（正規発売日） |
| `date_precision` | `day`＝確定 / `month`＝月内・日未定 / `tbd`＝未定（仮置き） |
| `event_type` | `release`＝新発売 / `restock`＝再販・再出荷 |
| `msrp` | 希望小売価格 |
| `source_url` | 出典（公式ページ推奨） |
| `confidence` | `high`＝公式一次情報 / `medium`＝要確認 / `low`＝未確定情報 |
| `status` | 情報収集／発注検討／発注済／入荷待ち／入荷済／発売済 |

### 入荷（仕入）予定 — `procurements[]`

| フィールド | 説明 |
|---|---|
| `supplier` | 仕入先（どこで） |
| `arrival_date` | 入荷予定日（いつ）※発売日より前が通常 |
| `unit` / `quantity` | 単位（BOX / CT / 個 …）と数量 |
| `unit_cost` | 仕入単価（円・数値のみ／いくらで） |
| `status` | 打診中／見積待ち／発注済／確定／入荷済／見送り |
| `note` | 備考（例: 1CT=24BOX、着荷後即検品） |

ビュアーの「入荷」タブで **発売日との前倒し日数・仕入額・仕入先別合計** が自動集計されます。

## 5. CSVで一括入力

```bash
# 入荷予定
cp templates/入荷予定_テンプレート.csv 入荷予定.csv   # 編集してから
python3 tools/import_csv.py 入荷予定.csv

# 商品（再販情報の追加など）
python3 tools/import_csv.py 商品.csv

python3 tools/build.py
```

Excel / Googleスプレッドシートで編集したものをそのまま読み込めます（UTF-8・Shift_JIS 両対応）。

## 6. ⚠️ 仕入（入荷）データの取り扱い

**仕入先・仕入単価・数量は公開リポジトリに置かないでください。** 取引条件が全世界に公開されます。

このツールでは機微データを分離する仕組みを入れています。

| ファイル | 中身 | git |
|---|---|---|
| `data/schedule.json` | 発売日・再販日・希望小売価格など | コミットする |
| `data/procurement.local.json` | 仕入先・入荷予定日・数量・仕入単価 | **.gitignore 済み（コミットされない）** |

- ビュアーの保存は自動でこの2ファイルに分けて出力します（仕入データが `schedule.json` に混ざることはありません）。
- `tools/build.py` は `data/procurement.local.json` があれば読み込んでマージします。
  無い環境（GitHub Actions 等）では入荷イベントが単に出力されないだけで、エラーにはなりません。
- つまり **公開サイト・公開ICSには入荷情報が載らず、社内で `procurement.local.json` を共有した人だけが見られます。**
- 入荷情報も含めて社内共有したい場合は、`build/viewer_standalone.html`（データ埋め込み1ファイル版）を
  社内チャットや共有ドライブで配布してください。リポジトリを Private にする方法もあります。

## 7. 注意（データの確度について）

- 収録データは各メーカー公式サイトの一次情報を優先して収集していますが、
  `confidence: medium / low` および `date_precision: month / tbd` の項目は **発注前に必ず一次情報で再確認** してください。
- 調査時点（2026-08-15）で、**公式に日付付きで告知された「再販」は0件** でした。
  ポケカ・ワンピカードの再供給は抽選販売や随時入荷の形で行われるため、
  再販枠は問屋からの連絡ベースで手入力する運用を想定しています。

## ライセンス

社内利用を想定した MIT ライセンスです。収録している商品情報の権利は各権利者に帰属します。

## 付録: 1ファイル版ビュアー

`python3 tools/build.py` を実行すると `build/viewer_standalone.html` が生成されます。
データを埋め込んだ単体HTMLなので、メール添付・チャット共有・オフライン閲覧に使えます。

## 8. Notion 商品マスターへの自動同期

Notionデータベース **「TCG 商品マスター」** に `data/schedule.json` の内容を upsert（重複なし更新）します。
突合キーは各商品の `管理ID`（＝ schedule.json の `id`）です。

```bash
export NOTION_TOKEN=ntn_xxxxxxxx            # https://www.notion.so/my-integrations で発行
export NOTION_DATA_SOURCE_ID=84020cb5-89d5-482d-a55f-edf9b3ab1c75

python3 tools/sync_notion.py --dry-run      # 差分の確認だけ
python3 tools/sync_notion.py                # 実行
```

事前に Notion 側で DBページ右上の「…」→ **接続** から作成したインテグレーションを追加してください。

### ⚠️ Notion DB は外部公開しています

「Web上でリンクを知る全ユーザー（読み取り権限）」で共有しているため、
**仕入先・入荷予定日・仕入単価・数量・想定仕入額は Notion に同期しません**（`sync_notion.py` が送らない設計）。

Notionでは列を隠しても、行を開くと全プロパティが見えてしまうため、
仕入データは **ビュアーの「入荷」タブ と `data/procurement.local.json` だけ** で管理してください。

公開用のビュー: 📢 共有用（今後の発売予定）／🗓 発売カレンダー（共有用）／📚 商品カタログ 全217件（共有用）

Notion側のプロパティ: 商品名／タイトル／型番／発売日／区分（発売・再販）／商品種別／希望小売価格／
ステータス／日付確度／情報確度／過去商品／仕入先／入荷予定日／仕入単価／数量／想定仕入額／出典URL／備考／管理ID

## 9. ビュアーの自動保存について

ビュアーは **操作するたびに自動でファイルへ書き込みます**。

1. 右上の **「保存」** を1回押し、保存先として `data/schedule.json` を選ぶ（ブラウザが確認を求めます）
2. 以降はカードの移動・ステータス変更・再販や入荷の登録をした 0.8 秒後に自動で書き込まれます
3. 右上に「自動保存 ON」「◯◯:◯◯ 自動保存しました」と状態が表示されます

仕入（入荷）データを入力すると `procurement.local.json` の保存先を尋ねる
**「仕入ファイルを接続」** ボタンが出るので、こちらも一度だけ選んでください。

> 保存先の指定は **タブを開いている間だけ** 有効です。ページを再読み込みしたら、また1回目の「保存」で選び直してください。

### 対応していないブラウザでは

Safari・Firefox・スマホでは直接ファイルに書き込めないため、「保存」は従来どおり **ダウンロード** になります。
ただし編集内容は **そのブラウザ内の下書きとして自動保存** されるので、
うっかりタブを閉じても次に開いたときに復元できます（復元するか破棄するかはバーで選べます）。
下書きは、`data/schedule.json` が更新されている場合は他の人の変更を巻き戻さないよう自動で破棄されます。

## 10. 複数人で編集するときの注意

ビュアーの保存は **ファイル全体を置き換える** 方式です。
2人が同時に編集して別々に書き出すと、後から差し替えたほうで前の変更が消えます。

- **編集は1人ずつ**（更新担当を決める）のが最も安全です。
- git CLI で push する運用なら、コンフリクトで気づけます。
  GitHub の Web UI から「Upload files」で上書きすると**警告なしに上書き**されるので避けてください。
- 前日から開きっぱなしのタブから書き出すと、その間の他人の変更が巻き戻ります。
  作業前にページを再読み込みしてください。
- 大量の入荷予定をまとめて入れるときは、ビュアーではなく
  `tools/import_csv.py`（追記マージ方式）を使うと安全です。
