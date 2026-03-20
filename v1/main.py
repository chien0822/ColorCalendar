import json
import os
from datetime import datetime
from collections import Counter

import typer
from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich.panel import Panel
from rich.text import Text

import pathlib

# 初始化 CLI 應用與 Rich 輸出終端
app = typer.Typer(help="個人彩色行事曆 (Color Calendar) CLI - v1.0", add_completion=False)
console = Console()

# --- 1. 資料存取層 (Storage Layer) ---
BASE_DIR = pathlib.Path(__file__).parent.parent  # 指向 HW2/
EVENTS_FILE = str(BASE_DIR / "events.json")
TAGS_FILE = str(BASE_DIR / "tags.json")

def load_json(filepath: str, default_data):
    """讀取 JSON 檔案，若不存在或損毀則回傳預設值"""
    if not os.path.exists(filepath):
        return default_data
    with open(filepath, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return default_data

def save_json(filepath: str, data):
    """將資料安全地寫入 JSON 檔案"""
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_next_id(events: list) -> int:
    """計算下一個可用的行程 ID"""
    if not events:
        return 1
    return max(e["id"] for e in events) + 1

# --- 2. 輔助與驗證層 (Validation & Utils) ---
def validate_date(date_str: str) -> bool:
    """驗證日期格式，支援 YYYY-MM-DD 與 YYYY-MM-DD HH:MM"""
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M"):
        try:
            datetime.strptime(date_str, fmt)
            return True
        except ValueError:
            continue
    return False

def get_formatted_tag(tag_name: str, tags: dict) -> str:
    """取得帶有 Rich 顏色標籤的文字"""
    color = tags.get(tag_name, "white")
    return f"[{color}]{tag_name}[/{color}]"

# --- 3. 業務邏輯與指令層 (Commands Layer) ---

@app.command()
def tag(
    name: str = typer.Option(None, help="標籤名稱"),
    color: str = typer.Option(None, help="顏色 (如 red, blue, green)"),
    delete: bool = typer.Option(False, "--delete", help="刪除指定標籤及其所有行程")
):
    """設定、更新或刪除標籤。刪除時會一併移除使用該標籤的所有行程。"""
    if not name:
        name = Prompt.ask("請輸入標籤名稱 [cyan](例如：工作、休閒)[/cyan]")

    tags = load_json(TAGS_FILE, {})

    # --- 刪除標籤分支 ---
    if delete:
        if name not in tags:
            console.print(f"[bold red]錯誤:[/bold red] 找不到標籤 '{name}'，無法刪除。")
            raise typer.Exit(code=1)

        events = load_json(EVENTS_FILE, [])
        affected = [e for e in events if e["tag_name"] == name]

        # 告知使用者影響範圍
        console.print(f"\n[bold yellow]⚠️  警告：[/bold yellow]刪除標籤 '[bold]{name}[/bold]' 將同時刪除以下 [bold red]{len(affected)}[/bold red] 筆行程：\n")
        if affected:
            for e in affected:
                console.print(f"  • [{e['id']}] {e['date']} — {e['description']}")
        else:
            console.print("  （此標籤目前沒有對應的行程）")

        console.print()
        if Confirm.ask(f"[bold red]確定要刪除標籤 '{name}' 及上列所有行程嗎？[/bold red]", default=False):
            # 同時更新 tags.json 與 events.json
            del tags[name]
            save_json(TAGS_FILE, tags)

            remaining_events = [e for e in events if e["tag_name"] != name]
            save_json(EVENTS_FILE, remaining_events)

            console.print(f"[bold green]✅ 標籤 '{name}' 與 {len(affected)} 筆行程已成功刪除。[/bold green]")
        else:
            console.print("[dim]操作已取消。[/dim]")
        return

    # --- 新增 / 更新標籤分支（原有邏輯）---
    if not color:
        color = Prompt.ask("請輸入標籤顏色 [cyan](如 red, blue, green, yellow)[/cyan]")

    tags[name] = color
    save_json(TAGS_FILE, tags)
    console.print(f"[bold green]✅ 成功:[/bold green] 標籤 '{name}' 已設定為 [{color}]{color}[/{color}]。")

@app.command(name="tags")
def show_tags():
    """顯示目前所有已設定的標籤與顏色"""
    tags = load_json(TAGS_FILE, {})
    
    if not tags:
        console.print("[yellow]目前沒有設定任何標籤。請使用 tag 指令來新增。[/yellow]")
        return
        
    table = Table(title="🏷️ 目前的標籤設定")
    table.add_column("標籤名稱", style="bold")
    table.add_column("對應顏色", style="italic")
    table.add_column("預覽效果")
    
    for t_name, t_color in tags.items():
        table.add_row(t_name, t_color, f"[{t_color}]██ {t_name}[/{t_color}]")
        
    console.print(table)

@app.command()
def add(
    date: str = typer.Option(None, help="行程日期 (YYYY-MM-DD 或 YYYY-MM-DD HH:MM)"),
    tag: str = typer.Option(None, help="標籤名稱"),
    desc: str = typer.Option(None, help="行程詳細內容")
):
    """新增一個行程項目 (支援互動式提示)"""
    # 防呆機制：如果使用者少打參數，用互動式對話補齊
    if not date:
        date = Prompt.ask("請輸入日期 [cyan](YYYY-MM-DD)[/cyan]")
    while not validate_date(date):
        console.print("[bold red]錯誤:[/bold red] 日期格式不符。")
        date = Prompt.ask("請重新輸入日期 [cyan](YYYY-MM-DD)[/cyan]")

    if not tag:
        tag = Prompt.ask("請輸入標籤 [cyan](例如：工作、生活)[/cyan]")
    if not desc:
        desc = Prompt.ask("請輸入行程內容")

    events = load_json(EVENTS_FILE, [])
    new_id = get_next_id(events)
    
    events.append({
        "id": new_id,
        "date": date,
        "tag_name": tag,
        "description": desc,
        "created_at": datetime.now().isoformat()
    })
    save_json(EVENTS_FILE, events)
    
    tags = load_json(TAGS_FILE, {})
    colored_tag = get_formatted_tag(tag, tags)
    console.print(f"\n[bold green]✅ 已新增行程:[/bold green] [{new_id}] {date} ({colored_tag}) - {desc}")


@app.command()
def list(
    month: str = typer.Option(None, help="篩選特定月份 (YYYY-MM)"),
    tag: str = typer.Option(None, help="只顯示特定標籤的行程")
):
    """列出行程表 (可依月份或標籤篩選)"""
    events = load_json(EVENTS_FILE, [])
    tags = load_json(TAGS_FILE, {})

    # 條件篩選
    if month:
        events = [e for e in events if e["date"].startswith(month)]
    if tag:
        events = [e for e in events if e["tag_name"] == tag]
    
    events.sort(key=lambda x: x["date"]) # 依日期排序

    if not events:
        console.print(Panel("[yellow]查無符合條件的行程紀錄。[/yellow]", title="提示", expand=False))
        return

    # 渲染表格
    title = "📅 個人行程表"
    if month: title += f" ({month})"
    if tag: title += f" - 標籤: {tag}"

    table = Table(title=title, show_lines=True)
    table.add_column("ID", justify="right", style="cyan", no_wrap=True)
    table.add_column("日期時間", style="white")
    table.add_column("標籤", style="bold")
    table.add_column("行程內容", style="white")

    for e in events:
        table.add_row(
            str(e["id"]), 
            e["date"], 
            get_formatted_tag(e["tag_name"], tags), 
            e["description"]
        )
    console.print(table)


@app.command()
def edit(id: int = typer.Option(None, help="要編輯的行程 ID")):
    """編輯現有的行程 (互動式修改)"""
    events = load_json(EVENTS_FILE, [])
    
    if not id:
        id = Prompt.ask("請輸入要編輯的行程 [cyan]ID[/cyan]", default="1")
        id = int(id)

    # 尋找目標行程
    target_idx = next((i for i, e in enumerate(events) if e["id"] == id), None)
    
    if target_idx is None:
        console.print(f"[bold red]錯誤:[/bold red] 找不到 ID 為 {id} 的行程。")
        raise typer.Exit(code=1)

    event = events[target_idx]
    console.print(f"\n✏️  [bold cyan]正在編輯 ID {id} 的行程... (直接按 Enter 可保留原值)[/bold cyan]")
    
    # 互動式要求輸入新值，並提供預設值
    new_date = Prompt.ask("日期", default=event["date"])
    while not validate_date(new_date):
        console.print("[bold red]日期格式錯誤，請重試。[/bold red]")
        new_date = Prompt.ask("日期", default=event["date"])
        
    new_tag = Prompt.ask("標籤", default=event["tag_name"])
    new_desc = Prompt.ask("內容", default=event["description"])

    # 更新資料
    events[target_idx].update({
        "date": new_date,
        "tag_name": new_tag,
        "description": new_desc
    })
    
    save_json(EVENTS_FILE, events)
    console.print("[bold green]✅ 行程更新成功！[/bold green]")


@app.command()
def search(keyword: str = typer.Argument(..., help="要搜尋的關鍵字")):
    """全文搜尋行程內容與標籤"""
    events = load_json(EVENTS_FILE, [])
    tags = load_json(TAGS_FILE, {})

    # 搜尋邏輯：比對描述或標籤中是否包含關鍵字 (忽略大小寫)
    results = [
        e for e in events 
        if keyword.lower() in e["description"].lower() or keyword.lower() in e["tag_name"].lower()
    ]

    if not results:
        console.print(f"[yellow]找不到包含 '{keyword}' 的行程。[/yellow]")
        return

    console.print(f"\n🔍 找到 [bold cyan]{len(results)}[/bold cyan] 筆與 '{keyword}' 相關的行程：\n")
    
    for e in results:
        formatted_tag = get_formatted_tag(e["tag_name"], tags)
        # 高亮顯示搜尋的關鍵字
        desc = Text(e["description"])
        desc.highlight_words([keyword], "black on yellow")
        
        console.print(f"[{e['id']}] {e['date']} | {formatted_tag} | ", desc)


@app.command()
def stats():
    """查看行事曆數據統計 (視覺化長條圖)"""
    events = load_json(EVENTS_FILE, [])
    tags = load_json(TAGS_FILE, {})

    if not events:
        console.print("[yellow]目前沒有任何行程可供統計。[/yellow]")
        return

    total_events = len(events)
    tag_counts = Counter(e["tag_name"] for e in events)
    
    # 計算未來與過去的行程
    now = datetime.now()
    upcoming = 0
    past = 0
    for e in events:
        # 簡單切分字串進行比較
        date_obj = datetime.strptime(e["date"].split(" ")[0], "%Y-%m-%d")
        if date_obj >= now:
            upcoming += 1
        else:
            past += 1

    # 渲染統計儀表板
    console.print(Panel(f"總行程數: [bold cyan]{total_events}[/bold cyan] | 待辦: [bold green]{upcoming}[/bold green] | 已過期: [dim]{past}[/dim]", title="📊 行事曆統計", expand=False))
    
    console.print("\n[bold]🏷️  標籤分佈比例：[/bold]")
    max_count = max(tag_counts.values())
    
    for tag_name, count in tag_counts.most_common():
        color = tags.get(tag_name, "white")
        # 計算長條圖長度 (最大為 30 個區塊)
        bar_length = int((count / max_count) * 30)
        bar = "█" * bar_length
        
        # 為了對齊，設定標籤名稱固定寬度
        padded_name = f"{tag_name:　<5}" # 使用全形空格對齊中文
        console.print(f"[{color}]{padded_name}[/{color}] | [{color}]{bar}[/{color}] {count} 筆 ({int(count/total_events*100)}%)")


@app.command()
def delete(id: int = typer.Option(None, help="要刪除的行程 ID")):
    """刪除指定 ID 的行程 (包含確認機制)"""
    events = load_json(EVENTS_FILE, [])
    
    if not id:
        id = Prompt.ask("請輸入要刪除的行程 [red]ID[/red]", default="1")
        id = int(id)

    event_to_delete = next((e for e in events if e["id"] == id), None)
    
    if not event_to_delete:
        console.print(f"[bold red]錯誤:[/bold red] 找不到 ID {id}。")
        raise typer.Exit(code=1)

    # 再次確認是否刪除
    console.print(f"準備刪除: [cyan]{event_to_delete['date']} - {event_to_delete['description']}[/cyan]")
    if Confirm.ask("[bold red]確定要刪除這筆行程嗎？[/bold red]"):
        events = [e for e in events if e["id"] != id]
        save_json(EVENTS_FILE, events)
        console.print("[bold green]✅ 刪除成功。[/bold green]")
    else:
        console.print("[dim]已取消刪除操作。[/dim]")


@app.command()
def clear():
    """清空所有行程資料 (危險操作)"""
    if Confirm.ask("[bold red]⚠️ 警告：這將會刪除所有的行程紀錄！確定要執行嗎？[/bold red]", default=False):
        save_json(EVENTS_FILE, [])
        console.print("[bold green]✅ 所有行程已清空。[/bold green]")
    else:
        console.print("[dim]操作已取消。[/dim]")


@app.command()
def export(
    output: str = typer.Option("events_export", help="輸出檔案名稱（不含副檔名）"),
    format: str = typer.Option("csv", help="輸出格式：csv 或 txt"),
    month: str = typer.Option(None, help="只匯出特定月份 (YYYY-MM)"),
    tag: str = typer.Option(None, help="只匯出特定標籤的行程")
):
    """將行程匯出為 CSV 或純文字格式"""
    import csv

    events = load_json(EVENTS_FILE, [])

    # 套用篩選條件（與 list 指令一致）
    if month:
        events = [e for e in events if e["date"].startswith(month)]
    if tag:
        events = [e for e in events if e["tag_name"] == tag]

    events.sort(key=lambda x: x["date"])

    if not events:
        console.print("[yellow]查無符合條件的行程可供匯出。[/yellow]")
        raise typer.Exit(code=0)

    if format == "csv":
        filepath = str(BASE_DIR / f"{output}.csv")
        fieldnames = ["id", "date", "tag_name", "description", "created_at"]
        with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for e in events:
                writer.writerow({k: e.get(k, "") for k in fieldnames})

    elif format == "txt":
        filepath = str(BASE_DIR / f"{output}.txt")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"行程匯出紀錄 — 共 {len(events)} 筆\n")
            f.write("=" * 40 + "\n")
            for e in events:
                f.write(f"[{e['id']}] {e['date']} | {e['tag_name']} | {e['description']}\n")

    else:
        console.print(f"[bold red]錯誤:[/bold red] 不支援的格式 '{format}'，請使用 csv 或 txt。")
        raise typer.Exit(code=2)

    console.print(f"[bold green]✅ 成功匯出 {len(events)} 筆行程至：[/bold green][cyan]{filepath}[/cyan]")

if __name__ == "__main__":
    app()