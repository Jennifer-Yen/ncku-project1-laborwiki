# 勞動有據｜台灣勞動權益 LLM Wiki

NCKU Project 1 的本機研究雛型。職場對話拆解主張，檢索法規、官方說明與法院案例，再複查來源。三個主題為工讀／部分工時、試用期、工時／加班。截止日依使用者提供為 2026-11-25。

## 這次完成範圍

- Project1A / Project1B 兩份可執行 notebook。
- 本機網頁：對話查證與三主題勞動權益懶人包（Wiki）。固定使用完整查證流程，不呈現實驗模式、模型設定或1B分析。
- 本機模型介接、來源分層、初版來源目錄與12題開發案例。
- 已完成1B課堂受控實驗：30題、A/B/C共90次作答，包含真實原始資料、圖表、錯誤分析與Notebook輸出。這是AI協助編題與核對的小型測試，並非法律專家獨立標註的外部保留測試。
- 法律專家獨立審閱、PDF與影片尚未製作；PDF與影片依目前指示暫緩。

## 開啟網頁（這台電腦）

1. 在 PowerShell 進入本專案。
2. 第一個終端機執行 `./scripts/start_model.ps1`，啟動可攜版 Ollama。
3. 第二個終端機執行 `./scripts/start_web.ps1`。
4. 瀏覽 http://127.0.0.1:8765 。若服務已啟動，不需重複執行。

也可使用 Python 3.10+：`python -X utf8 server.py`。核心程式只用標準函式庫，不需要 pip 安裝。要開 notebook，使用既有 Jupyter 或 VS Code notebook 環境；若沒有，另行安裝 JupyterLab。

## 本機模型

網頁啟動腳本預設選用 Qwen3 8B（Ollama tag `qwen3:8b`），本機已下載8B與4B。相同程式及來源的六題開發檢查，8B符合參考判定6題、4B為5題；每題時間中位數約87秒與45秒。這是小規模開發檢查，並非正式1B或整體正確率。選8B優先改善這組案例的判斷，仍保留 `./scripts/start_web.ps1 -Model qwen3:4b` 作較快的備用設定。本機32GB RAM、Intel Arc 140T，Ollama目前以CPU執行。未啟用雲端功能、未使用付費API。模型及執行程式放在 `.runtime/`，不打包進交作業用zip。Ollama可能在使用者 `.ollama` 目錄建立自身設定／識別檔。

可攜版 Ollama 0.40.16 來自官方 GitHub release：
https://github.com/ollama/ollama/releases/tag/v0.40.16

模型官方頁：https://ollama.com/library/qwen3:8b

如在另一台電腦：從 https://ollama.com/download 安裝官方版本，啟動後執行 `ollama pull qwen3:8b`。本專案不會自動下載模型、不會把資料送到雲端備援。下載模型需網路；下載完成後查證可離線。直接用Python啟動時，先設 `$env:LABORWIKI_MODEL='qwen3:8b'`；未設定環境變數的程式庫預設保留4B。

支援 LM Studio 本機 OpenAI 相容 API，預設 http://127.0.0.1:1234/v1 。可在 Notebook 或 Python 呼叫時指定 backend 與模型ID；網頁使用預設 Ollama。後端只允許 loopback HTTP，不接受遠端端點。LM Studio路徑已實作，尚未在此電腦實測。

CPU多階段查證可能需數分鐘。介面顯示實際處理階段；理由限制長度、截斷與明顯標籤矛盾會被攔截。回答／複查階段最多各重試一次，不提供未經複查的替代結論。未連上模型時，可先閱讀 Wiki 與來源；查證會回報連線問題。Notebook 另提供檢索預覽。模型格式無效或連線失敗會顯示錯誤，不產生替代假答案。

## Notebook 與 Colab

