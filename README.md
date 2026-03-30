[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/5PhkpLhw)
# HW2: Color Calendar 彩色標籤行事曆

## 1. 專案簡介

**Color Calendar (`ccal`)** 是一個純命令列 (CLI) 介面的個人行事曆工具。

本專案的設計初衷源自於我個人非常喜歡的一款手機行事曆 App「TimeTree」。TimeTree 的一大特色是可以區分行程類別、自訂類別名稱與顏色，讓行事曆看起來活潑可愛，同時協助使用者一目瞭然該月的行程重心。

- **v1.0 功能描述**：專為熟悉終端機的開發者/學生設計，在不離開終端機的情況下，快速進行行程的 CRUD（新增、讀取、修改、刪除）。透過自訂的「顏色標籤 (Tag)」系統，將不同類型的任務（如：工作、學習、考試）以不同顏色渲染於終端機中。
- **v1.0 到 v2.0 的演化摘要**：從基礎的單筆行程紀錄，進化為具備「批次處理能力（CSV 匯入、快速複製）」與「進階資料洞察（多維度條件搜尋、月份熱度統計圖）」的成熟 CLI 工具，且完全維持了向下相容性。

## 2. v1.0 設計

為了確保 v2.0（或未來的 v3.0）的擴充性，我在 v1.0 階段做了以下關鍵的預先考量與設計決策：

* **選用 `typer` 而非內建 `argparse` 或 `click`：**
    考慮到未來指令勢必會增加許多參數（如 v2.0 的條件篩選），`typer` 利用 Python Type Hints 自動生成 CLI 介面的特性，讓新增參數（Option）只需在函式定義中加一行程式碼，不僅減少 Boilerplate 程式碼，也完美避免了手動解析參數可能造成的 Bug。
* **資料存取邏輯獨立化 (Storage Abstraction)：**
    我刻意將 JSON 的讀取與寫入封裝成獨立的 `load_json()` 與 `save_json()` 函式。這樣做的預判是：若未來版本（如 v3.0）需要將儲存層升級為 SQLite 或連接雲端資料庫，業務邏輯層（如 `add`, `list` 指令）完全不需要修改，只需抽換 Storage 函式的內部實作即可。
* **資料模型預留 `created_at` 與唯一 `id`：**
    在 v1.0 中 `created_at` 雖然未被直接顯示，但這是為了未來的「排序、審計或資料同步」預留的 Metadata 欄位。而強制每筆行程都有唯一整數 `id`，則是為了確保未來在做「編輯、刪除或複製」時，有絕對可靠的識別碼，而不是依賴容易重複的名稱或日期字串比對。
* **扁平化的指令介面設計：**
    將指令設計為扁平結構（如 `add`, `tag`, `search`）搭配參數（`--options`），而非深層的子指令。這確保了日後新增功能時，可以直接在既有指令上掛載新參數（如 v2.0 的 `search --month`），而不會破壞既有使用者的操作習慣。

## 3. v2.0 實作說明

在閱讀 Agent 產生的 v2.0 需求後，我將核心目標定調為：**嚴守開閉原則（OCP），在零變更 Data Schema 的前提下達成所有新需求。**

以下為幾個非顯而易見的實作選擇：
* **CSV 匯入的 ID 防撞機制 (ID Collision Handling)：**
    在實作 `import` 時，若直接覆蓋既有 ID 會導致資料毀損。我的策略是：優先嘗試保留 CSV 原始的 ID；但若發現該 ID 在系統中已存在，則系統會在背景靜默呼叫 `get_next_id()` 重新指派新 ID，確保匯入過程流暢不中斷。
* **月份萃取邏輯 (Month Extraction)：**
    在處理 `stats` 月份熱度時，考慮到 `date` 欄位可能包含時間（YYYY-MM-DD HH:MM），我實作了一個輕量級的 `extract_month` 函式，直接擷取字串前 7 碼（`date_str[:7]`）。這比呼叫 `datetime.strptime` 效能更好且不會拋出例外，確保統計圖表渲染的穩定性。
