# Color Calendar v2.0 — Software Design Document (SDD)

## 1. Project Overview

- **程式名稱**：Color Calendar
- **版本**：v2.0
- **一句話描述（Elevator Pitch）**：具備高擴充性的純終端機彩色行事曆，在維持極簡 CLI 操作的基礎上，加入強大的條件檢索、視覺化熱度分析、批次匯入及行程複製功能。
- **目標使用者**：習慣使用終端機、需要快速紀錄任務且希望有視覺化分類的開發者或學生。
- **v1.0 核心功能回顧**：提供行程的新增、列出、編輯、刪除、全文搜尋、標籤管理、統計分析與 CSV/TXT 匯出，資料以 JSON 檔案持久化儲存。
- **v1.0 → v2.0 演化摘要**：v2.0 在完全不修改 v1.0 資料模型、CLI 介面與核心模組的前提下，新增批次匯入（`import`）、週期性行程複製（`duplicate`）兩項全新指令，並強化既有的 `search`（新增條件篩選）與 `stats`（新增月份熱度分析）指令。
- **v2.0 核心價值**：
  - 在不修改 v1.0 資料模型與核心架構的前提下擴充功能（最小化差異原則）。
  - 提升批次處理能力（`import`, `duplicate`），大幅減少重複性輸入的時間成本。
  - 強化資料洞察能力，提供多維度搜尋（`search`）與月份熱度視覺化（`stats`）。

---

## 2. CLI 介面規格

### `python main.py <command> [options]`

以下為 v2.0 支援的完整指令集，所有 v1.0 的指令與參數皆被完整保留，不可刪除或修改。

| 指令 | 參數/引數 | 說明 | 範例 |
|---|---|---|---|
| `tags` | 無 | 顯示目前所有已設定的標籤與顏色預覽 | `python main.py tags` |
| `tag` | `--name TEXT` `--color TEXT` | 新增或更新標籤與對應顏色 | `python main.py tag --name 工作 --color red` |
| `tag` | `--name TEXT` `--delete` | **[v1.1 新增]** 刪除指定標籤，並一併刪除使用該標籤的所有行程（執行前提示確認） | `python main.py tag --name 工作 --delete` |
| `add` | `--date TEXT` `--tag TEXT` `--desc TEXT` | 新增單筆行程，支援互動式提示補齊缺少的參數 | `python main.py add --date 2026-04-01 --tag 工作 --desc "週會"` |
| `list` | `--month TEXT` `--tag TEXT` | 列出行程表，可依月份或標籤篩選 | `python main.py list --month 2026-04` |
| `edit` | `--id INT` | 編輯指定 ID 的行程（互動式，Enter 可保留原值） | `python main.py edit --id 3` |
| `delete` | `--id INT` | 刪除指定 ID 的行程（執行前提示確認） | `python main.py delete --id 3` |
| `clear` | 無 | 清空所有行程資料（危險操作，執行前提示確認） | `python main.py clear` |
| `search` | `KEYWORD` `--month TEXT` `--tag TEXT` | **[v2.0 升級]** 全文搜尋行程內容與標籤，新增 `--month` 與 `--tag` 條件篩選，可單獨或組合使用 | `python main.py search "開會" --tag "工作"` |
| `stats` | 無 | **[v2.0 升級]** 顯示行事曆統計儀表板，底部新增月份行程熱度長條圖區塊 | `python main.py stats` |
| `export` | `--output TEXT` `--format TEXT` `--month TEXT` `--tag TEXT` | 匯出行程為 CSV 或純文字（輸出至 HW2/ 根目錄） | `python main.py export --format csv --month 2026-03` |
| `import` | `--file TEXT` `--template` | **[v2.0 新增]** 從 CSV 批次匯入行程；`--template` 可產生空白範本 | `python main.py import --file "data.csv"` |
| `duplicate` | `--id INT` | **[v2.0 新增]** 以現有行程為範本，互動式建立多筆週期性重複行程 | `python main.py duplicate --id 3` |

---

## 3. 資料模型

