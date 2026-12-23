# 11番 文書の新旧比較 出典メモ

取得日はすべて 2026-12-24。

## 使ったライブラリ
- pdf.js（pdfjs-dist）6.5.438、Apache-2.0。No.2で取得済みの実物を複写
  （`np_data/p02/vendor/`、取得元はnpmの pdfjs-dist@6.5.438 tarball）。
  PDFの文字コード表（CMaps）は、必要な場合のみ
  https://cdn.jsdelivr.net/npm/pdfjs-dist@6.5.438/cmaps/ から読み込む（版固定。
  文書の内容を送る通信ではない）。ライセンス文は `vendor/LICENSE-pdfjs.txt` に同梱し、
  ページ側では `vendor/pdfjs-6.5.438/LICENSE.txt` として配信する。

## 自前実装に縮小したもの
- Word（.docx）の読み取り: 仕様書の mammoth 1.13.1（BSD-2-Clause）は使わず、
  ZIP展開（DecompressionStream）＋ `word/document.xml` の自前解析に縮小。
  ヘッダー・フッター・テキストボックス・コメント・画像内文字は取り出せない旨を画面に明記。
- 差分: 仕様書の diff（jsdiff）9.0.0（BSD-3-Clause）は使わず、LCSによる自前実装。
- 比較はWeb Worker（worker.js）で実行し、20秒で打ち切る。

## 計算規則の根拠
- 和暦換算: 令和=2018+年、平成=1988+年、昭和=1925+年（元号の開始年からの計算）。
- 漢数字・金額倍率・割合・数量単位の読み取りは自前の規則で、画面の
  「式と前提」に明記。実データ（統計・価格）は扱わない。

## 未確認
- 実在の契約書・見積書のWord/PDFでの抽出精度（合成テストのみ）。
- 変更履歴付きdocx・パスワード付きPDFの実機挙動（エラー文は用意）。
- 縦書きPDFの判定しきい値（回転文字の割合30%）の妥当性。