* **互動式複製 (`duplicate`) 的防呆設計：**
    複製行程通常只需改日期，因此我採用 `Prompt.ask(..., default=...)` 帶入來源行程的原始資料。使用者只需狂按 Enter 即可保留原值，大幅降低操作阻力。

## 4. 向下相容性實作

* **零資料庫遷移 (Zero Migration)：**
    v2.0 完全沿用了 v1.0 的 `events.json` 與 `tags.json` 結構。新功能（如按月份統計）皆透過記憶體內運算（In-memory processing）動態產生，無需新增額外欄位。這意味著 v1.0 使用者升級程式後，不需執行任何資料遷移腳本即可無縫使用。
* **參數擴充而非取代：**
    針對 `search` 指令，v2.0 透過增加可選參數 `--month` 與 `--tag` 來達成條件篩選。若使用者按照 v1.0 習慣只輸入 `python main.py search "關鍵字"`，程式將自動忽略未提供的篩選條件，維持原有的全域搜尋行為。
* **UI Append 模式：**
    在 `stats` 功能中，月份熱度圖是以「附加 (Append)」的方式顯示在原本的標籤長條圖下方。這種做法既滿足了新需求，也保證了舊有使用者對介面排版的熟悉感不受破壞。

## 5. 架構演化比較

| 面向 | v1.0 | v2.0 |
|---|---|---|
| **核心目標** | 基礎 CRUD 與標籤著色渲染 | 批次作業、條件過濾、資料洞察 |
| **資料存儲** | JSON 檔案 | JSON 檔案（無更動，維持相容） |
| **CLI 解析** | `typer` | `typer` |
| **指令數量** | 6 個 (tag, tags, add, list, edit, delete) | 9 個 (+ search, stats, import, duplicate) |
| **搜尋機制** | 單一關鍵字比對 | 複合條件篩選 (Keyword + Month + Tag) |
| **統計圖表** | 無 | 標籤分佈長條圖 + 月份熱度長條圖 |

## 6. 開發環境與套件

- **程式語言**：Python 3.14.3
- **核心套件**：
  - `typer`：用於建構現代化且易用的 CLI 指令解析。
  - `rich`：用於在終端機中渲染高對比顏色與格式化的行程表格。

## 7. 環境需求與執行方式

1. 進入專案目錄

開啟終端機 (Terminal / PowerShell) 並確認已進入本專案的根目錄 `hw2-implementation-of-sdd-specification-optimization-chien0822`。

2. 建立 Python 虛擬環境
```bash
python -m venv venv
```

3. 啟動虛擬環境

- Windows (PowerShell/CMD): `.\venv\Scripts\activate`
- macOS / Linux: `source venv/bin/activate`


4. 安裝依賴套件

- v1.0
```bash
cd v1/
pip install -r requirements.txt
python main.py --help #問這是什麼是否必要
```

- v2.0
```bash
cd v2/
pip install -r requirements.txt
python main.py --help
```

5. 執行主程式

注意是在 **v1** 還是 **v2** 的目錄下，在預期的目錄下執行 sdd 中提供的指令即可使用 Color Calendar。
```bash
python main.py --help
```
呼叫 Typer 內建的說明文件系統，就能查看本程式所有支援的指令、參數及其說明。

## 8. 已知限制與未來展望

### 目前的限制

- **同時寫入風險**
  
  因為採用單純的 JSON 檔案讀寫，若未來開發 Web 介面或有多個終端機同時進行寫入（Race Condition），可能導致資料覆蓋或毀損。

- **效能瓶頸**
  
  目前所有操作皆是「將 JSON 完整載入記憶體 -> 運算 -> 完整覆寫」，當行程數量達到數萬筆時，search 與 stats 的速度將明顯下降。

### v3.0 改進方向

- **資料庫遷移**
  
  實作 migrate.py，將底層儲存全面升級為 SQLite，並透過 SQLAlchemy 進行 ORM 管理，以解決效能與並發問題。

- **雲端同步**
  
  串接 Google Calendar API，讓 CLI 新增的行程能雙向同步至使用者的手機行事曆中。

- **時區支援**
  
  在 Data Model 中引入 Timezone 概念，適應跨國工作者或遠距會議的需求。