> **核心設計邏輯：** 為確保 v1.0 完全向下相容，v2.0 **未對資料模型進行任何修改**。新功能（如月份熱度分析、條件篩選）皆透過對現有 `date` 與 `tag_name` 欄位的動態運算來達成。

### Event (`events.json`)

| 欄位 | 型別 | 說明 | 必填 |
|---|---|---|---|
| id | int | 唯一識別碼，自動遞增；`import` 時自動防撞重新指派 | ✅ |
| date | str | 行程日期，格式為 YYYY-MM-DD 或 YYYY-MM-DD HH:MM | ✅ |
| tag_name | str | 關聯的標籤名稱 | ✅ |
| description | str | 行程詳細內容 | ✅ |
| created_at | str | 建立時間戳記（ISO 8601），`duplicate` 建立的行程會產生新時間戳記 | ✅ |

### Tag (`tags.json`)

| 欄位 | 型別 | 說明 | 必填 |
|---|---|---|---|
| name (key) | str | 標籤名稱，作為 JSON 物件的 key | ✅ |
| color (value) | str | 終端機顯示的 Rich 顏色代碼（如 red、blue） | ✅ |

---

## 4. 模組架構

v2.0 嚴格遵循**架構修改最小化原則**，沿用 v1.0 的單一進入點（`main.py`）與三層架構設計，僅在指令層（Commands Layer）新增或強化指令，驗證層與資料存取層完全不變。v2.0 新增的 `extract_month()` 輔助函式也歸屬於既有的驗證與輔助層，不引入新模組。

### 系統架構圖

```mermaid
graph TD
    CLI[使用者輸入 / main.py] --> Router[Typer CLI Router]

    subgraph Commands Layer 指令層
        Router --> V1Compat[v1.0 相容指令<br>add / list / edit / delete<br>clear / export / tag / tags]
        Router --> V2Modify[v2.0 強化指令<br>search / stats]
        Router --> V2New[v2.0 新增指令<br>import / duplicate]
    end

    subgraph Validation & Utils Layer 驗證與輔助層
        V1Compat --> Utils[validate_date<br>get_formatted_tag<br>get_next_id<br>extract_month ← v2.0 新增]
        V2Modify --> Utils
        V2New --> Utils
    end

    subgraph Data Access Layer 資料存取層
        Utils --> DBRead[load_json]
        Utils --> DBWrite[save_json]
    end

    DBRead --> F1[(events.json)]
    DBRead --> F2[(tags.json)]
    DBWrite --> F1
    DBWrite --> F2
```

### `import` 指令執行流程圖

選擇 `import` 作為最複雜功能的流程說明，原因在於它涵蓋：檔案驗證、多條件列驗證、ID 衝突處理、匯入前預覽確認，以及批次寫入等多個步驟。

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant Utils
    participant DataLayer

    User->>CLI: import --file "data.csv"
    CLI->>CLI: 檢查檔案是否存在
    alt 檔案不存在
        CLI-->>User: Error: 找不到檔案，退出碼 1
    else 檔案存在
        CLI->>CLI: 逐列讀取 CSV
        loop 每一列資料
            CLI->>Utils: validate_date(date)
            alt 欄位缺失 / 日期格式錯誤 / 必填為空
                CLI->>CLI: 記錄至 skipped 清單（含原因）
            else 資料合法
                CLI->>CLI: 加入 valid_rows 清單
            end
        end

        CLI-->>User: 顯示預覽摘要（將匯入 N 筆，跳過 M 筆）
        User->>CLI: 確認執行 (y/n)

        alt 使用者取消
            CLI-->>User: 操作已取消
        else 使用者確認
            CLI->>DataLayer: load_json（讀取現有行程）
            loop 每一筆合法資料
                CLI->>Utils: get_next_id（自動防 ID 衝突）
                CLI->>CLI: 建立新 Event 物件（新 created_at）
            end
            CLI->>DataLayer: save_json（批次寫入）
            CLI-->>User: 成功匯入 N 筆，跳過 M 筆
        end
    end
