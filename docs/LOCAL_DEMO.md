# 本機 demo 網頁：下載與啟動

本專案包含原本的完整網頁：對話查證、補充背景與三主題勞動權益 Wiki。網頁固定使用「主張拆解＋RAG＋來源複查」，不顯示1B效能比較或幕後分析選項。

## 需要哪些檔案

請下載整個儲存庫（GitHub的 Code → Download ZIP），不要只下載 index.html：

- [網頁介面](../web/)：index.html、style.css、app.js。
- [本機伺服器](../server.py)：提供網頁與查證服務。
- [核心程式](../laborwiki/)：檢索、模型介面與完整查證流程。
- [來源](../data/sources.json) 與 [Wiki](../wiki/)：提供查證與主題頁所需的資料。

## Windows PowerShell

1. 安裝 Python 3.10以上，以及 [官方 Ollama](https://ollama.com/download)。核心網頁使用Python標準函式庫，無須額外pip套件。
2. 確認Ollama已啟動，於終端機執行 `ollama pull qwen3:8b`，首次下載約5.2 GB，另需執行器、記憶體及暫存空間。若服務未自動啟動，在另一個終端機執行 `ollama serve`。
3. 在專案根目錄（含server.py的資料夾）開啟PowerShell並執行：

```powershell
$env:LABORWIKI_MODEL = 'qwen3:8b'
python -X utf8 server.py
```

4. 開啟 [http://127.0.0.1:8765/](http://127.0.0.1:8765/)。模型未就緒時可先閱讀Wiki，實際查證需要模型服務。
5. 輸入虛構職場情境，按查證，等待處理；需要補充時再填入背景。CPU（Central Processing Unit，中央處理器）執行可能需要數分鐘。
6. 使用完畢可回到伺服器終端機按Ctrl+C停止。關閉該電腦後，這個本機網址無法繼續使用。

## macOS／Linux

安裝Python與Ollama、下載相同模型後，在專案根目錄執行：

```sh
LABORWIKI_MODEL=qwen3:8b python3 server.py
```

同樣開啟 [http://127.0.0.1:8765/](http://127.0.0.1:8765/)。

## 只想直接試問

請使用 [Project1A_Colab_簡單互動應用.ipynb](../deliverables/submission/Project1A_Colab_簡單互動應用.ipynb)，或按 [Colab入口](https://colab.research.google.com/github/Jennifer-Yen/ncku-project1-laborwiki/blob/main/deliverables/submission/Project1A_Colab_%E7%B0%A1%E5%96%AE%E4%BA%92%E5%8B%95%E6%87%89%E7%94%A8.ipynb)。Colab提供筆記本表單體驗；本頁說明的是下載後在自己電腦執行的原網頁。

GitHub上的HTML檔案預覽不會啟動Python或模型；不提供虛構的公開AI網站網址。來源為固定選編快照，回答仍須回查原始資料與適用限制。
