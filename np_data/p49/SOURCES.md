# No.49 GPXログ分析 — 出典

- 確認日: 2026-12-24
- GPX形式: TopoGrafix の XML スキーマ 1.1（現行）。
  名前空間 http://www.topografix.com/GPX/1/1、lat/lon は WGS84 度、ele はメートル、
  time は UTC。スキーマ: https://www.topografix.com/GPX/1/1/gpx.xsd
  ※スキーマURLは検索結果のテキストで確認。直接取得は未了。
- 距離計算は p47 の geo.js（WGS84、Vincenty逆解法）を共用。
- 勾配区分（±3%・±10%）、標高平滑化のしきい値（2/3/5/10m）、
  コースタイム目安式（距離km/4＋登りm/600＋下りm/1200）は自前の仮置き。画面に明記。
- 地図は表示しない（位置情報を外部に出さないため）。画面に明記。
- 外部ライブラリ: なし（自前実装）。
