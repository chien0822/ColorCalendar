import json
import os
import csv
import pathlib
from datetime import datetime, timedelta
from collections import Counter

import typer
from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich.panel import Panel
from rich.text import Text

# 初始化 CLI 應用與 Rich 輸出終端
app = typer.Typer(help="個人彩色行事曆 (Color Calendar) CLI - v2.0", add_completion=False)
console = Console()

# --- 1. 路徑設定（固定指向 HW2/ 根目錄）---
BASE_DIR = pathlib.Path(__file__).parent.parent
EVENTS_FILE = str(BASE_DIR / "events.json")
TAGS_FILE = str(BASE_DIR / "tags.json")

# --- 2. 資料存取層 (Storage Layer) ---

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
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError as e:
        console.print(f"[bold red]錯誤:[/bold red] 無法寫入檔案：{e}")
        raise typer.Exit(code=1)

def get_next_id(events: list) -> int:
    """計算下一個可用的行程 ID"""
    if not events:
        return 1
    return max(e["id"] for e in events) + 1

# --- 3. 輔助與驗證層 (Validation & Utils) ---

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

def extract_month(date_str: str) -> str:
    """從日期字串中擷取 YYYY-MM，相容含時間的格式（如 2026-03-25 14:00）"""
    return date_str[:7]

# --- 4. 指令層 (Commands Layer) ---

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

        console.print(f"\n[bold yellow]⚠️  警告：[/bold yellow]刪除標籤 '[bold]{name}[/bold]' 將同時刪除以下 [bold red]{len(affected)}[/bold red] 筆行程：\n")
        if affected:
            for e in affected:
                console.print(f"  • [{e['id']}] {e['date']} — {e['description']}")
        else:
            console.print("  （此標籤目前沒有對應的行程）")

        console.print()
        if Confirm.ask(f"[bold red]確定要刪除標籤 '{name}' 及上列所有行程嗎？[/bold red]", default=False):
            del tags[name]
            save_json(TAGS_FILE, tags)
            remaining_events = [e for e in events if e["tag_name"] != name]
            save_json(EVENTS_FILE, remaining_events)
            console.print(f"[bold green]✅ 標籤 '{name}' 與 {len(affected)} 筆行程已成功刪除。[/bold green]")
        else:
            console.print("[dim]操作已取消。[/dim]")
        return

    # --- 新增 / 更新標籤分支 ---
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

    # 同一天已有行程時提示使用者
    same_day = [e for e in events if e["date"].startswith(date.split(" ")[0])]
    if same_day:
        console.print(f"[yellow]提示：{date.split(' ')[0]} 當天已有 {len(same_day)} 筆行程。[/yellow]")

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


@app.command(name="list")
def list_events(
    month: str = typer.Option(None, help="篩選特定月份 (YYYY-MM)"),
    tag: str = typer.Option(None, help="只顯示特定標籤的行程")
):
    """列出行程表 (可依月份或標籤篩選)"""
    events = load_json(EVENTS_FILE, [])
    tags = load_json(TAGS_FILE, {})

    if month:
        events = [e for e in events if e["date"].startswith(month)]
    if tag:
        events = [e for e in events if e["tag_name"] == tag]

    events.sort(key=lambda x: x["date"])

    if not events:
        console.print(Panel("[yellow]查無符合條件的行程紀錄。[/yellow]", title="提示", expand=False))
        return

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
        id = int(Prompt.ask("請輸入要編輯的行程 [cyan]ID[/cyan]", default="1"))

    target_idx = next((i for i, e in enumerate(events) if e["id"] == id), None)

    if target_idx is None:
        console.print(f"[bold red]Error: Event ID [{id}] not found.[/bold red]")
        raise typer.Exit(code=1)

    event = events[target_idx]
    console.print(f"\n✏️  [bold cyan]正在編輯 ID {id} 的行程... (直接按 Enter 可保留原值)[/bold cyan]")

    new_date = Prompt.ask("日期", default=event["date"])
    while not validate_date(new_date):
        console.print("[bold red]日期格式錯誤，請重試。[/bold red]")
        new_date = Prompt.ask("日期", default=event["date"])

    new_tag = Prompt.ask("標籤", default=event["tag_name"])
    new_desc = Prompt.ask("內容", default=event["description"])

    events[target_idx].update({
        "date": new_date,
        "tag_name": new_tag,
        "description": new_desc
    })

    save_json(EVENTS_FILE, events)
    console.print("[bold green]✅ 行程更新成功！[/bold green]")