```

### `duplicate` 指令執行流程圖

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant Utils
    participant DataLayer

    User->>CLI: duplicate --id 3
    CLI->>DataLayer: load_json（讀取所有行程）
    CLI->>CLI: 查找 ID=3 是否存在
    alt ID 不存在
        CLI-->>User: Error: Event ID [3] not found.，退出碼 1
    else ID 存在
        CLI-->>User: 顯示來源行程內容
        User->>CLI: 輸入重複間隔天數、起始日、結束日
        CLI->>Utils: validate_date（驗證日期格式）
        CLI->>CLI: 計算所有符合條件的重複日期清單
        CLI-->>User: 詢問是否修改標籤與內容（Enter 保留原值）
        CLI-->>User: 顯示預覽（將建立 N 筆，列出日期）
        User->>CLI: 確認執行 (y/n)
        loop 每一筆新日期
            CLI->>Utils: get_next_id（取得新 ID）
            CLI->>CLI: 建立新 Event（新 ID、新 created_at）
        end
        CLI->>DataLayer: save_json（批次寫入）
        CLI-->>User: 成功建立 N 筆重複行程
    end
```

---

## 5. 錯誤處理規格

以下整合 v1.0 原有規格與 v2.0 新增情境，完整列出所有指令的錯誤行為。

| 情境 | 預期行為 | 退出碼 |
|---|---|---|
| `edit` / `delete` 找不到指定 ID | 輸出 `Error: Event ID [X] not found.` | 1 |
| `tag --delete` 找不到指定標籤 | 輸出錯誤提示並中斷 | 1 |
| `export` 篩選後無符合行程 | 輸出 `Warning: No events found to export.` | 0 |
| `export` 指定不支援的格式 | 輸出 `Error: Unsupported format '[X]'. Use csv or txt.` | 2 |
| `import` 找不到指定檔案 | 輸出錯誤提示並中斷 | 1 |
| `import` CSV 中欄位缺失或日期格式錯誤 | 跳過該列，於最終摘要回報跳過行數與原因，其餘合法資料正常匯入 | 0 |
| `import` 匯入 ID 與現有行程衝突 | 自動重新指派新 ID，不中斷流程，不需使用者介入 | 0 |
| `import` 篩選後無可匯入的合法資料 | 輸出提示並中斷，不寫入任何資料 | 0 |
| `duplicate` 找不到指定 ID | 輸出 `Error: Event ID [X] not found.` | 1 |
| `duplicate` 結束日期早於開始日期 | 輸出錯誤提示並中斷 | 1 |
| JSON 檔案權限不足無法寫入 | 捕捉 `OSError`，輸出錯誤提示並中斷 | 1 |

---

## 6. 向下相容性設計（Backward Compatibility）

### 保留的 v1.0 介面

v2.0 中所有 v1.0 指令的參數名稱、輸出行為與退出碼均維持不變。v2.0 僅新增指令與 option，不刪除、不重新命名任何既有介面。

| v1.0 指令 | v2.0 行為 | 是否相容 |
|---|---|---|
| `python main.py tags` | 行為完全不變 | ✅ 完全相容 |
| `python main.py tag --name X --color Y` | 行為完全不變 | ✅ 完全相容 |
| `python main.py tag --name X --delete` | 行為完全不變（此為 v1.1 已加入的功能） | ✅ 完全相容 |
| `python main.py add --date X --tag Y --desc Z` | 行為完全不變 | ✅ 完全相容 |
| `python main.py list --month X --tag Y` | 行為完全不變 | ✅ 完全相容 |
| `python main.py edit --id X` | 行為完全不變 | ✅ 完全相容 |
| `python main.py delete --id X` | 行為完全不變 | ✅ 完全相容 |
| `python main.py clear` | 行為完全不變 | ✅ 完全相容 |
| `python main.py search KEYWORD` | 無附加條件時行為與 v1.0 相同；v2.0 額外支援 `--month` 與 `--tag` | ✅ 完全相容 |
| `python main.py stats` | 輸出結構不變，v2.0 在末尾新增月份熱度區塊 | ✅ 完全相容 |
| `python main.py export --format X` | 行為完全不變 | ✅ 完全相容 |

