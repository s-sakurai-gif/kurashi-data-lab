# 私（Sakurai）が手でやる作業 — 予算0円構成

Museはアカウント作成・公開・広告申請を勝手に進めません。以下は確認後にSakuraiが行う手順です。
パスワードや確認コードはClaudeに渡さないでください。

## 0. 前提（予算0円の制約）
- 独自ドメインは買わない → URLは `*.pages.dev`（Cloudflare Pages無料サブドメイン）。
- **AdSenseは無料サブドメインでは審査に通らない可能性が高い（未確認だが事例多数）。**
  予算0円の間はASPアフィリエイト中心で収益化し、AdSenseは「独自ドメインを買う判断をした後」に回す。
- 参考: 独自ドメイン1つ（年1,000〜2,000円程度）＋サブドメイン30個なら、30サイト分を1ドメインで賄える。
  これは予算変更の判断なので、必要になったら改めて確認する。

## 1. GitHub（無料）
1. GitHubアカウントが無ければ作成（無料プラン）。
2. リポジトリ名は `kurashi-data-lab`（2026-12-20決定、wevnalと無関係の名称）。
   GitHubで空のリポジトリ `kurashi-data-lab` を作成し（README等は追加しない）、以下でpushする。
   ```bash
   cd revenue-sites-stage2
   git remote add origin https://github.com/<GitHubユーザー名>/kurashi-data-lab.git
   git branch -M main
   git push -u origin main
   ```
   - publicリポジトリ: Actions実行時間が無料で無制限。コードとデータが公開される。
   - privateリポジトリ: Actions無料枠は月2,000分。2時間ごとの短いジョブなら収まる見込み（未確認・要実測）。
3. Actionsタブで `update-data` ワークフローを手動実行し、成功を確認する。

## 2. Cloudflare Pages（無料）
1. Cloudflareアカウントを作成（無料プラン、カード登録不要のはずだが申込画面で要確認）。
2. Pagesプロジェクトをサイトごとに作成し、GitHubリポジトリと連携する。
   - ビルドコマンド: `python3 build.py`
   - 出力ディレクトリ: `dist/<サイトslug>`（例: `dist/diy-calc`）
   - Build watch paths を `dist/<slug>/**` 等に絞ると、他サイト更新でビルド回数を消費しない。
3. 無料枠は月500ビルド/プロジェクト。シェアサイクルの2時間ごと更新は月約360回で枠内。
4. 公開URLが決まったら `build.py` の `BASE` を実際のURLに書き換える（Museに依頼可）。

## 3. 公開前チェック（Museと一緒に）
- [ ] 運営者情報・プライバシーポリシー・問い合わせ先ページの設置
- [ ] 書籍サイト: `python3 fetch.py books-seed` の初回全件スキャン完了（Actionsで分割実行、試作データのまま公開しない）
- [ ] 各データ源の利用条件の最終確認（GBFS=CC BY 4.0表示済み、openBD利用条件）
- [ ] Search Console登録（無料）とサイトマップ送信

## 4. 収益化（公開後、確認を取ってから）
1. ASP登録（A8.net / もしもアフィリエイト等、無料）。無料サブドメインで登録できるかはASPごとに要確認。
2. 広告リンクを各サイトの該当箇所に設置（「広告・PRを含みます」表記は全ページに自動挿入済み）。
3. AdSenseは独自ドメイン取得の判断後に申請。

## できないこと・未確認
- MuseはGitHub/Cloudflare/ASPのアカウント作成、公開操作、審査申請を代行しません。
- 無料枠の上限（Actions分数、Pagesビルド500回/月）は2026-12時点の公開情報に基づく。申込時に公式表示で再確認してください。
- 収益見込みは未確認。公開後4〜6週間のSearch Console実測で判断します（段階3）。
