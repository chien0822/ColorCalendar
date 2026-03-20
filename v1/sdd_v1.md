## 1. 專案概覽（Project Overview）

- **程式名稱**：Color Calendar 彩色標籤行事曆
- **版本**：v1.0
- **一句話描述（Elevator Pitch）**：透過終端機定義顏色標籤、建立與檢視個人行程的行事曆工具。
- **目標使用者**：熟悉終端機、需要快速紀錄任務且希望有視覺化分類的使用者。
- **核心價值**：純文字介面操作，搭配顏色標籤分類行程，讓行事曆更一目瞭然。

## 2. CLI 介面規格（Interface Specification）

首先於`hw2-implementation-of-sdd-specification-optimization-chien0822`目錄下開好虛擬環境，再進入資料夾`v1`

### `python main.py <command> [options]`

>支援「互動式防呆機制」，若使用者遺漏參數，系統會以對話方式引導輸入，不會直接中斷執行。

| 指令 | 參數/引數 | 說明 | 範例 |
|---|---|---|---|
| `tags` | 無 | 顯示目前所有已設定的標籤與顏色預覽 | `python main.py tags` |
| `tag` | `--name TEXT --color TEXT` | 設定、更新標籤顏色 | `python main.py tag --name "Work" --color "blue"` |
| `tag` | `--name TEXT --delete` | 刪除標籤與其行程 | `python main.py tag --name "Work" --delete` |
| `add` | `--date TEXT`<br>`--tag TEXT`<br>`--desc TEXT` | 新增行程 (支援 YYYY-MM-DD 或 HH:MM) | `python main.py add --date "2026-03-25" --tag "Work"` |
| `list` | `--month TEXT`<br>`--tag TEXT` | 列出行程表 (可依月份或標籤條件篩選) | `python main.py list --month "2026-03"` |
| `edit` | `--id INT` | 編輯指定 ID 的行程 (帶入預設值互動修改) | `python main.py edit --id 1` |
| `search` | `[KEYWORD]` (必填) | 全文搜尋行程內容與標籤，並高亮顯示 | `python main.py search "meeting"` |
| `stats` | 無 | 顯示行事曆數據統計與標籤比例長條圖 | `python main.py stats` |
| `delete` | `--id INT` | 刪除指定 ID 的行程 (y/n) | `python main.py delete --id 1` |
| `clear` | 無 | 清空所有行程資料 (y/n) | `python main.py clear` |
| `export` | `--output TEXT`<br>`--format TEXT`<br>`--month TEXT`<br>`--tag TEXT` | 將行程匯出為 CSV 或純文字檔，可搭配月份或標籤篩選 | `python main.py export --format csv --month 2026-03` |

## 3. 資料模型（Data Model）

資料統一儲存於本地端的 JSON 檔案中（`events.json` 與 `tags.json`），兩份檔案都在 v1 資料夾外。

### Event (行程紀錄)
| 欄位 | 型別 | 說明 | 必填 |
|---|---|---|---|
| id | int | 唯一識別碼，自動遞增 | ✅ |
| date | str | 行程日期 (YYYY-MM-DD 或含時間) | ✅ |
| tag_name | str | 關聯的標籤名稱 | ✅ |
| description| str | 行程詳細內容 | ✅ |
| created_at | str | 建立時間戳記 (ISO 8601) | ✅ |

### Tag (標籤設定)
| 欄位 | 型別 | 說明 | 必填 |
|---|---|---|---|
| name | str | 標籤名稱做為 Key | ✅ |
| color | str | 終端機顯示的顏色代碼 | ✅ |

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
| 找不到指定 ID (`delete`/ `edit`) | 輸出 `Error: Event ID [X] not found.` | 1 |
| 日期格式錯誤 (`add`/ `edit`) | 觸發迴圈，持續提示使用者重新輸入正確格式 | 0 |
| 必填參數缺失 | 不報錯，自動啟動 Rich Prompt 互動式問答 | 0 |
| 查無搜尋結果 (`search`) | 提示找不到包含 [X] 的行程 | 0 |
| `export` 指定不支援的格式 | 輸出 `Error: Unsupported format '[X]'. Use csv or txt.` | 2 |
| `export` 篩選後無符合行程 | 輸出 `Warning: No events found to export.` | 0 |

## 6.測試案例（Test Cases）
| # | 輸入指令 | 預期輸出 | 通過條件 |
|---|---|---|---|
| 1 | `python v1/main.py tag --name "Dating" --color "green"` | ✅ 成功: 標籤 'Exam' 已設定 | tags.json 寫入正確 |
| 2 | `python v1/main.py add` | 終端機跳出 請輸入日期... 的互動式問答 | 成功捕捉缺漏參數並引導輸入 |
| 3 | `python v1/main.py add --date "2026-03-26" --tag "Dating" --desc "with Lisa" ` | ✅ 已新增行程: [1] 2026-03-26 (Dating) - with Lisa | events.json 寫入正確 |
| 4 | `python v1/main.py search "XYZ"` | 找不到包含 'XYZ' 的行程 | 退出碼 0 |
| 5 | `python v1/main.py stats` | 顯示總行程數與 ████ 統計長條圖 | 畫面無亂碼，計算邏輯正確 |
| 6 | `python v1/main.py clear` | 選擇 n，操作取消 | events.json 資料未被刪除 |
| 7 | `python v1/main.py tag --name "Dating" --delete` | 選擇y，執行操作 | events.json內該標籤的行程被刪除，tags.json內該標籤被刪除 |