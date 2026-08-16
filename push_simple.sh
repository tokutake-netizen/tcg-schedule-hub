#!/usr/bin/env bash
# 追加の権限承認なしで GitHub に公開する版。
# GitHub Actions を使わず、Pages を「main ブランチの /docs フォルダ」から配信します。
#
#   cd ~/Downloads/tcg-schedule-hub
#   bash push_simple.sh
#
set -euo pipefail

REPO="${REPO:-tcg-schedule-hub}"
cd "$(dirname "$0")"

say() { printf "\n\033[1;34m▶ %s\033[0m\n" "$1"; }
die() { printf "\n\033[1;31m✗ %s\033[0m\n" "$1"; exit 1; }

command -v git >/dev/null || die "git が見つかりません。"
command -v gh  >/dev/null || die "gh が見つかりません。brew install gh を実行してください。"
gh auth status >/dev/null 2>&1 || die "GitHub 未ログインです。gh auth login --web を実行してください。"

# ---------------------------------------------------------------- 安全確認
say "公開してはいけないファイルが含まれていないか確認しています"
if git ls-files --error-unmatch data/procurement.local.json >/dev/null 2>&1; then
  die "data/procurement.local.json が git 管理下にあります（仕入先・仕入単価が公開されます）。
   git rm --cached data/procurement.local.json を実行してから再度お試しください。"
fi
echo "  OK: 仕入データは含まれていません"

# ---------------------------------------------------------------- workflow を退避
if [ -e .github/workflows/build.yml ]; then
  say "GitHub Actions の設定を退避します（'workflow' 権限の承認を不要にするため）"
  mkdir -p disabled-workflows
  git mv .github/workflows/build.yml disabled-workflows/build.yml 2>/dev/null \
    || { mv .github/workflows/build.yml disabled-workflows/build.yml; git add -A; }
  rmdir .github/workflows .github 2>/dev/null || true
  echo "  → disabled-workflows/build.yml に移動しました"
  echo "     （後で 'workflow' 権限を付ければ .github/workflows/ に戻せます）"
fi

if [ -n "$(git status --porcelain)" ]; then
  git add -A
  git -c user.name="${GIT_NAME:-tokutake}" -c user.email="${GIT_EMAIL:-tokutake@beyondllc.io}" \
      commit -q -m "GitHub Pages を docs フォルダ配信に切り替え"
fi

# ---------------------------------------------------------------- push
OWNER="$(gh api user --jq .login)"
git remote get-url origin >/dev/null 2>&1 \
  || git remote add origin "https://github.com/${OWNER}/${REPO}.git"

say "push します"
git push -u origin main

# ---------------------------------------------------------------- Pages 有効化
say "GitHub Pages を有効化します（main ブランチの /docs）"
if gh api -X POST "repos/${OWNER}/${REPO}/pages" \
      -f 'source[branch]=main' -f 'source[path]=/docs' >/dev/null 2>&1; then
  echo "  有効化しました"
elif gh api -X PUT "repos/${OWNER}/${REPO}/pages" \
      -f 'source[branch]=main' -f 'source[path]=/docs' >/dev/null 2>&1; then
  echo "  設定を更新しました"
else
  echo "  自動設定できませんでした。ブラウザで次を開き、"
  echo "    https://github.com/${OWNER}/${REPO}/settings/pages"
  echo "  Source を「Deploy from a branch」→ Branch: main / フォルダ: /docs にしてください。"
fi

cat <<EOF

────────────────────────────────────────────────────────
 完了しました 🎉

 リポジトリ : https://github.com/${OWNER}/${REPO}
 ビュアー   : https://${OWNER}.github.io/${REPO}/
 ICS購読URL : https://${OWNER}.github.io/${REPO}/tcg-schedule.ics

 ※ 公開反映まで初回は 1〜3分ほどかかります。

 次にやること:
   1. Googleカレンダー →「他のカレンダー」の ＋ →「URLで追加」に上記 ICS URL を貼る
   2. カレンダーを社内メンバーに共有（設定と共有 → 特定のユーザーとの共有）

 今後データを更新するとき:
   python3 tools/build.py && git add -A && git commit -m "更新" && git push
   （build.py を先に実行するのを忘れずに。Actions が無いぶん自動再生成されません）
────────────────────────────────────────────────────────
EOF
