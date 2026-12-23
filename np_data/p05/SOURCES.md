# No.5 ChatGPTの回答をWord・Excelにする（/ai-answer-to-docx/）出典メモ（取得日 2026-12-24）

## 実データ
統計値・料金などの実データはない。利用者の入力を端末内で変換するツールのみ。サンプル文は自作。

## 形式の根拠
- Markdown: GitHub Flavored Markdown 仕様 https://github.github.com/gfm/ のうち基本部分（見出し・段落・箇条書き・番号付き・タスクリスト・表・コードブロック・引用・水平線・太字・斜体・取り消し線・インラインコード・リンク・画像）を自前実装。仕様書本文の取得は行っていない（URLは仕様書 batch-01 の記載による。未確認）。
- DOCX / XLSX: Office Open XML（ZIP＋XML）の自前生成。ZIPは無圧縮（store）＋CRC32の自前実装。

## ライブラリ
なし。仕様書は marked 18.4.1（MIT）・docx 9.16.2（MIT、約1.1MB）・exceljs 4.4.0（MIT、約0.95MB）を挙げていたが、合計約2MBの配信と版追従を避けるため自前実装に縮小した。縮小点は画面に明記:
- 数式・脚注・HTMLは解釈せず文字として出す
- 画像は取り込まず「[画像: 代替テキスト]」
- 大入力のWeb Worker処理なし（上限20万字でエラー表示）
- 見出し内の太字等のインライン装飾は無視して文字だけ（仕様書どおり）

## 未確認
- 生成したDOCX/XLSXをMicrosoft Word/Excel実機で開けるか（LibreOffice headlessでのPDF変換は2026-12-24に両形式とも成功。ZIP/XMLの構造はテストでも検査）。
- GitHub Flavored Markdown仕様書の本文（上記のとおり）。
- ChatGPT等のAIサービス側のWord/Excel出力対応状況（競合状況）。
