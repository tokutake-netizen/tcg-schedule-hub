#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
過去発売商品（アーカイブ）を schedule.json の products にマージする一度きりのシードスクリプト。

再販が発生したときにビュアーのプルダウンから選べるようにするための「商品マスター」を作る。
登録される商品は status="発売済", archived=true が付く。
実行は冪等（同じ id は上書き）。

    python3 tools/seed_archive.py && python3 tools/build.py
"""
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "schedule.json")

TK = {
    "ポケモンカードゲーム": "pokemon",
    "遊戯王OCG": "yugioh",
    "遊戯王ラッシュデュエル": "yugioh-rush",
    "ONE PIECEカードゲーム": "onepiece",
    "ドラゴンボールスーパーカードゲーム フュージョンワールド": "dbfw",
    "UNION ARENA": "unionarena",
    "デュエル・マスターズ": "duelmasters",
}
PREFIX = {"pokemon": "pkm", "yugioh": "ygo", "yugioh-rush": "ygorush",
          "onepiece": "op", "dbfw": "dbfw", "unionarena": "ua", "duelmasters": "dm"}

# (タイトル, 商品名, 型番, 種別, 発売日, 価格, 出典URL)
A = [
# ---- ポケモンカードゲーム ----
("ポケモンカードゲーム","スカーレット&バイオレット 強化拡張パック「楽園ドラゴーナ」","SV7a","強化拡張パック","2024-09-13","税込180円","https://www.pokemon-card.com/products/sv/sv7a.html"),
("ポケモンカードゲーム","スカーレット&バイオレット 拡張パック「超電ブレイカー」","SV8","拡張パック","2024-10-18","税込180円","https://www.pokemon-card.com/ex/sv8/index.html"),
("ポケモンカードゲーム","スカーレット&バイオレット スタートデッキ Generations",None,"スタートデッキ","2024-11-22","税込850円","https://www.pokemon-card.com/ex/svm/index.html"),
("ポケモンカードゲーム","スカーレット&バイオレット スタートデッキ Generations スペシャルバトルセット",None,"スペシャルセット","2024-11-22","税込4,620円","https://www.pokemon-card.com/ex/svm/index.html"),
("ポケモンカードゲーム","スカーレット&バイオレット ハイクラスパック「テラスタルフェスex」","SV8a","ハイクラスパック","2024-12-06","税込550円","https://www.pokemon-card.com/ex/sv8a/index.html"),
("ポケモンカードゲーム","スカーレット&バイオレット 拡張パック「バトルパートナーズ」","SV9","拡張パック","2025-01-24","税込180円","https://www.pokemon-card.com/ex/sv9/index.html"),
("ポケモンカードゲーム","スカーレット&バイオレット デッキビルドBOX「バトルパートナーズ」",None,"デッキビルドBOX","2025-01-24","税込4,200円","https://www.pokemon-card.com/ex/sv9/index.html"),
("ポケモンカードゲーム","スカーレット&バイオレット コレクションファイルセット N",None,"スペシャルセット","2025-01-24","税込2,420円","https://www.pokemon-card.com/ex/sv9/index.html"),
("ポケモンカードゲーム","スカーレット&バイオレット コレクションファイルセット リーリエ",None,"スペシャルセット","2025-01-24","税込2,420円","https://www.pokemon-card.com/ex/sv9/index.html"),
("ポケモンカードゲーム","スカーレット&バイオレット スターターセットex「マリィのモルペコ&オーロンゲex」","SVO","スターターセットex","2025-02-21","税込1,800円","https://www.pokemon-card.com/products/sv/svo.html"),
("ポケモンカードゲーム","スカーレット&バイオレット スターターセットex「ダイゴのダンバル&メタグロスex」","SVO","スターターセットex","2025-02-21","税込1,800円","https://www.pokemon-card.com/products/sv/svo.html"),
("ポケモンカードゲーム","スカーレット&バイオレット 強化拡張パック「熱風のアリーナ」","SV9a","強化拡張パック","2025-03-14","税込180円","https://www.pokemon-card.com/products/sv/sv9a.html"),
("ポケモンカードゲーム","スカーレット&バイオレット 拡張パック「ロケット団の栄光」","SV10","拡張パック","2025-04-18","税込180円","https://www.pokemon-card.com/ex/sv10/index.html"),
("ポケモンカードゲーム","スカーレット&バイオレット「ロケット団の栄光」アタッシュケースセット",None,"スペシャルセット","2025-04-18","税込14,900円","https://www.pokemon-card.com/ex/sv10/index.html"),
("ポケモンカードゲーム","スカーレット&バイオレット 拡張パック「ブラックボルト」","SV11B","拡張パック","2025-06-06","税込290円","https://www.pokemon-card.com/ex/sv11/index.html"),
("ポケモンカードゲーム","スカーレット&バイオレット 拡張パック「ホワイトフレア」","SV11W","拡張パック","2025-06-06","税込290円","https://www.pokemon-card.com/ex/sv11/index.html"),
("ポケモンカードゲーム","スカーレット&バイオレット 拡張パックデラックス「ブラックボルト」","SV11B","拡張パックデラックス","2025-06-06","税込1,450円","https://www.pokemon-card.com/ex/sv11/index.html"),
("ポケモンカードゲーム","スカーレット&バイオレット 拡張パックデラックス「ホワイトフレア」","SV11W","拡張パックデラックス","2025-06-06","税込1,450円","https://www.pokemon-card.com/ex/sv11/index.html"),
("ポケモンカードゲーム","スカーレット&バイオレット「ブラックボルト&ホワイトフレア」カードファイルセット",None,"スペシャルセット","2025-06-06","税込2,640円","https://www.pokemon-card.com/ex/sv11/index.html"),
("ポケモンカードゲーム","MEGA 拡張パック「メガブレイブ」","M1L","拡張パック","2025-08-01","税込180円","https://www.pokemon-card.com/ex/m1/index.html"),
("ポケモンカードゲーム","MEGA 拡張パック「メガシンフォニア」","M1S","拡張パック","2025-08-01","税込180円","https://www.pokemon-card.com/ex/m1/index.html"),
("ポケモンカードゲーム","MEGA プレミアムトレーナーボックス MEGA",None,"スペシャルセット","2025-08-01","税込6,350円","https://www.pokemon-card.com/ex/m1/index.html"),
("ポケモンカードゲーム","MEGA スターターセットMEGA「メガゲンガーex」",None,"スターターセット","2025-09-05","税込1,800円","https://www.pokemon-card.com/info/005175.html"),
("ポケモンカードゲーム","MEGA スターターセットMEGA「メガディアンシーex」",None,"スターターセット","2025-09-05","税込1,800円","https://www.pokemon-card.com/info/005175.html"),
("ポケモンカードゲーム","MEGA 拡張パック「インフェルノX」","M2","拡張パック","2025-09-26","税込180円","https://www.pokemon-card.com/ex/m2/"),
("ポケモンカードゲーム","MEGA ハイクラスパック「MEGAドリームex」","M2a","ハイクラスパック","2025-11-28","税込550円","https://www.pokemon-card.com/ex/m2a/index.html"),
("ポケモンカードゲーム","スタートデッキ100 バトルコレクション",None,"スタートデッキ","2025-12-19","税込891円","https://www.pokemon-card.com/"),
("ポケモンカードゲーム","MEGA 拡張パック「ムニキスゼロ」","M3","拡張パック","2026-01-23","税込180円","https://www.pokemon-card.com/ex/m3/"),
("ポケモンカードゲーム","MEGA スペシャルカードセット「メガエルレイドex」",None,"スペシャルセット","2026-01-23","税込1,980円","https://www.pokemon-card.com/ex/m3/"),
("ポケモンカードゲーム","MEGA 拡張パック「ニンジャスピナー」","M4","拡張パック","2026-03-13","税込180円","https://www.pokemon-card.com/ex/m4/index.html"),
("ポケモンカードゲーム","MEGA 拡張パック「アビスアイ」","M5","拡張パック","2026-05-22","税込200円","https://www.pokemon-card.com/ex/m5/"),
("ポケモンカードゲーム","MEGA 拡張パック「ストームエメラルダ」","M6","拡張パック","2026-07-31","税込200円","https://www.pokemon-card.com/ex/m6/index.html"),
("ポケモンカードゲーム","MEGA スターターセットex「イーブイex」","ME","スターターセットex","2026-07-31","税込1,800円","https://www.pokemon-card.com/ex/me/index.html"),
("ポケモンカードゲーム","MEGA スターターセットex「ゾロア&ゾロアークex」","ME","スターターセットex","2026-07-31","税込1,800円","https://www.pokemon-card.com/ex/me/index.html"),
("ポケモンカードゲーム","MEGA スターターセットex「ニャオハ&マスカーニャex」","ME","スターターセットex","2026-07-31","税込1,800円","https://www.pokemon-card.com/ex/me/index.html"),
# ---- ONE PIECEカードゲーム ----
("ONE PIECEカードゲーム","ブースターパック 新たなる皇帝【OP-09】","OP-09","ブースターパック","2024-08-31","税込220円（参考）","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","ブースターパック 王族の血統【OP-10】","OP-10","ブースターパック","2024-11-30","税込220円（参考）","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキEX ギア5【ST-21】","ST-21","スタートデッキEX","2024-12-21","税込3,190円","https://one-piece.com/news/70387/index.html"),
("ONE PIECEカードゲーム","エクストラブースター Anime 25th collection【EB-02】","EB-02","エクストラブースター","2025-01-25","税込220円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","ブースターパック 神速の拳【OP-11】","OP-11","ブースターパック","2025-03-01","税込220円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキ エース&ニューゲート【ST-22】","ST-22","スタートデッキ","2025-04-26","税込1,430円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","ブースターパック 師弟の絆【OP-12】","OP-12","ブースターパック","2025-05-31","税込220円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキ 赤 シャンクス【ST-23】","ST-23","スタートデッキ","2025-06-28","税込550円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキ 緑 ジュエリー・ボニー【ST-24】","ST-24","スタートデッキ","2025-06-28","税込550円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキ 青 バギー【ST-25】","ST-25","スタートデッキ","2025-06-28","税込550円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキ 紫黒 モンキー・D・ルフィ【ST-26】","ST-26","スタートデッキ","2025-06-28","税込550円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキ 黒 マーシャル・D・ティーチ【ST-27】","ST-27","スタートデッキ","2025-06-28","税込550円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキ 緑黄 ヤマト【ST-28】","ST-28","スタートデッキ","2025-06-28","税込550円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","プレミアムブースター ONE PIECE CARD THE BEST vol.2【PRB-02】","PRB-02","プレミアムブースター","2025-07-26","税込550円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","ブースターパック 受け継がれる意志【OP-13】","OP-13","ブースターパック","2025-08-23","税込220円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","エクストラブースター ONE PIECE Heroines Edition【EB-03】","EB-03","エクストラブースター","2025-10-25","税込220円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","ブースターパック 蒼海の七傑【OP-14】","OP-14","ブースターパック","2025-11-22","税込220円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキ EGGHEAD【ST-29】","ST-29","スタートデッキ","2025-12-20","税込1,430円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","エクストラブースター EGGHEAD CRISIS【EB-04】","EB-04","エクストラブースター","2026-01-31","税込220円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","ブースターパック 神の島の冒険【OP-15】","OP-15","ブースターパック","2026-02-28","税込220円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキEX ルフィ&エース【ST-30】","ST-30","スタートデッキEX","2026-04-11","税込1,980円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","ブースターパック 決戦の刻【OP-16】","OP-16","ブースターパック","2026-05-30","税込220円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキ 赤 モンキー・D・ルフィ【ST-31】","ST-31","スタートデッキ","2026-07-11","税込550円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキ 緑 ロロノア・ゾロ【ST-32】","ST-32","スタートデッキ","2026-07-11","税込550円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキ 青 クザン【ST-33】","ST-33","スタートデッキ","2026-07-11","税込550円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキ 紫 シャーロット・カタクリ【ST-34】","ST-34","スタートデッキ","2026-07-11","税込550円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキ 赤黒 サボ【ST-35】","ST-35","スタートデッキ","2026-07-11","税込550円","https://www.onepiece-cardgame.com/products/?view=normal"),
("ONE PIECEカードゲーム","スタートデッキ 黄 ユースタス・キッド【ST-36】","ST-36","スタートデッキ","2026-07-11","税込550円","https://www.onepiece-cardgame.com/products/?view=normal"),
# ---- 遊戯王OCG ----
("遊戯王OCG","ALLIANCE INSIGHT","ALIN","基本パック","2025-01-25","税込176円","https://www.yugioh-card.com/japan/products/alin/"),
("遊戯王OCG","QUARTER CENTURY ART COLLECTION","QCAC","スペシャルパック","2025-02-22","税込385円","https://www.yugioh-card.com/japan/products/qcac/"),
("遊戯王OCG","デッキビルドパック ジャスティス・ハンターズ","DBJH","デッキビルドパック","2025-03-22","税込176円","https://www.yugioh-card.com/japan/products/dbjh/"),
("遊戯王OCG","DUELIST ADVANCE","DUAD","基本パック","2025-04-26","税込176円","https://www.yugioh-card.com/japan/products/duad/"),
("遊戯王OCG","TACTICAL-TRY DECK 超骸装部隊R-ACE","TT02A","構築済みデッキ","2025-05-24","税込1,100円","https://www.yugioh-card.com/japan/products/tt02a/"),
("遊戯王OCG","TACTICAL-TRY DECK 退魔天使エクソシスター","TT02B","構築済みデッキ","2025-05-24","税込1,100円","https://www.yugioh-card.com/japan/products/tt02b/"),
("遊戯王OCG","TACTICAL-TRY PACK －黒魔導・HERO・御巫－","TTP1","コンセプトパック","2025-06-28","税込176円","https://www.yugioh-card.com/japan/products/ttp1/"),
("遊戯王OCG","DOOM OF DIMENSIONS","DOOD","基本パック","2025-07-26","税込176円","https://www.yugioh-card.com/japan/products/dood/"),
("遊戯王OCG","デッキビルドパック ファントム・リベンジャーズ","DBPR","デッキビルドパック","2025-08-23","税込176円","https://www.yugioh-card.com/japan/products/dbpr/"),
("遊戯王OCG","LIMITED PACK WORLD CHAMPIONSHIP 2025","25LP","スペシャルパック","2025-08-30","税込385円","https://www.yugioh-card.com/japan/products/25lp/"),
("遊戯王OCG","STRUCTURE DECK －パワー・オブ・フェローズ－","SD48","ストラクチャーデッキ","2025-09-06","税込1,430円","https://www.yugioh-card.com/japan/products/sd48/"),
("遊戯王OCG","WORLD PREMIERE PACK 2025","WPP6","コンセプトパック","2025-09-27","税込176円","https://www.yugioh-card.com/japan/products/wpp6/"),
("遊戯王OCG","BURST PROTOCOL","BPRO","基本パック","2025-10-25","税込176円","https://www.yugioh-card.com/japan/products/bpro/"),
("遊戯王OCG","THE CHRONICLES DECK 白の物語","CH01","構築済みデッキ","2025-10-25","税込1,430円","https://www.yugioh-card.com/japan/products/ch01/"),
("遊戯王OCG","PREMIUM PACK 2026","26PP","スペシャルパック","2025-12-20","税込2,530円","https://www.yugioh-card.com/japan/products/26pp/"),
("遊戯王OCG","BLAZING DOMINION","BLZD","基本パック","2026-01-24","税込176円","https://www.yugioh-card.com/japan/products/blzd/"),
("遊戯王OCG","THE CHRONICLES DECK 精霊術の使い手","CH02","構築済みデッキ","2026-01-24","税込1,430円","https://www.yugioh-card.com/japan/products/ch02/"),
("遊戯王OCG","LIMIT OVER COLLECTION －THE HEROES－","LOCH","スペシャルパック","2026-02-28","税込385円","https://www.yugioh-card.com/japan/products/loch/"),
("遊戯王OCG","LIMIT OVER COLLECTION －THE RIVALS－","LOCR","スペシャルパック","2026-03-20","税込385円","https://www.yugioh-card.com/japan/products/locr/"),
("遊戯王OCG","CHAOS ORIGINS","CORI","基本パック","2026-04-25","税込198円","https://www.yugioh-card.com/japan/products/cori/"),
("遊戯王OCG","REVOLUTION BOOSTER －トゥーン・ウィッチクラフト・破械－","RV01","コンセプトパック","2026-05-30","税込264円","https://www.yugioh-card.com/japan/products/rv01/"),
("遊戯王OCG","WORLD PREMIERE PACK 2026","WPP7","コンセプトパック","2026-06-27","税込198円","https://www.yugioh-card.com/japan/products/wpp7/"),
("遊戯王OCG","BEYOND THE BRAVE","BETB","基本パック","2026-07-18","税込198円","https://www.yugioh-card.com/japan/products/betb/"),
("遊戯王OCG","UTILITY SELECTION","UT01","スペシャルパック","2026-08-08","税込396円","https://www.yugioh-card.com/japan/products/ut01/"),
# ---- 遊戯王ラッシュデュエル ----
("遊戯王ラッシュデュエル","トリプルビルドパック エボリューション・インパクト","TB02","基本パック","2025-01-11","税込176円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","悠久のギャラクティカ","KP20","基本パック","2025-02-08","税込176円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","ストラクチャーデッキ キメラテック・サイバー","SD0C","ストラクチャーデッキ","2025-03-08","税込1,320円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","ストラクチャーデッキ ハーピィ・レディ・シスターズ","SD0D","ストラクチャーデッキ","2025-03-08","税込1,320円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","5th ANNIVERSARY PACK","5th1","スペシャルパック","2025-04-12","税込385円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","ストラクチャーデッキ 黒魔術の儀式","SD0E","ストラクチャーデッキ","2025-04-26","税込1,320円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","進撃のアクセルロード","KP21","基本パック","2025-05-31","税込176円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","アドバンスパック デビルズ・セレモニー","AP01","スペシャルパック","2025-07-12","税込242円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","戦慄のアウターバース","KP22","基本パック","2025-08-09","税込176円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","ストラクチャーデッキ 帝王の凱旋","SD0F","ストラクチャーデッキ","2025-09-20","税込1,320円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","オーバーラッシュパック3","ORP3","スペシャルパック","2025-10-18","税込242円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","新星のギアスチャージ","KP23","基本パック","2025-11-29","税込176円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","アドバンスパック リベンジ・ハーツ","AP02","スペシャルパック","2026-01-10","税込242円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","深淵のオーバーフォース","KP24","基本パック","2026-02-14","税込176円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","オーバーラッシュパック4","ORP4","スペシャルパック","2026-04-11","税込264円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","極光のライジング","KP25","基本パック","2026-05-23","税込198円","https://www.konami.com/yugioh/rushduel/products/"),
("遊戯王ラッシュデュエル","アドバンスパック ユニオン・ベース","AP03","スペシャルパック","2026-07-11","税込264円","https://www.konami.com/yugioh/rushduel/products/"),
# ---- ドラゴンボールSCG フュージョンワールド ----
("ドラゴンボールスーパーカードゲーム フュージョンワールド","ブースターパック 未知なる冒険【FB05】","FB-05","ブースターパック","2025-02-08","税込220円","https://www.dbs-cardgame.com/fw/ja/products/"),
("ドラゴンボールスーパーカードゲーム フュージョンワールド","ブースターパック 迫り来る脅威【FB06】","FB-06","ブースターパック","2025-04-26","税込220円","https://www.dbs-cardgame.com/fw/ja/products/"),
("ドラゴンボールスーパーカードゲーム フュージョンワールド","スタートデッキ -ベジータ(ミニ) 超サイヤ人3-【FS08】","FS-08","スタートデッキ","2025-04-26","税込990円","https://www.dbs-cardgame.com/fw/ja/products/"),
("ドラゴンボールスーパーカードゲーム フュージョンワールド","スタートデッキEX シャロット【FS09】","FS-09","スタートデッキEX","2025-06-14","税込2,640円","https://www.dbs-cardgame.com/fw/ja/products/"),
("ドラゴンボールスーパーカードゲーム フュージョンワールド","スタートデッキEX ジブレット【FS10】","FS-10","スタートデッキEX","2025-06-14","税込2,640円","https://www.dbs-cardgame.com/fw/ja/products/"),
("ドラゴンボールスーパーカードゲーム フュージョンワールド","MANGA BOOSTER 01【SB01】","SB-01","マンガブースター","2025-06-28","税込330円","https://www.dbs-cardgame.com/fw/ja/products/"),
("ドラゴンボールスーパーカードゲーム フュージョンワールド","ブースターパック 神龍への願い【FB07】","FB-07","ブースターパック","2025-09-13","税込220円","https://www.dbs-cardgame.com/fw/ja/products/"),
("ドラゴンボールスーパーカードゲーム フュージョンワールド","MANGA BOOSTER 02【SB02】","SB-02","マンガブースター","2025-11-08","税込330円","https://www.dbs-cardgame.com/fw/ja/products/"),
("ドラゴンボールスーパーカードゲーム フュージョンワールド","ブースターパック 誇り高き戦闘民族【FB08】","FB-08","ブースターパック","2025-12-13","税込220円","https://www.dbs-cardgame.com/fw/ja/products/"),
("ドラゴンボールスーパーカードゲーム フュージョンワールド","ブースターパック DUAL EVOLUTION【FB09】","FB-09","ブースターパック","2026-03-14","税込220円","https://www.dbs-cardgame.com/fw/ja/products/"),
("ドラゴンボールスーパーカードゲーム フュージョンワールド","スタートデッキEX 進化の境地【FS11】","FS-11","スタートデッキEX","2026-03-14","税込2,640円","https://www.dbs-cardgame.com/fw/ja/products/"),
("ドラゴンボールスーパーカードゲーム フュージョンワールド","スタートデッキEX 気の躍動【FS12】","FS-12","スタートデッキEX","2026-03-14","税込2,640円","https://www.dbs-cardgame.com/fw/ja/products/"),
("ドラゴンボールスーパーカードゲーム フュージョンワールド","ブースターパック CROSS FORCE【FB10】","FB-10","ブースターパック","2026-06-13","税込220円","https://www.dbs-cardgame.com/fw/ja/products/"),
("ドラゴンボールスーパーカードゲーム フュージョンワールド","STORY BOOSTER 01【ST01】","ST-01","ストーリーブースター","2026-08-08","税込330円","https://www.dbs-cardgame.com/fw/ja/products/"),
# ---- UNION ARENA ----
("UNION ARENA","ブースターパック 2.5次元の誘惑【UA33BT】","UA33BT","ブースターパック","2025-01-17","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック コードギアス 奪還のロゼ【UA34BT】","UA34BT","ブースターパック","2025-02-14","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック ワンパンマン【UA35BT】","UA35BT","ブースターパック","2025-02-28","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","スタートデッキ ワンパンマン【UA35ST】","UA35ST","スタートデッキ","2025-02-28","税込1,650円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 「マクロス」シリーズ【UA36BT】","UA36BT","ブースターパック","2025-03-14","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 鋼の錬金術師 FULLMETAL ALCHEMIST【UA37BT】","UA37BT","ブースターパック","2025-04-25","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック WIND BREAKER【UA38BT】","UA38BT","ブースターパック","2025-04-25","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 『キン肉マン』完璧超人始祖編【UA39BT】","UA39BT","ブースターパック","2025-05-16","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック Re:ゼロから始める異世界生活【UA40BT】","UA40BT","ブースターパック","2025-06-27","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 進撃の巨人 Vol.2【EX10BT】","EX10BT","ブースターパック","2025-06-27","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","NEW CARD SELECTION BLEACH 千年血戦篇",None,"コレクション商品","2025-06-27","税込2,640円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック るろうに剣心 －明治剣客浪漫譚－【UA41BT】","UA41BT","ブースターパック","2025-07-25","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 〈物語〉シリーズ【UA42BT】","UA42BT","ブースターパック","2025-07-25","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック SAKAMOTO DAYS【UA43BT】","UA43BT","ブースターパック","2025-08-29","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック アークナイツ Vol.2【EX11BT】","EX11BT","ブースターパック","2025-09-26","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 『ヱヴァンゲリヲン新劇場版』【UA44BT】","UA44BT","ブースターパック","2025-10-04","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 仮面ライダー Vol.2【EX12BT】","EX12BT","ブースターパック","2025-10-31","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック To LOVEる-とらぶる- Memory of Heroines【UA45BT】","UA45BT","ブースターパック","2025-11-14","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック カグラバチ【UA46BT】","UA46BT","ブースターパック","2025-12-19","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 「東京喰種トーキョーグール」シリーズ【UA47BT】","UA47BT","ブースターパック","2025-12-19","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","プレシャスブースターパック アイドルマスター シャイニーカラーズ【PC01BT】","PC01BT","プレシャスブースター","2026-01-16","税込495円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック キングダム【UA48BT】","UA48BT","ブースターパック","2026-01-30","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","プレシャスブースターパック 勝利の女神：NIKKE【PC02BT】","PC02BT","プレシャスブースター","2026-02-13","税込495円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 魔都精兵のスレイブ【UA49BT】","UA49BT","ブースターパック","2026-02-27","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 学園アイドルマスター Vol.2【EX13BT】","EX13BT","ブースターパック","2026-03-13","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 俺だけレベルアップな件【UA51BT】","UA51BT","ブースターパック","2026-04-24","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 陰の実力者になりたくて！【UA52BT】","UA52BT","ブースターパック","2026-05-22","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック チェンソーマン【UA53BT】","UA53BT","ブースターパック","2026-05-22","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 犬夜叉【UA50BT】","UA50BT","ブースターパック","2026-05-29","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 「マクロス」シリーズ Vol.2【EX14BT】","EX14BT","ブースターパック","2026-06-19","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック 無職転生 ～異世界行ったら本気だす～【UA54BT】","UA54BT","ブースターパック","2026-06-19","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
("UNION ARENA","ブースターパック アイドルマスター シンデレラガールズ【UA55BT】","UA55BT","ブースターパック","2026-07-31","税込385円","https://www.unionarena-tcg.com/jp/products/index.php"),
# ---- デュエル・マスターズ ----
("デュエル・マスターズ","いきなりつよいデッキ 技の王道","DM25-SD1","構築済みデッキ","2025-04-12","税込550円","https://dm.takaratomy.co.jp/product/dm25sd1/"),
("デュエル・マスターズ","いきなりつよいデッキ 力の王道","DM25-SD2","構築済みデッキ","2025-04-12","税込550円","https://dm.takaratomy.co.jp/product/dm25sd2/"),
("デュエル・マスターズ","王道W 第1弾 邪神vs邪神 ～ソウル・オブ・ジ・アビス～","DM25-RP1","拡張パック","2025-04-19","1パック 税込200円 / 1BOX 税込6,000円","https://dm.takaratomy.co.jp/product/dm25rp1/"),
("デュエル・マスターズ","王道W 第2弾 邪神vs邪神Ⅱ ～ジャシン・イン・ザ・シェル～","DM25-RP2","拡張パック","2025-06-21","1パック 税込200円 / 1BOX 税込6,000円","https://dm.takaratomy.co.jp/product/dm25rp2/"),
("デュエル・マスターズ","愛感謝祭 ヒロインBEST","DM25-EX1","拡張パック","2025-07-19","1パック 税込330円 / 1BOX 税込5,280円","https://dm.takaratomy.co.jp/product/dm25ex1/"),
("デュエル・マスターズ","ドリーム英雄譚デッキ ボルシャックの書","DM25-BD1","構築済みデッキ","2025-08-09","税込4,950円","https://dm.takaratomy.co.jp/product/dm25bd1/"),
("デュエル・マスターズ","ドリーム英雄譚デッキ アルカディアスの書","DM25-BD2","構築済みデッキ","2025-08-09","税込4,950円","https://dm.takaratomy.co.jp/product/dm25bd2/"),
("デュエル・マスターズ","王道W 第3弾 邪神vs時皇 ～ビヨンド・ザ・タイム～","DM25-RP3","拡張パック","2025-09-20","1パック 税込200円 / 1BOX 税込6,000円","https://dm.takaratomy.co.jp/product/dm25rp3/"),
("デュエル・マスターズ","王道vs邪道 デュエキングWDreaM 2025","DM25-EX2","拡張パック","2025-10-18","1パック 税込550円 / 1BOX 税込5,500円","https://dm.takaratomy.co.jp/product/dm25ex2/"),
("デュエル・マスターズ","ドリーム英雄譚デッキ グレンモルトの書","DM25-BD3","構築済みデッキ","2025-11-15","税込6,600円","https://dm.takaratomy.co.jp/product/dm25bd3/"),
("デュエル・マスターズ","王道W 第4弾 終淵 ～LOVE＆ABYSS～","DM25-RP4","拡張パック","2025-12-20","1パック 税込200円 / 1BOX 税込6,000円","https://dm.takaratomy.co.jp/product/dm25rp4/"),
("デュエル・マスターズ","邪神爆発デュエナマイトパック「王道W」","DM25-EX3","拡張パック","2026-01-17","1パック 税込1,485円 / 1BOX 税込11,880円","https://dm.takaratomy.co.jp/product/dm25ex3/"),
("デュエル・マスターズ","エピソード4 パンドラ・ウォーズ","DM25-EX4","拡張パック","2026-02-14","1パック 税込385円 / 1BOX 税込6,160円","https://dm.takaratomy.co.jp/product/dm25ex4/"),
("デュエル・マスターズ","ドキドキつよいデッキ 25の王道","DM26-SD1","構築済みデッキ","2026-04-04","税込1,100円","https://dm.takaratomy.co.jp/product/dm26sd1/"),
("デュエル・マスターズ","逆札篇 第1弾 逆転神VS切札竜","DM26-RP1","拡張パック","2026-04-11","1パック 税込200円 / 1BOX 税込6,000円","https://dm.takaratomy.co.jp/product/dm26rp1/"),
("デュエル・マスターズ","ますますつよいパック 25の援軍","DM26-EX1","拡張パック","2026-05-16","1パック 税込275円 / 1BOX 税込6,875円","https://dm.takaratomy.co.jp/product/dm26ex1/"),
("デュエル・マスターズ","逆札篇 第2弾 燃えろ禁断！逆転のドギラゴン革命!!","DM26-RP2","拡張パック","2026-06-13","1パック 税込200円 / 1BOX 税込6,000円","https://dm.takaratomy.co.jp/product/dm26rp2/"),
("デュエル・マスターズ","悪感謝祭 カリスマBEST","DM26-EX2","拡張パック","2026-07-18","1パック 税込385円 / 1BOX 税込6,160円","https://dm.takaratomy.co.jp/product/dm26ex2/"),
("デュエル・マスターズ","キャラプレミアムパック ドラゴン娘になりたくないっ！ 文化祭だョ！全員集合!!ドラ娘100％パック","DM26-EX3","キャラプレミアムパック","2026-08-08","1パック 税込440円 / 1BOX 税込6,160円","https://dm.takaratomy.co.jp/product/dm26ex3/"),
]


def slug(s):
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:28] or "x"


def main():
    with open(SRC, encoding="utf-8") as f:
        data = json.load(f)

    # 【重要】ここで生成される id は Notion の「管理ID」と ICS の UID の突合キーになる。
    # 商品名を書き換えてから再実行すると別IDが振られ、Notion に重複ページ・
    # カレンダーに重複イベントが生まれる。既にシード済みなら --force が必要。
    if any(p.get("archived") for p in data["products"]) and "--force" not in sys.argv:
        raise SystemExit(
            "アーカイブ商品は既に登録済みです。\n"
            "このスクリプトを再実行すると id が振り直され、Notion・カレンダーに重複が発生する\n"
            "おそれがあります。商品を1件だけ直したい場合は data/schedule.json を直接編集するか、\n"
            "tools/import_csv.py をお使いください。\n"
            "それでも実行する場合は --force を付けてください。")
    by_id = {p["id"]: p for p in data["products"]}
    used = set(by_id)
    added = updated = 0

    for title, name, code, cat, date, price, url in A:
        tk = TK[title]
        base = "%s-%s" % (PREFIX[tk], slug(code) if code else slug(name))
        pid, n = base, 2
        while pid in used and by_id.get(pid, {}).get("product_name") != name:
            pid = "%s-%d" % (base, n); n += 1
        used.add(pid)

        rec = {
            "id": pid, "title_key": tk, "product_name": name,
            "code": code, "category": cat, "release_date": date,
            "date_precision": "day", "event_type": "release",
            "msrp": price, "source_url": url, "confidence": "high",
            "note": "", "status": "発売済", "archived": True,
        }
        if pid in by_id:
            by_id[pid].update(rec); updated += 1
        else:
            rec["procurements"] = []
            data["products"].append(rec); by_id[pid] = rec; added += 1

    data["products"].sort(key=lambda p: (p.get("release_date") or "", p.get("id") or ""))
    with open(SRC, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("アーカイブ商品マスター: 追加 %d / 更新 %d（合計 %d商品）" % (added, updated, len(data["products"])))


if __name__ == "__main__":
    main()
