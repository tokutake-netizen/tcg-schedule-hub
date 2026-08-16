# GitHub への公開手順（初回のみ）

このプロジェクトは既に git コミット済みです。以下を **ご自身のMacのターミナル** で実行してください。

## 1. リポジトリを作って push

```bash
cd ~/Downloads/tcg-schedule-hub     # 解凍した場所

# GitHub CLI がある場合（推奨・これだけで公開まで完了）
gh repo create tcg-schedule-hub --public --source=. --remote=origin --push

# GitHub CLI がない場合は https://github.com/new で
# 「tcg-schedule-hub」を Public で作成（README等は追加しない）してから
git remote add origin https://github.com/tokutake-netizen/tcg-schedule-hub.git
git push -u origin main
```

`gh` が未インストールなら `brew install gh && gh auth login` で入ります。

## 2. GitHub Pages を有効化

リポジトリの **Settings → Pages → Build and deployment → Source** を
**「GitHub Actions」** に設定します。

同梱の `.github/workflows/build.yml` が push のたびに
`data/schedule.json` を検証 → `docs/` を再生成 → Pages へ自動デプロイします。

数分後、以下が公開されます。

- ビュアー: `https://tokutake-netizen.github.io/tcg-schedule-hub/`
- ICS: `https://tokutake-netizen.github.io/tcg-schedule-hub/tcg-schedule.ics`

## 3. Googleカレンダーで購読

Googleカレンダー → 「他のカレンダー」の **＋ → URLで追加** に上記 ICS URL を貼り付け。
以後、`git push` するだけで社内全員のカレンダーに反映されます。

## 4. 社内メンバーへ共有

- ビュアーURL をブックマーク共有
- 購読したカレンダーを Googleカレンダーの設定から社内メンバーに共有

---

## ⚠️ 公開前の確認

Public リポジトリにする場合、**仕入先・仕入単価は絶対に `data/schedule.json` に書かないでください。**
ビュアーの「JSON書き出し」は仕入情報を `data/procurement.local.json`（.gitignore 済み）へ
自動的に分離します。この2ファイル構成のまま運用すれば、公開されるのは発売・再販スケジュールだけです。

`git status` に `procurement.local.json` が出ていないことを、初回 push の前に確認してください。

## 補足: リポジトリを Private にしたい場合

`gh repo create tcg-schedule-hub --private --source=. --remote=origin --push`

ただし Private リポジトリの GitHub Pages は有料プラン（Pro / Team 以上）が必要です。
無料プランで非公開運用したい場合は、Pages を使わず
`build/viewer_standalone.html` を社内共有ドライブに置く運用にしてください。