- `notebooks/Project1A_LaborWiki.ipynb`：資料、Wiki、本機檢索、模型查證與網頁啟動。
- `notebooks/Project1B_Evaluation.ipynb`：論文依據、固定案例、A/B/C評估與圖表。
- 在本機開啟 notebook 可直接連本機 Ollama，兩份共用的 `MODEL_NAME` 預設8B，1B的A/B/C均使用這個模型。預設關閉昂貴步驟：需手動將 `RUN_LOCAL_LLM` 或 `RUN_EXPERIMENT` 改為True。
- Colab可先上傳 `deliverables/laborwiki-prototype.zip` 到 `/content`，執行設定格後解壓。雲端Colab的localhost不是這台Windows，因此離線檢索可跑，本機模型不能直接連；完整LLM流程需本機Jupyter或自行設定Colab local runtime。不自動開隧道、不公開本機服務。

## Wiki 與來源

`data/sources.json` 是經查閱公開來源後整理的來源摘要目錄，非完整法規／判決下載庫。每筆記錄類型、日期、URL、收錄方式、適用限制。部分勞動部頁面於2026-11-20網站維護，相關條目明列搜尋摘錄與待補抓狀態，不聲稱已保存全文。

- `law`：法規選段摘要，須確認適用與例外。
- `official`：行政說明／問答，不與法院裁判混同。
- `judgment`：兩件臺北地院試用期裁判，保留見解差異、合理試用約定與權利濫用等限制；未確認確定與後續審級，不推廣成通則。不保存當事人姓名。
- `news`：含2026-11-20近期報導與2026工讀勞檢報導，自撰短導讀＋連結，不轉載全文，不進法律結論依據與評估參考標準。

`wiki/*.md` 是 AI 助手依上述來源整理的初版知識頁。用 `python scripts/build_wiki.py` 重建；`--local-model` 可加入本機模型整理的主題摘要，仍須人工核對。檢索使用 Wiki 各來源段落的中文字元1–3 gram TF-IDF向量與餘弦相似度，**不是神經Embedding**。回答與複查保留來源摘要和限制。沒有定時抓網頁、沒有無人審閱自動更新。

## 1B 操作

正式課堂輪已完成於 `docs/project1b/run-20261123-v2/`，30題×3版本，73.3分鐘。主要標籤符合率：A 21/30（70.0%）、B 27/30（90.0%）、C 28/30（93.3%）；中位耗時分別19.8、45.3、80.8秒。C比B僅多1題，不能宣稱普遍優於RAG。A的4次多主張輸出違規保留於主要分母；事後只看首個主張時，A為24/30（80.0%），詳見敏感度分析。

- `docs/project1b/run-20261123-v2/report.html`：完整結果、逐題展開、圖表與限制。
- `docs/project1b/run-20261123-v2/interpretation.md`：結論、失敗及改善案例。
- `docs/project1b/run-20261123-v2/answers.jsonl`、`results.csv`：全部90次原始結果與逐題表。
- `docs/project1b/protocol.md`：先固定的方案、論文測量依據與先導修正揭露。
- `docs/project1b/run-20261123/`：停止的11次先導作答，不計入正式分數。

1B Notebook預設從封存原始作答重算統計並顯示圖表，不會自動重跑模型。重跑需用全新目錄：`python scripts/run_project1b.py --output docs/project1b/run-new-id`，完成後執行 `python scripts/report_project1b.py docs/project1b/run-new-id`。沒有獨立重現模型執行或真人理解度測試；新輸入與已知規則重疊，部分在先導輪已接觸，參考答案未經法律專家獨立審閱。

以下為原12題**開發集**的操作，與上述30題正式課堂輪分開：

`python scripts/evaluate.py --limit 3 --model qwen3:8b` 先跑3題A/B/C。需模型已就緒。完整開發集用 `--limit 12`。

A：不提供資料；B：一般RAG；C：拆解＋RAG＋複查。三版同一基礎模型與輸入，temperature=0、seed=42；資料與案例SHA256、pipeline與模型介接程式SHA256會寫入結果。重試次數、耗時與用量一併保存，不排除失敗來美化結果。C是整體系統比較，不能分別證明每個模組都有改善。C複查為獨立的原句支持關係判定，不查看初稿標籤；原始草稿不作為產品結論。C另抽取一般規則／個案／計算問題；對單一個案或計算問題，只有使用者明示未知且可回查原文的必要背景，才限制為資訊不足。引用核對允許標點差異，保留所有文字與否定詞；補充後以最新背景為準。這不是法律專家審查，意圖抽取與其他語意錯誤仍可能發生。

