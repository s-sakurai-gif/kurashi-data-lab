# p02 PDFの黒塗り（/pdf-redact-local/） 出典メモ（取得日 2026-12-24）

統計値・料金・規格などの実データは使っていない（ツールのみ）。

## 同梱ライブラリ（自サイトから配信。vendor/ に置く）
| 名前 | 版 | ライセンス | 取得元 | 使ったファイル |
|---|---|---|---|---|
| pdfjs-dist（pdf.js、Mozilla） | 6.5.438（npm公開 2026-11-01） | Apache-2.0 | https://registry.npmjs.org/pdfjs-dist/-/pdfjs-dist-6.5.438.tgz | legacy/build/pdf.min.mjs → pdf.min.js、legacy/build/pdf.worker.min.mjs → pdf.worker.min.js（拡張子のみ .js に変更。中身は無改変）、LICENSE |
| pdf-lib | 1.17.1（最終公開 2021-11-06） | MIT | https://registry.npmjs.org/pdf-lib/-/pdf-lib-1.17.1.tgz | dist/pdf-lib.min.js、LICENSE.md |

sha256: pdf.min 522ad2c8…6f42 / worker b4c8353d…6f31 / pdf-lib 0f9a5cad…c694f。冒頭のライセンス表記コメントは消していない。

## 同梱できないバイナリ（版固定の配布元から読む）
https://cdn.jsdelivr.net/npm/pdfjs-dist@6.5.438/ の cmaps/（文字コード表）・standard_fonts/（標準フォント）・wasm/。PDFがそれらを必要としたときだけ読まれる。

## テスト用
pypdf（暗号化PDFの作成のみ・テスト専用、サイトには含めない）。
