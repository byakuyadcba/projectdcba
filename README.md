# Project-D.C.B.A 公式サイト

このリポジトリは同人サークル Project-D.C.B.A の公式Webサイトです。  
GitHub Pages を用いてホスティングされています。

## 公開URL
https://project-dcba.com/

## 技術スタック
- HTML5 / CSS3
- JavaScript（画像拡大、作品切り替え、アクセス解析）
- GitHub Pages

## 作品カタログの更新

トップ・サークル紹介・通常作品一覧・作品詳細・購入ガイドは日本語、英語（`en/`）、繁体字（`zh-hant/`）の静的HTMLを配信します。生成済みHTMLとサイトマップもリポジトリに含めます。

1. `data/public-products.json` は公開済み作品の仕様・クレジット・商品IDだけを収録します。SKUは作品ごとに固定し、既存URLのslugを維持します。SKUは画像・販売先の照合や計測に使い、画面、読み上げ、共有用の説明文には載せません。会場用お品書きの番号はスタッフに絵柄を伝えるための別の番号です。
2. `data/i18n/` の3ファイルを同時に更新します。サークル名、作家名、共作名義は原表記を使います。海外向けの詳細には日本語名も併記されます。
3. 新規掲載時は原寸PNGと軽量JPGを確認し、各言語の店舗ページと照合したSKU・slug・ID・寸法を `scripts/build-site.py` の `APPROVED` に追加します。トップの掲載作品は `FEATURED` で別に選びます。日本語一覧の旧アンカー `#hifuu` は咲夜への互換リンクです。
4. Python 3.10以上で次を実行します。生成と差分検査に追加パッケージは不要です。

```sh
python scripts/build-site.py
python scripts/build-site.py --check
```

ブラウザー検査はPython版PlaywrightとChromeを用意して `python scripts/test-catalog.py` を実行します。通信をテスト内で処理し、実店舗やGA4には送信しません。ショップの表示内容と配送条件は公開前に別途確認します。

詳細ページには、`artist` が一致するほかの公開作品を掲載順に最大2柄表示します。一覧末尾の拡大用画像は `PREVIEWS` と各言語の `previews` で指定します。公開済みの絵柄を使い、会場の持ち込み品や在庫とは連動しません。

## 販売先と計測

トップのお知らせは各言語の `newsItems` に同じ日付（YYYY-MM-DD）で追加します。サークル紹介では `SOCIAL` の各アカウントとBOOTHを紹介し、リンクの説明は各言語の `channels` に記載します。日本語版では委託先や作家、共作先に表示時に「様」を付けます。商品データは敬称なしで登録します。

購入ガイドの委託先一覧は `scripts/build-site.py` の `RETAILERS` から生成します。委託先の変更時は各言語の店名、`analytics.js` のリンク判定、`scripts/test-catalog.py` の照合先も更新します。作品詳細からは同じ柄を確認した商品ページと、委託先全体を探せる `shopping.html#retailers` に案内します。

2026-12-18に初回6柄の店舗IDを照合。BOOTHでは日本語はサークルのショップ、英語は `/en/items/`、繁体字は `/zh-tw/items/` を使用します。AKIBA-HOBBYでは日本語は `/products/`、英語は `/en/products/`、繁体字は `/zh-hant/products/` を使用します。価格や在庫は各店舗でご確認ください。

AKIBA-HOBBYの一覧は在庫ありに絞り、各作品からは在庫にかかわらず該当商品へ直接リンクします。BOOTHの丸め発送の試算は `scripts/build-site.py` の `MAT_EXAMPLE`（商品価格例）、`ROLL_OPTION`（[オプション代](https://booth.pm/ja/items/5452065)）、`TAKKYUBIN_60`（[国内送料](https://booth.pixiv.help/hc/ja/articles/115004007728)）から生成します。料金改定時はこの3項目とテストの期待値を確認してください。配送オプションは `outbound_click` の `booth_shipping_option` として記録し、作品の購入先クリックには含めません。

本番カタログの `shop_click` は店舗への移動を計測します。共通リンクの `product_code` は `none` です。BOOTHでは過去との比較用に `booth_click` も発生するため合算しません。言語切替は `language_switch`、画像拡大は `modal_open` です。