@app.command()
def delete(id: int = typer.Option(None, help="要刪除的行程 ID")):
    """刪除指定 ID 的行程 (包含確認機制)"""
    events = load_json(EVENTS_FILE, [])

    if not id:
        id = int(Prompt.ask("請輸入要刪除的行程 [red]ID[/red]", default="1"))

    event_to_delete = next((e for e in events if e["id"] == id), None)

    if not event_to_delete:
        console.print(f"[bold red]Error: Event ID [{id}] not found.[/bold red]")
        raise typer.Exit(code=1)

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
    """將行程匯出為 CSV 或純文字格式（輸出至 HW2/ 根目錄）"""
    events = load_json(EVENTS_FILE, [])

    if month:
        events = [e for e in events if e["date"].startswith(month)]
    if tag:
        events = [e for e in events if e["tag_name"] == tag]

    events.sort(key=lambda x: x["date"])

    if not events:
        console.print("[yellow]Warning: No events found to export.[/yellow]")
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
        console.print(f"[bold red]Error: Unsupported format '{format}'. Use csv or txt.[/bold red]")
        raise typer.Exit(code=2)

    console.print(f"[bold green]✅ 成功匯出 {len(events)} 筆行程至：[/bold green][cyan]{filepath}[/cyan]")


# ==========================================
# v2.0 新增 / 修改功能
# ==========================================

@app.command()
def search(
    keyword: str = typer.Argument(..., help="要搜尋的關鍵字"),
    month: str = typer.Option(None, help="限制搜尋範圍至特定月份 (YYYY-MM)"),
    tag: str = typer.Option(None, help="限制搜尋範圍至特定標籤")
):
    """
    全文搜尋行程內容與標籤。

    v2.0 新增：可附加 --month 與 --tag 條件，單獨或組合使用。
    """
    events = load_json(EVENTS_FILE, [])
    tags = load_json(TAGS_FILE, {})

    # 先套用篩選條件，縮小搜尋範圍
    if month:
        events = [e for e in events if e["date"].startswith(month)]
    if tag:
        events = [e for e in events if e["tag_name"] == tag]

    # 再進行關鍵字比對
    results = [
        e for e in events
        if keyword.lower() in e["description"].lower() or keyword.lower() in e["tag_name"].lower()
    ]

    if not results:
        console.print(f"[yellow]找不到包含 '{keyword}' 的行程。[/yellow]")
        return

    filter_parts = []
    if month: filter_parts.append(f"月份：{month}")
    if tag: filter_parts.append(f"標籤：{tag}")
    filter_info = f" [dim]（條件：{' / '.join(filter_parts)}）[/dim]" if filter_parts else ""

    console.print(f"\n🔍 找到 [bold cyan]{len(results)}[/bold cyan] 筆與 '{keyword}' 相關的行程{filter_info}：\n")

    for e in results:
        formatted_tag = get_formatted_tag(e["tag_name"], tags)
        desc = Text(e["description"])
        desc.highlight_words([keyword], "black on yellow")
        console.print(f"[{e['id']}] {e['date']} | {formatted_tag} | ", desc)


