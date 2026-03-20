## 1. 專案概覽（Project Overview）

- **程式名稱**：Color Calendar 彩色標籤行事曆
- **版本**：v1.0
- **一句話描述（Elevator Pitch）**：透過終端機定義顏色標籤、建立與檢視個人行程的行事曆工具。
- **目標使用者**：熟悉終端機、需要快速紀錄任務且希望有視覺化分類的使用者。
- **核心價值**：純文字介面操作，搭配顏色標籤分類行程，讓行事曆更一目瞭然。

## 2. CLI 介面規格（Interface Specification）

### `python v1\main.py <command> [options]`

| 指令 | 參數 | 說明 | 範例 |
|---|---|---|---|
| `tag` | `--name TEXT`<br>`--color TEXT` | 設定或更新標籤的代表顏色 | `python v1\main.py tag --name "工作" --color "blue"` |
| `add` | `--date TEXT`<br>`--tag TEXT`<br>`--desc TEXT` | 新增行程 (日期格式 YYYY-MM-DD) | `python v1\main.py add --date "2026-03-20" --tag "工作" --desc "開會"` |
| `list` | `--month TEXT` | 列出行程表 (格式 YYYY-MM，未提供則預設全部) | `python v1\main.py list --month "2026-03"` |
| `delete` | `--id INT` | 刪除指定 ID 的行程 | `python v1\main.py delete --id 1` |

## 3. 資料模型（Data Model）

資料統一儲存於本地端的 JSON 檔案中（`events.json` 與 `tags.json`）。

### Event (行程紀錄)
| 欄位 | 型別 | 說明 | 必填 |
|---|---|---|---|
| id | int | 唯一識別碼，自動遞增 | y |
| date | str | 行程日期 (YYYY-MM-DD) | y |
| tag_name | str | 關聯的標籤名稱 | y |
| description| str | 行程詳細內容 | y |
| created_at | str | 建立時間戳記 (ISO 8601) | y |

### Tag (標籤設定)
| 欄位 | 型別 | 說明 | 必填 |
|---|---|---|---|
| name | str | 標籤名稱做為 Key | y |
| color | str | 終端機顯示的顏色代碼 | y |

## 4. 模組架構（Module Design）

```mermaid
graph TD
    A[使用者輸入 CLI 指令] --> B(CLI 解析層 <br> Typer)
    
    B -->|解析 add, list, delete, tag| C{邏輯層}
    
    C -->|處理資料| D[資料存取層 <br> JSON Storage]
    C -->|格式化輸出| E[介面渲染層 <br> Rich Table]
    
    D -->|讀寫| F[(events.json)]
    D -->|讀寫| G[(tags.json)]
```

## 5.錯誤處理規格（Error Handling）
| 情境 | 預期行為 | 退出碼 |
|---|---|---|
| 找不到指定 ID (`delete`) | 輸出 `Error: Event ID [X] not found.` | 1 |
| 日期格式錯誤 (`add`) | 輸出 `Error: Invalid date format. Use YYYY-MM-DD.` | 1 |
| 使用未定義的標籤顏色 | Rich 回退至預設終端機顏色，不中斷程式 | 0 |
| 必填參數缺失 | Typer 自動輸出 usage hint 與錯誤訊息 | 2 |

## 6.測試案例（Test Cases）
| # | 輸入指令 | 預期輸出 | 通過條件 |
|---|---|---|---|
| 1 | `python main.py tag --name "Exam" --color "red"` | `Success: Tag 'Exam' set to color red.` | stdout 包含 Success，tags.json 寫入正確 |
| 2 | `python main.py add --date "2026-03-25" --tag "Exam" --desc "期中考"` | `Added Event: [1] 2026-03-25 (Exam) 期中考` | stdout 包含 Added，events.json 寫入正確 |
| 3 | `python main.py list` | 以 Rich Table 顯示行程，Exam 顯示為紅色 | 退出碼 0，表格成功渲染 |
| 4 | `python main.py delete --id 999` | `Error: Event ID 999 not found.` | 退出碼 1 |
| 5 | `python main.py add --date "03/25" --tag "A" --desc "B"` | `Error: Invalid date format.` | 退出碼 1 |

## 7.開啟
.\venv\Scripts\activate