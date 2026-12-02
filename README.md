# 勞動有據｜臺灣勞動權益 LLM Wiki

NCKU Project 1A／1B：將職場對話拆解成可查證的主張，檢索臺灣勞動法規、官方問答與法院案例，再根據來源複查回答。涵蓋工讀／部分工時、試用期、工時／加班三個主題。

**給使用者：想實際提問，請先開啟下方「簡單互動應用」。不必下載整個專案或安裝本機模型。**

[![在 Colab 開啟簡單互動應用](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Jennifer-Yen/ncku-project1-laborwiki/blob/main/deliverables/submission/Project1A_Colab_%E7%B0%A1%E5%96%AE%E4%BA%92%E5%8B%95%E6%87%89%E7%94%A8.ipynb)

## Prototype如何試用（建議入口）

1. 點上方按鈕，登入自己的 Google 帳號；也可下載 [簡單互動應用 Notebook](deliverables/submission/Project1A_Colab_簡單互動應用.ipynb)，到 [Google Colab](https://colab.research.google.com/) 選「檔案 → 上傳筆記本」。
2. 使用一般 Python 3 CPU 執行階段，選「執行階段 → 全部執行」。若 Colab 提醒筆記本由外部建立，請先閱讀程式，再決定是否執行。
3. 第一次會從官方來源安裝 Ollama（本機模型執行工具）、必要解壓縮工具，並下載約 5.2 GB 的 Qwen3 8B 模型。這裡的「本機」指 Colab 配置的雲端虛擬機，不會連線至作者電腦。
4. 等待上方示範與模型準備完成，再到筆記本後段的互動表單，輸入虛構職場說法、選擇主題，按「開始查證」。不知道主題時，保留「全部主題」。
5. 查看主張、核對結果、來源與仍需補充的背景。可按來源連結自行查閱。結果不代表法律專業意見。

請預留時間：免費 CPU 很慢；先前一次完整查證實測約 **14 分 19 秒**，尚不含首次下載模型。每次提問需要多階段模型呼叫，可能花數分鐘以上，也可能逾時。Colab 免費資源並非保證可用；本案不會自動購買 GPU、額度或付費模型 API。

建議先試：

> 核心主張：在適用勞基法的一般平日加班情況，雇主可以不經勞工同意，強迫只能換補休。只核對這個一般規則。

若只想先確認資料與檢索，可將 `RUN_GENERATION = False` 後執行，並不要按互動表單的「開始查證」；按下查證仍會啟動模型下載與推論。中斷或刪除 Colab 執行階段後，需重新執行，可能需要重新下載模型。請使用虛構情境，避免輸入姓名、雇主名稱或其他個人資料。

## 檔案怎麼選

| 目的 | 檔案／入口 | 內容 |
| --- | --- | --- |
| 直接提問、體驗應用 | [Project1A_Colab_簡單互動應用.ipynb](deliverables/submission/Project1A_Colab_簡單互動應用.ipynb) | 自帶必要程式、資料與互動表單 |
| 檢視 1A 完整建置流程 | [Project1A_Colab.ipynb](deliverables/submission/Project1A_Colab.ipynb) | 從來源、Wiki、RAG、模型、完整查證到網頁程式；41格、22個程式格 |
| 重算 1B 正式實驗 | [Project1B_Colab.ipynb](deliverables/submission/Project1B_Colab.ipynb) | 預設重算封存的90次真實作答，不下載模型、不重跑推論 |
| 操作本機 demo 網頁 | [啟動說明](docs/LOCAL_DEMO.md) · [網頁原始碼](web/) | 下載專案後，在自己的電腦啟動完整網頁與本機模型 |
| 查看原始實驗資料 | [正式實驗資料夾](docs/project1b/run-20261123-v2/) | 30題、90次原始回答、逐題表與設定清單 |

完整建置版會各做一次一般 RAG 與完整流程，可能比簡單互動版耗時更久。想快速體驗，選「簡單互動應用」即可。`notebooks/` 是早期本機開發版；繳交與 Colab 試用請使用上表 `deliverables/submission/` 版本。

## 下載完整專案

在 GitHub 頁面選 **Code → Download ZIP**，解壓縮後即可查看網頁程式、Notebook與實驗資料；Word報告與繳交壓縮檔由作者自行保留，不在公開版本提供。亦可使用 Git：

```sh
git clone https://github.com/Jennifer-Yen/ncku-project1-laborwiki.git
cd ncku-project1-laborwiki
```

GitHub 下載包不包含模型權重與 Ollama 執行器；需要時由自己的環境向官方下載。

## 在自己的電腦開啟原網頁

如果想操作完整網頁，請下載專案，安裝 Python 3.10 以上版本，以及 [官方 Ollama](https://ollama.com/download)。網頁與核心檢索使用 Python 標準函式庫，不需要額外安裝 pip 套件。

先確認 Ollama 已啟動，再於終端機下載模型：

```sh
ollama pull qwen3:8b
```

Windows PowerShell 進入專案資料夾後執行：

```powershell
$env:LABORWIKI_MODEL = 'qwen3:8b'
python -X utf8 server.py
```

macOS／Linux：

```sh
LABORWIKI_MODEL=qwen3:8b python3 server.py
```

瀏覽器開啟 [http://127.0.0.1:8765/](http://127.0.0.1:8765/)。模型需約5.2 GB下載空間，另需執行器、記憶體與暫存空間；CPU執行可能較慢。若 Ollama 未自動啟動，可在另一個終端機執行 `ollama serve`。網頁固定提供完整查證，不顯示1B實驗比較模式。

目前沒有另行部署持續運作的公開 AI 網站。GitHub 提供原始碼下載與 Notebook 入口；Colab 由老師自己的雲端執行階段運作，作者電腦關機不影響老師的執行階段，但 Colab 仍可能因閒置或資源限制中止。[GitHub Pages 僅託管靜態網站](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)，[免費 Colab 有執行與網頁介面使用限制](https://research.google.com/colaboratory/faq.html)，所以本案不以免費 Colab 作為長期公開網站主機。

## 系統做了什麼

1. **主張拆解**：從對話抽出需要核對的說法。
2. **RAG（Retrieval-Augmented Generation，檢索增強生成）**：先取回來源，再交由 LLM（Large Language Model，大型語言模型）回答。
3. **來源複查**：另一次模型呼叫檢查來源是否支持主張；複查不是法律專家審查，也不是模型內部思考鏈的揭露。
4. **呈現結果**：提供來源、適用限制與待釐清背景。

檢索為中文字元1至3 gram（連續字元片段）的 TF-IDF（Term Frequency–Inverse Document Frequency，詞頻與逆文件頻率）向量及餘弦相似度，不是神經語意嵌入。完整流程包含一般 RAG，再加拆解與複查，兩者並不互斥。

## 資料與正式實驗限制

來源為 **2026年11月20日的選編快照，共13筆**，不是最新、完整的臺灣法律資料庫。`data/sources.json` 記錄原始連結、摘要、收錄方式與限制；`wiki/` 是依來源建立的主題頁。法院判決僅代表個案見解，可能有例外及不同審級；新聞供背景討論，不作為法律結論與評估答案的依據。

1B 固定30題、三版本共90次模型作答：A（直接回答）21/30、B（一般RAG）27/30、C（完整流程）28/30；中位耗時分別為19.8、45.3、80.8秒。C僅比B多符合1題，不能宣稱普遍優於一般RAG。題庫與參考標準含AI協助，未經法律專家獨立標註，也沒有真人理解度測試。

方法參考、APA 文獻及改編範圍請見 [實驗方案](docs/project1b/protocol.md) 與 [1B Notebook](deliverables/submission/Project1B_Colab.ipynb)。原始答案保留於 `docs/project1b/run-20261123-v2/answers.jsonl`；停止的先導輪另存，不計入正式分數。

## 專案目錄與驗證

- `laborwiki/`：檢索、模型介面、查證與評估程式。
- [web/](web/)、[server.py](server.py)：完整本機 demo 網頁介面與伺服器；[啟動步驟](docs/LOCAL_DEMO.md)。
- `data/`、`wiki/`：選編來源、題庫與知識頁。
- `scripts/`、`tests/`：建置、評估、打包與檢查工具。
- `docs/`：設計、正式實驗與開發紀錄。
- `deliverables/submission/`：三份Colab Notebook及佐證資料。
- [開發紀錄](README_DEVELOPMENT.md)：原本的本機開發說明，部分路徑限作者環境，教師操作以上述步驟為準。

可用 `python -m unittest discover -s tests -v` 檢查程式；若已安裝 Node.js，可另用 `node tests/test_web.cjs` 檢查前端。上述檢查不代表再次執行90次模型推論。

完整建置版已於 **2026年12月3日在乾淨的免費CPU Colab全程執行**：Python 3.13.18、2個CPU、約12.67 GB記憶體；初始專案目錄不存在，Ollama未預裝。22個程式格依序完成，包含來源與Wiki建立、真實檢索、官方Ollama安裝、Qwen3 8B下載、B與C推論、網頁檔案建立、互動表單、14項檔案校驗與打包。示範題的B耗時552.07秒、C耗時800.36秒，均判「與來源不符」；整體建置1454.09秒（約24分14秒）。這是單題工程驗收，不納入正式1B分數，也不代表所有法律回答皆正確。

首次實跑的B、C已完成，但最後校驗發現JSON結尾換行差異；產生器已明確保留`%%writefile`會寫出的結尾換行，並在另一個乾淨Colab從頭重跑通過。詳見 [最終Colab驗收](deliverables/submission/support/colab-construction-validation-20261203.json)、[首次失敗與修正紀錄](deliverables/submission/support/colab-construction-first-run-20261203.json)。紀錄明列證據為頁面觀察與逐格核對，未冒稱已下載原始執行Notebook或模型JSON。

免費CPU可能很慢；上列耗時僅代表當次環境。只檢查建置與檢索，可將`RUN_MODEL=False`，但這不算完成模型推論。較早的 [本機建置驗證](deliverables/submission/support/construction-validation.json) 與 [簡單互動版／1B Colab觀察紀錄](deliverables/submission/support/colab-validation.json) 仍保留，與本次完整建置驗收分開。

1B亦於2026年12月3日從GitHub直接在Colab完成8個預設程式格，封存資料校驗及重算與原摘要一致；不下載模型、不新增90次作答。詳見 [1B Colab重算驗證](deliverables/submission/support/colab-1b-validation-20261203.json)。

## 個人貢獻、AI協助與來源權利

AI助手協助需求整理、程式、來源查找與摘要、Wiki、題庫、實驗整理及報告草稿。公開版本的Notebook保留 AI 協助揭露。報告與課程繳交檔案由作者自行保留與整理，不提供公開下載。

法律、官方資料、法院判決、新聞及論文的權利與使用條件依原始來源；本專案保留連結與出處，不轉授權第三方內容。Ollama與Qwen3依各自官方授權使用，本儲存庫不散布模型權重。本案是課堂雛型，回答須由使用者回查來源與適用條件。
