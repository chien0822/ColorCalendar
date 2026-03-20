[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/5PhkpLhw)
# HW2-Implementation-of-SDD-Specification-Optimization

## Color Calendar 彩色標籤行事曆

**Color Calendar** 是一個純命令列 (CLI) 介面的個人行事曆工具。
專為熟悉終端機的使用者設計，讓使用者能在不離開終端機的情況下，快速新增、刪除行程。透過自訂的「顏色標籤 (Tag)」系統，能將不同類型的任務（如：工作、學習、考試）以不同顏色渲染於終端機中，讓行程一目瞭然。

## 開發環境與套件

- **程式語言**：Python 3.14.3
- **核心套件**：
  - `typer`：用於建構現代化且易用的 CLI 指令解析。
  - `rich`：用於在終端機中渲染高對比顏色與格式化的行程表格。

## 系統安裝與環境設定

1. 進入專案目錄

開啟終端機 (Terminal / PowerShell) 並確認已進入本專案的根目錄。

2. 建立 Python 虛擬環境
```bash
python -m venv venv
```

3. 啟動虛擬環境

- Windows (PowerShell/CMD): `.\venv\Scripts\activate`
- macOS / Linux: `source venv/bin/activate`
4. 安裝依賴套件

`pip install -r requirements.txt`

## 指令教學與實作範例

見 sdd_v1.md