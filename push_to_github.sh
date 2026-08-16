#!/usr/bin/env bash
# GitHub へ公開する（初回のみ）。ダブルクリックではなくターミナルで実行してください。
#
#   cd ~/Downloads/tcg-schedule-hub
#   bash push_to_github.sh
#
set -euo pipefail

REPO="${REPO:-tcg-schedule-hub}"
VIS="${VIS:-public}"      # private にしたい場合:  VIS=private bash push_to_github.sh

cd "$(dirname "$0")"

say() { printf "\n\033[1;34m▶ %s\033[0m\n" "$1"; }
die() { printf "\n\033[1;31m✗ %s\033[0m\n" "$1"; exit 1; }

# ---------------------------------------------------------------- 事前チェック
say "環境を確認しています"
command -v git >/dev/null || die "git が見つかりません。Xcode Command Line Tools を入れてください: xcode-select --install"

if ! command -v gh >/dev/null; then
  echo "  GitHub CLI (gh) がありません。"
  if command -v brew >/dev/null; then
    echo "  Homebrew でインストールします…"
    brew install gh
  else
    die "Homebrew も無いようです。https://cli.github.com からインストールしてから再実行してください。"
  fi
fi

if ! gh auth status >/dev/null 2>&1; then
  say "GitHub にログインします（ブラウザが開きます）"
  gh auth login --web --git-protocol https -s workflow
fi

# .github/workflows/ を含むリポジトリの push には 'workflow' 権限が必要
if [ -d .github/workflows ] && ! gh auth status 2>&1 | grep -q "workflow"; then
  say "GitHub Actions の設定ファイルを含むため、'workflow' 権限を追加します"
  echo "  ブラウザが開きます。表示される8桁のコードを貼り付けて承認してください。"
  gh auth refresh -h github.com -s workflow
  # git が古い認証情報をキャッシュしている場合に備えて更新
  gh auth setup-git >/dev/null 2>&1 || true
fi

# ---------------------------------------------------------------- 安全確認
say "公開してはいけないファイルが含まれていないか確認しています"
if git ls-files --error-unmatch data/procurement.local.json >/dev/null 2>&1; then
  die "data/procurement.local.json が git の管理下に入っています（仕入先・仕入単価が公開されます）。
   git rm --cached data/procurement.local.json  を実行してから再度お試しください。"
fi
echo "  OK: 仕入データは含まれていません"

if [ ! -d .git ]; then
  git init -b main
fi
# 未コミットの変更があればまとめてコミットしておく
if [ -n "$(git status --porcelain)" ]; then
  say "未コミットの変更をコミットします"
  git add -A
  git -c user.name="${GIT_NAME:-tokutake}" -c user.email="${GIT_EMAIL:-tokutake@beyondllc.io}" \
      commit -q -m "更新" || true
fi

# ---------------------------------------------------------------- 作成と push
OWNER="$(gh api user --jq .login)"
say "リポジトリ ${OWNER}/${REPO} を ${VIS} で作成して push します"

if gh repo view "${OWNER}/${REPO}" >/dev/null 2>&1; then
  echo "  既に存在するので push だけ行います"
  git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/${OWNER}/${REPO}.git"
  git push -u origin main
else
  gh repo create "${REPO}" --"${VIS}" --source=. --remote=origin --push \
    --description "カードゲーム商品の発売・再販・法人入荷スケジュールをGoogleカレンダー連携＋社内共有ビュアーで一元管理"
fi

# ---------------------------------------------------------------- Pages 有効化
if [ "${VIS}" = "public" ]; then
  say "GitHub Pages を有効化します"
  gh api -X POST "repos/${OWNER}/${REPO}/pages" \
     -f 'build_type=workflow' >/dev/null 2>&1 \
  || gh api -X PUT "repos/${OWNER}/${REPO}/pages" -f 'build_type=workflow' >/dev/null 2>&1 \
  || echo "  自動設定できませんでした。Settings → Pages → Source を「GitHub Actions」にしてください。"
fi

# ---------------------------------------------------------------- 完了
cat <<EOF

────────────────────────────────────────────────────────
 完了しました 🎉

 リポジトリ : https://github.com/${OWNER}/${REPO}
 ビュアー   : https://${OWNER}.github.io/${REPO}/
 ICS購読URL : https://${OWNER}.github.io/${REPO}/tcg-schedule.ics

 ※ ビュアーとICSの公開まで、初回は数分かかります。
    進捗は https://github.com/${OWNER}/${REPO}/actions で確認できます。

 次にやること:
   1. Googleカレンダー →「他のカレンダー」の ＋ →「URLで追加」に上記 ICS URL を貼る
   2. カレンダーを社内メンバーに共有（設定と共有 → 特定のユーザーとの共有）
────────────────────────────────────────────────────────
EOF
