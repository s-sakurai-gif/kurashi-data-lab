"""AIツール診断（設計書 ~/workspace/user/files/01_AI.md の実装）。

質問・ツール・加点表・画面文言・採点ロジックは設計書どおり。
サイト共通の枠（GTM・PR表記・og:image・関連リンク）は build.py の page() が付ける。
回答はブラウザ内だけで処理し、localStorage / Cookie は使わない。
"""
from sites100_common import esc  # noqa: F401  (他モジュールと形式を揃える)

DESC = ("6つの質問に答えるだけで、あなたの回答と相性のよいAIツールを3つ紹介する診断です。"
        "所要時間は約1分。結果は回答との相性の目安で、ツールの優劣を決めるものではありません。")

BODY = r"""
<style>
.aid{--bg:#f6f8fc;--surface:#ffffff;--text:#1f2937;--text-sub:#4b5563;--primary:#2563eb;
--primary-text:#ffffff;--accent:#f59e0b;--border:#d1d5db;--bar-bg:#e5e7eb;--focus:#1d4ed8;
--selected-bg:#dbeafe;--badge-1-bg:#f59e0b;--badge-1-text:#1f2937;--badge-2-bg:#e5e7eb;--badge-2-text:#1f2937;
background:var(--bg);color:var(--text);max-width:560px;margin:0 auto;padding:16px;border-radius:14px;
font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans","Hiragino Kaku Gothic ProN","Yu Gothic",Meiryo,sans-serif;
font-size:16px;line-height:1.7;box-sizing:border-box;overflow-wrap:anywhere}
@media (prefers-color-scheme:dark){.aid{--bg:#0f172a;--surface:#1e293b;--text:#f1f5f9;--text-sub:#cbd5e1;
--primary:#60a5fa;--primary-text:#0f172a;--accent:#fbbf24;--border:#475569;--bar-bg:#334155;--focus:#93c5fd;
--selected-bg:#1e3a8a;--badge-1-bg:#fbbf24;--badge-1-text:#111827;--badge-2-bg:#334155;--badge-2-text:#f1f5f9}}
.aid *{box-sizing:border-box}
.aid [hidden]{display:none!important}
.aid section{animation:aidfade .2s ease}
@keyframes aidfade{from{opacity:0}to{opacity:1}}
.aid h1{font-size:26px;line-height:1.4;margin:8px 0 16px;font-weight:700;color:var(--text)}
.aid h2{font-size:20px;line-height:1.5;margin:8px 0 16px;font-weight:700;color:var(--text);border-bottom:none;padding-bottom:0}
.aid h3{font-size:18px;line-height:1.5;margin:8px 0;font-weight:700;color:var(--text)}
.aid p{margin:8px 0}
.aid .small{font-size:13px;color:var(--text-sub)}
.aid .emoji{font-size:40px;line-height:1.2;text-align:center;margin:16px 0 8px}
.aid .center{text-align:center}
.aid button{font:inherit;cursor:pointer;border-radius:14px;box-shadow:none;min-height:44px;min-width:44px}
.aid button:focus-visible,.aid a:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.aid .primary{display:flex;align-items:center;justify-content:center;width:100%;height:52px;padding:8px 16px;
background:var(--primary);color:var(--primary-text);border:1px solid var(--primary);font-weight:700;text-decoration:none;border-radius:14px}
.aid .primary:hover{background:var(--primary);color:var(--primary-text);text-decoration:none}
.aid .secondary{display:flex;align-items:center;justify-content:center;width:100%;height:52px;padding:8px 16px;
background:var(--surface);color:var(--text);border:1px solid var(--border);font-weight:700}
.aid .secondary:hover{background:var(--selected-bg)}
.aid .options{display:grid;gap:8px;margin:16px 0}
.aid .option{width:100%;min-height:56px;padding:16px;text-align:left;background:var(--surface);color:var(--text);
border:1px solid var(--border)}
.aid .option:hover{background:var(--selected-bg)}
.aid .option.selected{border:2px solid var(--primary);background:var(--selected-bg);color:var(--text)}
.aid .option:disabled{cursor:default;opacity:1}
.aid .back{background:transparent;border:none;color:var(--primary);padding:8px 0;min-height:44px}
.aid .back:hover{background:transparent;text-decoration:underline}
.aid .progress{height:8px;background:var(--bar-bg);border-radius:999px;overflow:hidden;margin:8px 0 16px}
.aid .progress-fill{height:100%;width:0;background:var(--primary);border-radius:999px;transition:width .3s ease}
.aid .spinner{width:40px;height:40px;margin:32px auto 16px;border:4px solid var(--bar-bg);
border-top-color:var(--primary);border-radius:50%;animation:aidspin 1s linear infinite}
@keyframes aidspin{to{transform:rotate(360deg)}}
.aid .card{background:var(--surface);border:1px solid var(--border);border-radius:14px;
box-shadow:0 2px 8px rgba(0,0,0,.08);padding:16px;margin:0 0 16px}
.aid .badge{display:inline-block;padding:0 8px;border-radius:999px;font-size:13px;font-weight:700;
background:var(--badge-2-bg);color:var(--badge-2-text)}
.aid .badge.first{background:var(--badge-1-bg);color:var(--badge-1-text)}
.aid .match{margin:8px 0}
.aid .match-pct{font-size:20px;font-weight:700}
.aid .match-label{font-size:13px;font-weight:400;color:var(--text-sub);margin-left:8px}
.aid .match-bar{height:8px;background:var(--bar-bg);border-radius:999px;overflow:hidden;margin:8px 0 16px}
.aid .match-fill{height:100%;width:0;background:var(--accent);border-radius:999px;transition:width .6s ease}
.aid .official{display:inline-flex;align-items:center;min-height:44px;padding:8px 16px;margin-top:8px;
border:1px solid var(--primary);border-radius:14px;color:var(--primary);background:var(--surface);font-weight:700;text-decoration:none}
.aid .official:hover{background:var(--selected-bg);color:var(--primary);text-decoration:none}
.aid .stack{display:grid;gap:8px;margin:16px 0}
@media (prefers-reduced-motion:reduce){
.aid section{animation:none}
.aid .spinner{animation:none}
.aid .progress-fill,.aid .match-fill{transition:none}}
</style>
<div class="aid">
<section id="S01">
<p class="emoji" aria-hidden="true">🔍</p>
<h1 id="s01-title" tabindex="-1" class="center">あなたにマッチ度100%のAIツール診断</h1>
<p class="center">6つの質問に答えるだけ。あなたの回答と相性のよいAIツールを3つ紹介します。</p>
<p class="small center">所要時間は約1分です。回答はこの端末の中だけで処理され、外部には送られません。</p>
<p><button type="button" class="primary" id="start">診断をはじめる</button></p>
<p class="small">※ 結果は、あなたの回答との相性の目安です。ツールの優劣を決めるものではありません。</p>
</section>
<section id="S02" hidden>
<p id="progress-text">質問 1 / 6</p>
<div class="progress"><div class="progress-fill" id="progress-bar" role="progressbar" aria-valuemin="0" aria-valuemax="6" aria-valuenow="1"></div></div>
<h2 id="question-text" tabindex="-1"></h2>
<p class="small" id="question-hint"></p>
<div class="options" id="options"></div>
<button type="button" class="back" id="back" hidden>← 前の質問に戻る</button>
</section>
<section id="S03" hidden>
<div class="spinner" aria-hidden="true"></div>
<p class="center" role="status" aria-live="polite">あなたに合うAIツールを探しています…</p>
</section>
<section id="S04" hidden>
<h2 id="result-title" tabindex="-1">あなたの回答と相性のよいAIツール3つ</h2>
<p class="small">マッチ度は、あなたの回答との相性を満点比で表した目安です。ツールの優劣や効果を保証するものではありません。</p>
<div id="cards"></div>
<p>ほかの結果を見たい場合は、回答を変えてもう一度診断してみてください。</p>
<div class="stack">
<a class="primary" id="share" href="#" target="_blank" rel="noopener noreferrer">Xで結果をシェアする</a>
<button type="button" class="secondary" id="retry">もう一度診断する</button>
</div>
<p class="small">掲載内容は2026年12月時点で一般に知られている情報をもとにしています。機能・料金・提供状況は変わることがあるため、ご利用前に必ず公式サイトでご確認ください。</p>
<p class="small">掲載のツール名は各社の商標または登録商標です。本診断は各社と提携・推奨関係にありません。</p>
</section>
<section id="S05" hidden>
<h2 id="error-title" tabindex="-1">うまく診断できませんでした</h2>
<p>お手数ですが、最初からやり直してください。</p>
<p><button type="button" class="primary" id="reload">最初に戻る</button></p>
</section>
</div>
<noscript><p>このページを使うには、JavaScript を有効にしてください。</p></noscript>
<script>
const QUESTIONS = [
  {
    "id": "q1",
    "text": "AIにいちばん任せたい作業は？",
    "hint": "いちばん近いものを1つ選んでください。",
    "short": [
      "文章や資料づくり",
      "画像・動画・音声づくり",
      "調べものや情報整理",
      "プログラミングや開発"
    ],
    "options": [
      {
        "label": "文章・資料づくり（メール、企画書、議事録など）"
      },
      {
        "label": "画像・動画・音声づくり"
      },
      {
        "label": "調べもの・勉強・情報整理"
      },
      {
        "label": "プログラミング・アプリ開発"
      }
    ]
  },
  {
    "id": "q2",
    "text": "素材づくりをするなら、何を作りたい？",
    "hint": "画像・動画・音声づくりをしない場合は「素材づくりはしない」を選んでください。",
    "options": [
      {
        "label": "画像・デザイン"
      },
      {
        "label": "動画"
      },
      {
        "label": "音声・音楽"
      },
      {
        "label": "素材づくりはしない"
      }
    ]
  },
  {
    "id": "q3",
    "text": "主にどんな場面で使う？",
    "hint": "",
    "options": [
      {
        "label": "仕事"
      },
      {
        "label": "副業・個人の活動"
      },
      {
        "label": "勉強・学習"
      },
      {
        "label": "趣味・遊び"
      }
    ]
  },
  {
    "id": "q4",
    "text": "AIツールの経験は？",
    "hint": "",
    "options": [
      {
        "label": "初心者（ほとんど使ったことがない）"
      },
      {
        "label": "少し慣れてきた"
      },
      {
        "label": "使いこなしている"
      },
      {
        "label": "エンジニア・開発経験がある"
      }
    ]
  },
  {
    "id": "q5",
    "text": "予算の感覚は？",
    "hint": "",
    "options": [
      {
        "label": "無料で使えるものを中心に"
      },
      {
        "label": "月に数千円くらいまで"
      },
      {
        "label": "良ければ料金は気にしない"
      }
    ]
  },
  {
    "id": "q6",
    "text": "日本語での使いやすさは重要？",
    "hint": "",
    "options": [
      {
        "label": "とても重要（日本語で使えることが最優先）"
      },
      {
        "label": "あれば嬉しい"
      },
      {
        "label": "英語でも大丈夫"
      }
    ]
  }
];
const TOOLS = [
  {
    "id": "chatgpt",
    "name": "ChatGPT",
    "category": "汎用AI",
    "url": "https://chatgpt.com/",
    "oneLine": "OpenAIの対話型AI。質問や相談の相手として、幅広い用途に使えます。",
    "strength": "文章づくりから調べもの、アイデア出しまで幅広くこなせます",
    "goodFor": "まず1つ試してみたい人",
    "plan": "あり",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        3,
        2,
        2,
        2
      ],
      "q2": [
        2,
        1,
        1,
        2
      ],
      "q3": [
        3,
        3,
        3,
        2
      ],
      "q4": [
        3,
        3,
        2,
        2
      ],
      "q5": [
        3,
        2,
        2
      ],
      "q6": [
        3,
        3,
        3
      ]
    }
  },
  {
    "id": "claude",
    "name": "Claude",
    "category": "汎用AI",
    "url": "https://claude.ai/",
    "oneLine": "Anthropicの対話型AI。長めの文章の読み書きやコード作成に使えます。",
    "strength": "長い文章の読み書きや整理に向いています",
    "goodFor": "文章をじっくり扱いたい人や開発者",
    "plan": "あり",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        3,
        0,
        2,
        3
      ],
      "q2": [
        0,
        0,
        0,
        3
      ],
      "q3": [
        3,
        3,
        3,
        2
      ],
      "q4": [
        2,
        3,
        3,
        3
      ],
      "q5": [
        2,
        3,
        3
      ],
      "q6": [
        3,
        3,
        3
      ]
    }
  },
  {
    "id": "gemini",
    "name": "Gemini",
    "category": "汎用AI",
    "url": "https://gemini.google.com/",
    "oneLine": "Googleの対話型AI。Googleアカウントで使い始められます。",
    "strength": "調べものや文章づくりに幅広く使え、Googleのサービスと合わせて使えます",
    "goodFor": "Googleのサービスをよく使う人",
    "plan": "あり",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        2,
        2,
        3,
        2
      ],
      "q2": [
        2,
        2,
        1,
        2
      ],
      "q3": [
        2,
        2,
        3,
        3
      ],
      "q4": [
        3,
        3,
        2,
        2
      ],
      "q5": [
        3,
        2,
        2
      ],
      "q6": [
        3,
        3,
        3
      ]
    }
  },
  {
    "id": "perplexity",
    "name": "Perplexity",
    "category": "調べもの",
    "url": "https://www.perplexity.ai/",
    "oneLine": "検索と回答を組み合わせたAI検索サービスです。",
    "strength": "調べものの答えと、その出典のリンクをまとめて確認できます",
    "goodFor": "調べものや情報収集が多い人",
    "plan": "あり",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        1,
        0,
        3,
        0
      ],
      "q2": [
        0,
        0,
        0,
        2
      ],
      "q3": [
        3,
        2,
        3,
        1
      ],
      "q4": [
        3,
        3,
        3,
        2
      ],
      "q5": [
        3,
        2,
        2
      ],
      "q6": [
        2,
        3,
        3
      ]
    }
  },
  {
    "id": "copilot",
    "name": "Microsoft Copilot",
    "category": "汎用AI",
    "url": "https://copilot.microsoft.com/",
    "oneLine": "Microsoftの対話型AI。WindowsやMicrosoftのサービスと一緒に使えます。",
    "strength": "調べものや文章づくりに使え、Microsoftのサービスと合わせて使えます",
    "goodFor": "Microsoftのツールを仕事で使う人",
    "plan": "あり",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        2,
        1,
        2,
        1
      ],
      "q2": [
        1,
        0,
        0,
        2
      ],
      "q3": [
        3,
        1,
        2,
        1
      ],
      "q4": [
        3,
        3,
        2,
        1
      ],
      "q5": [
        3,
        2,
        2
      ],
      "q6": [
        3,
        3,
        3
      ]
    }
  },
  {
    "id": "notionai",
    "name": "Notion AI",
    "category": "業務効率",
    "url": "https://www.notion.com/product/ai",
    "oneLine": "ノート・ドキュメントツールNotionに組み込まれたAI機能です。",
    "strength": "メモや議事録の要約・整理を、Notionの中で完結できます",
    "goodFor": "Notionで情報を管理している人",
    "plan": "一部",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        3,
        0,
        2,
        0
      ],
      "q2": [
        0,
        0,
        0,
        3
      ],
      "q3": [
        3,
        2,
        3,
        1
      ],
      "q4": [
        3,
        3,
        2,
        1
      ],
      "q5": [
        2,
        3,
        2
      ],
      "q6": [
        3,
        3,
        3
      ]
    }
  },
  {
    "id": "canva",
    "name": "Canva",
    "category": "画像",
    "url": "https://www.canva.com/",
    "oneLine": "デザイン作成サービス。AI機能で画像や資料づくりを支援します。",
    "strength": "テンプレートを使って、デザインや資料を手早く作れます",
    "goodFor": "デザインの経験がない人",
    "plan": "あり",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        2,
        3,
        0,
        0
      ],
      "q2": [
        3,
        1,
        0,
        1
      ],
      "q3": [
        3,
        3,
        1,
        3
      ],
      "q4": [
        3,
        3,
        2,
        1
      ],
      "q5": [
        3,
        2,
        2
      ],
      "q6": [
        3,
        3,
        3
      ]
    }
  },
  {
    "id": "midjourney",
    "name": "Midjourney",
    "category": "画像",
    "url": "https://www.midjourney.com/",
    "oneLine": "文章の指示から画像を生成するサービスです。",
    "strength": "表現力の高い画像づくりに向いています",
    "goodFor": "画像の仕上がりにこだわりたい人",
    "plan": "なし",
    "planConfirm": true,
    "level": "中級",
    "s": {
      "q1": [
        0,
        3,
        0,
        0
      ],
      "q2": [
        3,
        0,
        0,
        0
      ],
      "q3": [
        1,
        3,
        0,
        3
      ],
      "q4": [
        1,
        3,
        3,
        2
      ],
      "q5": [
        0,
        2,
        3
      ],
      "q6": [
        1,
        2,
        3
      ]
    }
  },
  {
    "id": "firefly",
    "name": "Adobe Firefly",
    "category": "画像",
    "url": "https://firefly.adobe.com/",
    "oneLine": "Adobeの画像生成AI。画像の生成や編集ができます。",
    "strength": "画像の生成や編集を、Adobeのツールと合わせて使えます",
    "goodFor": "Adobe製品を使っている人",
    "plan": "一部",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        0,
        3,
        0,
        0
      ],
      "q2": [
        3,
        2,
        0,
        0
      ],
      "q3": [
        3,
        3,
        0,
        2
      ],
      "q4": [
        2,
        3,
        3,
        2
      ],
      "q5": [
        2,
        2,
        3
      ],
      "q6": [
        3,
        3,
        3
      ]
    }
  },
  {
    "id": "runway",
    "name": "Runway",
    "category": "動画",
    "url": "https://runwayml.com/",
    "oneLine": "動画の生成・編集ができるAIサービスです。",
    "strength": "文章や画像から動画を作る使い方ができます",
    "goodFor": "動画の表現を試したい人",
    "plan": "一部",
    "planConfirm": true,
    "level": "中級",
    "s": {
      "q1": [
        0,
        3,
        0,
        0
      ],
      "q2": [
        1,
        3,
        0,
        0
      ],
      "q3": [
        2,
        3,
        0,
        3
      ],
      "q4": [
        1,
        3,
        3,
        2
      ],
      "q5": [
        1,
        2,
        3
      ],
      "q6": [
        1,
        2,
        3
      ]
    }
  },
  {
    "id": "elevenlabs",
    "name": "ElevenLabs",
    "category": "音声",
    "url": "https://elevenlabs.io/",
    "oneLine": "文章から音声を作る、音声合成のAIサービスです。",
    "strength": "文章から自然な音声（ナレーションなど）を作れます",
    "goodFor": "ナレーションや読み上げ音声が必要な人",
    "plan": "あり",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        0,
        3,
        0,
        0
      ],
      "q2": [
        0,
        0,
        3,
        0
      ],
      "q3": [
        2,
        3,
        1,
        3
      ],
      "q4": [
        1,
        3,
        3,
        3
      ],
      "q5": [
        2,
        2,
        3
      ],
      "q6": [
        2,
        3,
        3
      ]
    }
  },
  {
    "id": "githubcopilot",
    "name": "GitHub Copilot",
    "category": "コード",
    "url": "https://github.com/features/copilot",
    "oneLine": "コードを書くときに、補完や提案をしてくれるAIです。",
    "strength": "普段のコードエディタの中で、コードの提案を受けられます",
    "goodFor": "プログラミングをする人",
    "plan": "あり",
    "planConfirm": true,
    "level": "中級",
    "s": {
      "q1": [
        0,
        0,
        0,
        3
      ],
      "q2": [
        0,
        0,
        0,
        3
      ],
      "q3": [
        3,
        3,
        2,
        1
      ],
      "q4": [
        0,
        1,
        3,
        3
      ],
      "q5": [
        1,
        3,
        3
      ],
      "q6": [
        1,
        2,
        3
      ]
    }
  },
  {
    "id": "cursor",
    "name": "Cursor",
    "category": "コード",
    "url": "https://cursor.com/",
    "oneLine": "AI機能を中心に作られた、コードエディタです。",
    "strength": "AIと相談しながら、コードを書いたり直したりできます",
    "goodFor": "AIを使って開発を進めたい人",
    "plan": "一部",
    "planConfirm": true,
    "level": "中級",
    "s": {
      "q1": [
        0,
        0,
        0,
        3
      ],
      "q2": [
        0,
        0,
        0,
        3
      ],
      "q3": [
        3,
        3,
        2,
        2
      ],
      "q4": [
        0,
        1,
        3,
        3
      ],
      "q5": [
        1,
        3,
        3
      ],
      "q6": [
        1,
        2,
        3
      ]
    }
  },
  {
    "id": "notebooklm",
    "name": "NotebookLM",
    "category": "調べもの",
    "url": "https://notebooklm.google.com/",
    "oneLine": "Googleのサービス。読み込ませた資料について、質問や要約ができます。",
    "strength": "手元の資料を読み込ませて、その内容を整理・質問できます",
    "goodFor": "資料や論文を読み込んで理解したい人",
    "plan": "あり",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        2,
        0,
        3,
        0
      ],
      "q2": [
        0,
        0,
        0,
        3
      ],
      "q3": [
        2,
        0,
        3,
        1
      ],
      "q4": [
        3,
        3,
        2,
        1
      ],
      "q5": [
        3,
        3,
        2
      ],
      "q6": [
        3,
        3,
        3
      ]
    }
  },
  {
    "id": "deepl",
    "name": "DeepL",
    "category": "業務効率",
    "url": "https://www.deepl.com/",
    "oneLine": "翻訳サービス。文章の書き直しを支援する機能もあります。",
    "strength": "外国語の文章を翻訳したり、文章を整えたりできます",
    "goodFor": "外国語の文章を読み書きする人",
    "plan": "あり",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        2,
        0,
        1,
        0
      ],
      "q2": [
        0,
        0,
        0,
        3
      ],
      "q3": [
        3,
        3,
        3,
        1
      ],
      "q4": [
        3,
        3,
        2,
        1
      ],
      "q5": [
        3,
        2,
        2
      ],
      "q6": [
        3,
        3,
        3
      ]
    }
  },
  {
    "id": "suno",
    "name": "Suno",
    "category": "音声",
    "url": "https://suno.com/",
    "oneLine": "文章の指示から曲を作る、AI音楽生成サービスです。",
    "strength": "テーマを書くだけで、歌入りの曲を作れます",
    "goodFor": "音楽づくりを気軽に試したい人",
    "plan": "あり",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        0,
        3,
        0,
        0
      ],
      "q2": [
        0,
        0,
        3,
        0
      ],
      "q3": [
        0,
        3,
        0,
        3
      ],
      "q4": [
        3,
        3,
        2,
        1
      ],
      "q5": [
        3,
        2,
        2
      ],
      "q6": [
        2,
        3,
        3
      ]
    }
  },
  {
    "id": "capcut",
    "name": "CapCut",
    "category": "動画",
    "url": "https://www.capcut.com/",
    "oneLine": "動画編集サービス。AI機能で編集を支援します。",
    "strength": "スマホやパソコンで、動画の編集を手早く進められます",
    "goodFor": "短い動画を作りたい人",
    "plan": "あり",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        0,
        3,
        0,
        0
      ],
      "q2": [
        1,
        3,
        1,
        0
      ],
      "q3": [
        1,
        3,
        0,
        3
      ],
      "q4": [
        3,
        3,
        2,
        1
      ],
      "q5": [
        3,
        2,
        2
      ],
      "q6": [
        3,
        3,
        3
      ]
    }
  },
  {
    "id": "notta",
    "name": "Notta",
    "category": "業務効率",
    "url": "https://www.notta.ai/",
    "oneLine": "音声の文字起こしと、議事録づくりを支援するサービスです。",
    "strength": "会議や打ち合わせの音声を文字にして、議事録づくりを楽にできます",
    "goodFor": "会議や打ち合わせが多い人",
    "plan": "あり",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        3,
        0,
        1,
        0
      ],
      "q2": [
        0,
        0,
        0,
        3
      ],
      "q3": [
        3,
        2,
        2,
        0
      ],
      "q4": [
        3,
        3,
        2,
        1
      ],
      "q5": [
        3,
        3,
        2
      ],
      "q6": [
        3,
        3,
        3
      ]
    }
  },
  {
    "id": "gamma",
    "name": "Gamma",
    "category": "業務効率",
    "url": "https://gamma.app/",
    "oneLine": "文章の指示から、スライドや資料を作るAIサービスです。",
    "strength": "テーマを入力して、プレゼン資料の下書きを作れます",
    "goodFor": "資料づくりに時間がかかっている人",
    "plan": "あり",
    "planConfirm": true,
    "level": "入門",
    "s": {
      "q1": [
        3,
        1,
        0,
        0
      ],
      "q2": [
        2,
        0,
        0,
        2
      ],
      "q3": [
        3,
        3,
        2,
        1
      ],
      "q4": [
        3,
        3,
        2,
        1
      ],
      "q5": [
        3,
        2,
        2
      ],
      "q6": [
        2,
        3,
        3
      ]
    }
  }
];
const LABELS = [
  {
    "min": 85,
    "text": "かなりぴったり"
  },
  {
    "min": 70,
    "text": "相性よし"
  },
  {
    "min": 50,
    "text": "試す価値あり"
  },
  {
    "min": 0,
    "text": "選択肢のひとつ"
  }
];
const planText = {"あり":"あり","一部":"一部あり","なし":"なし","不明":"不明"};
const MAX_SCORE = 33;
const W = [3,2,1,2,2,1];
let answers = [null,null,null,null,null,null];
let current = 0;
let transitioning = false;
const $ = id => document.getElementById(id);
function validate() {
  const lens = [4,4,4,4,3,3];
  if (QUESTIONS.length !== 6) return false;
  for (let i=0;i<6;i++) if (QUESTIONS[i].options.length !== lens[i]) return false;
  for (const t of TOOLS) for (let i=0;i<6;i++) {
    const a = t.s['q'+(i+1)];
    if (!a || a.length !== lens[i]) return false;
    if (a.some(v => !Number.isInteger(v) || v < 0 || v > 3)) return false;
  }
  return TOOLS.length >= 15;
}
function show(id) {
  for (const s of ['S01','S02','S03','S04','S05']) $(s).hidden = (s !== id);
}
function score(tool) {
  let sum = 0;
  for (let i=0;i<6;i++) sum += W[i] * tool.s['q'+(i+1)][answers[i]];
  return sum;
}
function shareUrl(picks) {
  const text = `私と相性のよいAIツールは「${picks[0].t.name}」「${picks[1].t.name}」「${picks[2].t.name}」でした！ #AIツール診断`;
  let u = 'https://twitter.com/intent/tweet?text=' + encodeURIComponent(text);
  if (location.protocol === 'http:' || location.protocol === 'https:') {
    u += '&url=' + encodeURIComponent(location.origin + location.pathname);
  }
  return u;
}
function reason(tool) {
  let s = '';
  if (tool.s.q1[answers[0]] === 3) {
    s += QUESTIONS[0].short[answers[0]] + 'をしたいあなたに、' + tool.name + 'は' + tool.strength + '。';
  } else {
    s += tool.name + 'は' + tool.strength + '。';
  }
  const free = answers[4] === 0;
  const beginnerMid = answers[3] === 0 && tool.level === '中級';
  let second = '';
  if (free && (tool.plan === 'あり' || tool.plan === '一部')) {
    second = '無料プランから試せる可能性があります（最新の条件は公式サイトでご確認ください）。';
  } else if (free && (tool.plan === 'なし' || tool.plan === '不明')) {
    second = '無料中心のご希望とは合わない可能性があります。料金は公式サイトでご確認ください。';
  } else if (beginnerMid) {
    second = '慣れが必要なツールなので、まずは公式の使い方ガイドを見ておくと安心です。';
  } else {
    second = tool.goodFor + 'に向いています。';
  }
  s += second;
  if (free && beginnerMid) {
    s += '慣れが必要なツールなので、まずは公式の使い方ガイドを見ておくと安心です。';
  }
  return s;
}
function renderQuestion() {
  const q = QUESTIONS[current];
  $('progress-text').textContent = '質問 ' + (current + 1) + ' / 6';
  const bar = $('progress-bar');
  bar.setAttribute('aria-valuenow', String(current + 1));
  bar.style.width = ((current + 1) / 6 * 100) + '%';
  $('question-text').textContent = q.text;
  $('question-hint').textContent = q.hint || '';
  $('question-hint').hidden = !q.hint;
  const box = $('options');
  box.textContent = '';
  q.options.forEach((opt, j) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'option' + (answers[current] === j ? ' selected' : '');
    b.textContent = opt.label;
    b.addEventListener('click', () => choose(j, b));
    box.appendChild(b);
  });
  $('back').hidden = current === 0;
  show('S02');
  $('question-text').focus();
}
function choose(j, btn) {
  if (transitioning) return;
  transitioning = true;
  answers[current] = j;
  for (const b of $('options').children) {
    b.disabled = true;
    b.classList.toggle('selected', b === btn);
  }
  $('back').disabled = true;
  setTimeout(() => {
    transitioning = false;
    $('back').disabled = false;
    if (current < 5) {
      current += 1;
      renderQuestion();
    } else {
      show('S03');
      setTimeout(showResult, 1200);
    }
  }, 150);
}
function showResult() {
  const ranked = TOOLS.map((t, idx) => ({t, idx, sc: score(t)}))
    .sort((a, b) => b.sc - a.sc || a.idx - b.idx);
  const picks = [];
  const usedCategory = new Set();
  for (const r of ranked) {
    if (picks.length === 3) break;
    if (usedCategory.has(r.t.category)) continue;
    picks.push(r);
    usedCategory.add(r.t.category);
  }
  if (picks.length !== 3) {
    show('S05');
    $('error-title').focus();
    return;
  }
  const box = $('cards');
  box.textContent = '';
  const fills = [];
  picks.forEach((r, i) => {
    const pct = Math.floor(r.sc / MAX_SCORE * 100);
    const label = LABELS.find(l => pct >= l.min).text;
    const card = document.createElement('div');
    card.className = 'card';
    const badge = document.createElement('span');
    badge.className = 'badge' + (i === 0 ? ' first' : '');
    badge.textContent = (i + 1) + '位';
    card.appendChild(badge);
    const h3 = document.createElement('h3');
    h3.textContent = r.t.name;
    card.appendChild(h3);
    const match = document.createElement('p');
    match.className = 'match';
    const pctSpan = document.createElement('span');
    pctSpan.className = 'match-pct';
    pctSpan.textContent = 'マッチ度 ' + pct + '%';
    const labelSpan = document.createElement('span');
    labelSpan.className = 'match-label';
    labelSpan.textContent = label;
    match.appendChild(pctSpan);
    match.appendChild(labelSpan);
    card.appendChild(match);
    const bar = document.createElement('div');
    bar.className = 'match-bar';
    bar.setAttribute('role', 'img');
    bar.setAttribute('aria-label', 'マッチ度 ' + pct + 'パーセント');
    const fill = document.createElement('div');
    fill.className = 'match-fill';
    bar.appendChild(fill);
    card.appendChild(bar);
    fills.push([fill, pct]);
    const one = document.createElement('p');
    one.textContent = r.t.oneLine;
    card.appendChild(one);
    const why = document.createElement('p');
    why.textContent = reason(r.t);
    card.appendChild(why);
    const plan = document.createElement('p');
    plan.textContent = '無料プラン: ' + planText[r.t.plan] + ' ';
    const confirm = document.createElement('span');
    confirm.className = 'small';
    confirm.textContent = '（要確認：最新の条件は公式サイトでご確認ください）';
    plan.appendChild(confirm);
    card.appendChild(plan);
    const link = document.createElement('a');
    link.className = 'official';
    link.href = r.t.url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.setAttribute('aria-label', r.t.name + 'の公式サイトを見る（新しいタブで開きます）');
    link.textContent = '公式サイトを見る';
    card.appendChild(link);
    box.appendChild(card);
  });
  $('share').href = shareUrl(picks);
  show('S04');
  window.scrollTo(0, 0);
  $('result-title').focus({preventScroll: true});
  requestAnimationFrame(() => {
    for (const [fill, pct] of fills) fill.style.width = pct + '%';
  });
}
$('start').addEventListener('click', () => {
  answers = [null,null,null,null,null,null];
  current = 0;
  renderQuestion();
});
$('back').addEventListener('click', () => {
  if (transitioning || current === 0) return;
  current -= 1;
  renderQuestion();
});
$('retry').addEventListener('click', () => {
  answers = [null,null,null,null,null,null];
  current = 0;
  show('S01');
  $('s01-title').focus();
});
$('reload').addEventListener('click', () => location.reload());
if (!validate()) {
  show('S05');
}
</script>
"""

def register(ctx):
    sites, desc = [], {}
    slug = "ai-tool-diagnosis"
    name = "あなたにマッチ度100%のAIツール診断"

    def build(site):
        return {"index.html": ctx["page"](
            site, name, DESC, BODY, "", hub="ai",
            full_title="あなたにマッチ度100%のAIツール診断 | くらしデータラボ")}

    sites.append({"slug": slug, "name": name, "build": build, "needs": None,
                  "source": "自前作成の質問・加点表と、2026年12月時点で一般に知られているツール情報",
                  "licence": "前提条件をページ内に表示",
                  "note": "結果は、あなたの回答との相性の目安です。ツールの優劣を決めるものではありません。"})
    desc[slug] = (name, "6つの質問で、回答と相性のよいAIツールを3つ紹介")
    return sites, desc