`outputs/evaluation-*.json` 保存完整生成內容與來源；CSV保存標籤。評估僅在 Notebook 與輸出檔案中呈現，不出現在網頁。12題是來源核對的開發草稿，未經法律專家獨立審閱；不冒稱正式保留測試。模型錯誤另列，不在計算時隱藏。資料不足也是有效標籤，但非法JSON或非法標籤是系統錯誤。

方法依據：

1. Vu et al. (2024). FreshLLMs: Refreshing Large Language Models with Search Engine Augmentation. Findings of ACL. https://aclanthology.org/2024.findings-acl.813/
2. Saeidi et al. (2018). Interpretation of Natural Language Rules in Conversational Machine Reading. EMNLP. https://aclanthology.org/D18-1233/

採用參考答案正確性、錯誤前提與規則情境判斷的評估思路。三類標籤和台灣勞動情境是改編，非完整重現原論文。來源ID檢查只確保引用存在且不是新聞，不保證語意支持；模型複查也不等於法律專家審定。

## 驗證與打包

`python -m unittest discover -s tests -v`

若有 Node.js，可另執行 `node tests/test_web.cjs`，檢查來源文字跳脫、展開區塊結構，以及結果先顯示再移動焦點。

`python scripts/package.py` 產出 `deliverables/laborwiki-prototype.zip`，含程式、Wiki、來源、兩份notebook及說明；不含模型、執行器、暫存與使用者查證紀錄。

## 本次使用檢查修正

直接提問（如「我有沒有特休？」）會保留原問題、列出查到的規則；引述職場說法則呈現支持／不符／資訊不足的查證結果。此為前端文字辨識防護，避免模型改寫問題後讓畫面像在反駁使用者；混合提問與引述仍可能辨識不準。完整開發紀錄見 `docs/fix-verification.html`。

網頁補充欄位會保留原始問題，加入最新背景後重新執行完整流程。一般說法已可判定時，不再把精算所需資訊列成必答補問；只有資訊不足的判斷顯示補充欄位。畫面規則說明使用已引用來源的完整短摘要，保留條件與例外，標示為摘要摘錄，不把模型自由擴寫的解釋當作來源原文；模型原始解釋仍保留在查證結果供幕後檢查。來源引用仍可直接開原始網頁；試用期並列多件法院案例時，另提示見解可能不同。

`python scripts/live_regression.py` 為少量虛構開發情境檢查，可加 `probation` 等主題參數。這不是1B正式評估，結果不應當作整體正確率。`python scripts/verify_coverage.py` 用標準函式庫測試與行覆蓋，不會呼叫真實模型。診斷原始輸出僅針對腳本內的虛構案例，保留於 outputs，不記錄使用者網頁對話。

## 2026年11月24日報告與Colab繳交版

本次正式交付位於 `deliverables/submission/`：`Project1A_Report.docx`、`Project1B_Report.docx`、`Project1A_Colab.ipynb`、`Project1B_Colab.ipynb`。兩份 Notebook 已內嵌必要程式及封存資料，可獨立上傳 Colab；繳交請使用檔名含 `Colab` 的版本，`notebooks/` 內原有檔案保留作為早期本機版本。

1B 預設重算原始90次作答，無須下載模型。1A 的免費 Colab CPU 推論可能需要十多分鐘；互動展示單次呼叫等待900秒，正式1B本機實驗仍維持原本240秒。完整操作及連結／附錄查核見繳交資料夾內說明與 `support/`。

Word 內已提供個人貢獻與AI協助揭露草稿，姓名、學號、課程及教師欄位由繳交者填寫；繳交者核閱、編輯後自行轉PDF，錄影另行準備。

## AI 使用揭露與授權

本次 AI 助手協助規劃、程式、公開來源搜尋、摘要、Wiki初稿與開發案例。法律原文、判決及機關資訊回連原網站；新聞只保留短導讀與連結。Ollama與Qwen模型保留其官方授權，這份專案不再散布模型權重。未納入學術技能套件原文或程式碼。使用者尚需確認案例標準與最後報告內容。PDF與螢幕錄影依目前範圍暫不製作。