@app.command(name="import")
def import_csv(
    file: str = typer.Option(None, help="要匯入的 CSV 檔案路徑"),
    template: bool = typer.Option(False, "--template", help="產生空白 CSV 範本至 HW2/ 根目錄")
):
    """
    從 CSV 檔案匯入行程（v2.0 新增）。

    使用 --template 可產生空白範本，填寫後再以 --file 匯入。
    匯入前會顯示預覽摘要，ID 衝突時自動重新指派，格式錯誤的列會被跳過並回報原因。
    """
    # --- 產生空白範本 ---
    if template:
        template_path = str(BASE_DIR / "events_template.csv")
        fieldnames = ["id", "date", "tag_name", "description", "created_at"]
        with open(template_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
        console.print(f"[bold green]✅ 空白範本已產生：[/bold green][cyan]{template_path}[/cyan]")
        console.print("[dim]請依欄位格式填寫後，使用 import --file <路徑> 匯入。[/dim]")
        console.print("[dim]日期格式：YYYY-MM-DD 或 YYYY-MM-DD HH:MM[/dim]")
        return

    # --- 匯入 CSV ---
    if not file:
        file = Prompt.ask("請輸入要匯入的 CSV 檔案路徑")

    if not os.path.exists(file):
        console.print(f"[bold red]錯誤:[/bold red] 找不到檔案 '{file}'。")
        raise typer.Exit(code=1)

    valid_rows = []
    skipped = []
    required_fields = {"date", "tag_name", "description"}

    try:
        with open(file, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):  # row 1 為標題列
                missing = required_fields - set(row.keys())
                if missing:
                    skipped.append((row_num, f"缺少欄位：{', '.join(missing)}"))
                    continue

                date_val = row.get("date", "").strip()
                if not validate_date(date_val):
                    skipped.append((row_num, f"日期格式錯誤：'{date_val}'（應為 YYYY-MM-DD）"))
                    continue

                if not row.get("description", "").strip():
                    skipped.append((row_num, "行程內容（description）不可為空"))
                    continue

                if not row.get("tag_name", "").strip():
                    skipped.append((row_num, "標籤（tag_name）不可為空"))
                    continue

                valid_rows.append(row)

    except Exception as e:
        console.print(f"[bold red]錯誤:[/bold red] 讀取 CSV 時發生錯誤：{e}")
        raise typer.Exit(code=1)

    # --- 匯入前預覽 ---
    console.print(f"\n📋 [bold]匯入預覽：[/bold]")
    console.print(f"  將匯入：[bold green]{len(valid_rows)}[/bold green] 筆")
    console.print(f"  將跳過：[bold red]{len(skipped)}[/bold red] 筆")

    if skipped:
        console.print("\n[bold yellow]⚠️  以下資料將被跳過：[/bold yellow]")
        for row_num, reason in skipped:
            console.print(f"  第 {row_num} 行 — {reason}")

    if not valid_rows:
        console.print("\n[yellow]沒有可匯入的合法資料，操作終止。[/yellow]")
        raise typer.Exit(code=0)

    console.print()
    if not Confirm.ask("確定要執行匯入嗎？", default=True):
        console.print("[dim]操作已取消。[/dim]")
        return

    # --- 寫入資料，自動處理 ID 衝突 ---
    events = load_json(EVENTS_FILE, [])
    existing_ids = {e["id"] for e in events}
    imported_count = 0

    for row in valid_rows:
        # 嘗試取得 CSV 中的 ID，若沒有或格式錯誤則視為 0
        try:
            row_id = int(row.get("id", 0))
        except ValueError:
            row_id = 0

        # 【關鍵邏輯】：如果 CSV 的 ID 已經存在，或者根本沒有給 ID，才重新指派
        if row_id in existing_ids or row_id <= 0:
            row_id = get_next_id(events)

        existing_ids.add(row_id)

        events.append({
            "id": row_id,
            "date": row["date"].strip(),
            "tag_name": row["tag_name"].strip(),
            "description": row["description"].strip(),
            "created_at": datetime.now().isoformat()
        })
        imported_count += 1

    save_json(EVENTS_FILE, events)
    console.print(f"\n[bold green]✅ 成功匯入 {imported_count} 筆行程。[/bold green]")
    if skipped:
        console.print(f"[dim]已跳過 {len(skipped)} 筆無效資料（詳見上方說明）。[/dim]")


@app.command()
def duplicate(
    id: int = typer.Option(None, help="要作為範本的行程 ID")
):
    """
    以指定行程為範本，建立週期性重複行程（v2.0 新增）。

    互動流程：選定來源行程 → 設定重複間隔與日期範圍 → 確認後批次建立。
    """
    events = load_json(EVENTS_FILE, [])
    tags = load_json(TAGS_FILE, {})

    if not id:
        id = int(Prompt.ask("請輸入要複製的行程 [cyan]ID[/cyan]"))

    source = next((e for e in events if e["id"] == id), None)
    if not source:
        console.print(f"[bold red]Error: Event ID [{id}] not found.[/bold red]")
        raise typer.Exit(code=1)

    # 顯示來源行程
    formatted_tag = get_formatted_tag(source["tag_name"], tags)
    console.print(f"\n📋 [bold]來源行程：[/bold]")
    console.print(f"  ID {source['id']} | {source['date']} | {formatted_tag} | {source['description']}\n")

    # 取得重複間隔
    while True:
        interval_str = Prompt.ask("每幾天重複一次 [cyan](每週輸入 7)[/cyan]")
        try:
            interval = int(interval_str)
            if interval <= 0:
                raise ValueError
            break
        except ValueError:
            console.print("[bold red]請輸入正整數。[/bold red]")

    # 取得起始日期
    start_str = Prompt.ask("從何日開始重複 [cyan](YYYY-MM-DD)[/cyan]")
    while not validate_date(start_str):
        console.print("[bold red]日期格式錯誤，請重試。[/bold red]")
        start_str = Prompt.ask("從何日開始重複 [cyan](YYYY-MM-DD)[/cyan]")

    # 取得結束日期
    end_str = Prompt.ask("重複行程至哪天 [cyan](YYYY-MM-DD)[/cyan]")
    while not validate_date(end_str):
        console.print("[bold red]日期格式錯誤，請重試。[/bold red]")
        end_str = Prompt.ask("重複行程至哪天 [cyan](YYYY-MM-DD)[/cyan]")

    start_date = datetime.strptime(start_str.split(" ")[0], "%Y-%m-%d")
    end_date = datetime.strptime(end_str.split(" ")[0], "%Y-%m-%d")

    if start_date > end_date:
        console.print("[bold red]錯誤：開始日期不可晚於結束日期。[/bold red]")
        raise typer.Exit(code=1)

    # 計算所有重複日期
    dates = []
    current = start_date
    while current <= end_date:
        dates.append(current.strftime("%Y-%m-%d"))
        current += timedelta(days=interval)

    if not dates:
        console.print("[yellow]計算後無符合條件的重複日期，操作終止。[/yellow]")
        raise typer.Exit(code=0)

    # 讓使用者選擇是否修改標籤與內容（直接按 Enter 保留原值）
    console.print(f"\n✏️  [bold cyan]以下欄位直接按 Enter 可保留來源行程的原值：[/bold cyan]")
    new_tag = Prompt.ask("標籤", default=source["tag_name"])
    new_desc = Prompt.ask("內容", default=source["description"])

    # 預覽
    dates_preview = ", ".join(dates)
    console.print(f"\n將建立 [bold cyan]{len(dates)}[/bold cyan] 筆重複行程：")
    console.print(f"  日期：{dates_preview}")
    console.print(f"  標籤：{new_tag}  |  內容：{new_desc}\n")

    if not Confirm.ask("確定要執行嗎？", default=True):
        console.print("[dim]操作已取消。[/dim]")
        return

    # 批次新增行程
    for d in dates:
        new_id = get_next_id(events)
        events.append({
            "id": new_id,
            "date": d,
            "tag_name": new_tag,
            "description": new_desc,
            "created_at": datetime.now().isoformat()
        })

    save_json(EVENTS_FILE, events)
    console.print(f"\n[bold green]✅ 已於 {dates_preview} 建立 {len(dates)} 筆重複行程。[/bold green]")


@app.command()
def stats():
    """
    查看行事曆數據統計。

    v2.0 新增：於標籤統計下方新增「月份行程熱度」視覺化區塊。
    """
    events = load_json(EVENTS_FILE, [])
    tags = load_json(TAGS_FILE, {})

    if not events:
        console.print("[yellow]目前沒有任何行程可供統計。[/yellow]")
        return

    total_events = len(events)
    tag_counts = Counter(e["tag_name"] for e in events)

    now = datetime.now()
    upcoming = 0
    past = 0
    for e in events:
        date_obj = datetime.strptime(e["date"].split(" ")[0], "%Y-%m-%d")
        if date_obj >= now:
            upcoming += 1
        else:
            past += 1

    console.print(Panel(
        f"總行程數: [bold cyan]{total_events}[/bold cyan] | 待辦: [bold green]{upcoming}[/bold green] | 已過期: [dim]{past}[/dim]",
        title="📊 行事曆統計", expand=False
    ))

    # --- 標籤分佈（與 v1 相同，不動）---
    console.print("\n[bold]🏷️  標籤分佈比例：[/bold]")
    max_tag_count = max(tag_counts.values())

    for tag_name, count in tag_counts.most_common():
        color = tags.get(tag_name, "white")
        bar_length = int((count / max_tag_count) * 30)
        bar = "█" * bar_length
        padded_name = f"{tag_name:　<5}"
        console.print(f"[{color}]{padded_name}[/{color}] | [{color}]{bar}[/{color}] {count} 筆 ({int(count/total_events*100)}%)")

    # --- 月份熱度分析（v2.0 新增）---
    console.print("\n[bold]📅  月份行程熱度：[/bold]")

    month_counts = Counter(extract_month(e["date"]) for e in events)
    max_month_count = max(month_counts.values())

    for month_key in sorted(month_counts.keys()):
        count = month_counts[month_key]
        bar_length = int((count / max_month_count) * 30)
        bar = "█" * bar_length
        pct = int(count / total_events * 100)
        console.print(f"[cyan]{month_key}[/cyan] | [cyan]{bar}[/cyan] {count} 筆 ({pct}%)")


if __name__ == "__main__":
    app()