### 破壞性變更（Breaking Changes）

> 本版本無 Breaking Changes。v2.0 資料模型（`events.json`、`tags.json`）結構與 v1.0 完全相同，v1.0 產生的資料檔案可直接供 v2.0 使用，無需任何轉換。

### 遷移策略（Migration Strategy）

由於資料模型未作任何修改，v1.0 與 v2.0 共用相同的 `events.json` 與 `tags.json`（皆位於 HW2/ 根目錄）。使用者無需執行任何遷移腳本，將程式切換至 v2.0 後可直接繼續使用既有資料。

---

## 7. 測試案例（Test Cases）

### v1.0 繼承案例（v2.0 須全數通過）

以下為 v1.0 SDD 定義的測試案例，v2.0 需確保全數相容。

| # | 輸入指令 | 預期輸出 | 通過條件 |
|---|---|---|---|
| 1 | `python main.py add --date 2026-04-01 --tag 工作 --desc "週會"` | 輸出含 `✅ 已新增行程` 的成功提示 | stdout 含「已新增行程」，退出碼 0 |
| 2 | `python main.py list` | 列出所有行程的 Rich 表格 | 退出碼 0，表格正常渲染 |
| 3 | `python main.py list --month 2026-04` | 只列出 2026 年 4 月的行程 | 非 4 月行程不出現 |
| 4 | `python main.py edit --id 1` | 互動式提示修改欄位，Enter 保留原值 | 退出碼 0，資料正確更新 |
| 5 | `python main.py delete --id 999` | 輸出 `Error: Event ID [999] not found.` | 退出碼 1 |
| 6 | `python main.py search "週會"` | 列出包含「週會」的行程，關鍵字高亮 | 退出碼 0，高亮正確顯示 |
| 7 | `python main.py export --format txt` | 產生 `events_export.txt` 至 HW2/ 根目錄 | 檔案存在，內容正確 |
| 8 | `python main.py export --format xml` | 輸出 `Error: Unsupported format 'xml'.` | 退出碼 2 |

### v2.0 新增案例

| # | 驗收情境 | 預期結果 | 通過條件 |
|---|---|---|---|
| 9 | `search "meeting" --tag "Work"` | 只顯示標籤為 Work 且描述含 meeting 的行程，關鍵字高亮 | 條件與關鍵字交集正確，退出碼 0 |
| 10 | `search "報告" --month "2026-03"` | 只在 2026 年 3 月的行程中搜尋 | 非 3 月行程不出現，退出碼 0 |
| 11 | `import --template` | 產生 `events_template.csv` 至 HW2/ 根目錄，僅含標題列 | 檔案存在，欄位名稱正確 |
| 12 | `import --file "data.csv"`（含 5 筆合法、2 筆日期格式錯誤） | 顯示「將匯入 5 筆，跳過 2 筆」摘要，確認後寫入 | 終端機正確回報跳過行數與原因，退出碼 0 |
| 13 | 匯入含與現有行程 ID 相同的資料 | 衝突資料自動獲得新 ID，原行程不受影響 | 資料完整，無報錯中斷 |
| 14 | `duplicate --id 3`（來源存在） | 互動提示輸入間隔與日期範圍，Enter 可保留標籤與內容，確認後批次建立 | 新行程有獨立 ID 與新 `created_at`，原行程不變 |
| 15 | `duplicate --id 999`（ID 不存在） | 輸出 `Error: Event ID [999] not found.` | 退出碼 1，不新增任何資料 |
| 16 | `stats`（含跨多月份的行程） | 標籤統計後新增「月份行程熱度」區塊，每月一列含長條圖 | 比例縮放正確，標籤統計區塊不受影響，退出碼 0 |
| 17 | `stats`（所有行程同一月份） | 月份熱度區塊仍正常顯示，僅一列，長條為最大長度 | 退出碼 0，渲染正常 |