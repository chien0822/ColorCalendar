import json
import os
from datetime import datetime
import typer
from rich.console import Console
from rich.table import Table

# 初始化 CLI 應用與 Rich 輸出終端
app = typer.Typer(help="個人彩色行事曆 (Color Calendar) CLI")
console = Console()

# --- 1. 資料存取層 (Storage Layer) ---
EVENTS_FILE = "events.json"
TAGS_FILE = "tags.json"

def load_json(filepath: str, default_data: list | dict):
    if not os.path.exists(filepath):
        return default_data
    with open(filepath, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return default_data

def save_json(filepath: str, data):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# --- 2. 邏輯層 (Business Logic) ---
def validate_date(date_str: str, format_str: str = "%Y-%m-%d"):
    try:
        datetime.strptime(date_str, format_str)
        return True
    except ValueError:
        return False

@app.command()
def tag(name: str = typer.Option(..., help="標籤名稱，例如：工作、考試"), 
        color: str = typer.Option(..., help="顏色，例如：red, blue, green, yellow")):
    """設定或更新標籤的代表顏色"""
    tags = load_json(TAGS_FILE, {})
    tags[name] = color
    save_json(TAGS_FILE, tags)
    console.print(f"[bold green]Success:[/bold green] Tag '{name}' set to color {color}.")

@app.command()
def add(date: str = typer.Option(..., help="行程日期 (YYYY-MM-DD)"),
        tag: str = typer.Option(..., help="標籤名稱"),
        desc: str = typer.Option(..., help="行程詳細內容")):
    """新增一個行程項目"""
    if not validate_date(date):
        console.print("[bold red]Error:[/bold red] Invalid date format. Use YYYY-MM-DD.")
        raise typer.Exit(code=1)

    events = load_json(EVENTS_FILE, [])
    
    # 產生自動遞增的 ID
    new_id = 1 if not events else max(e["id"] for e in events) + 1
    
    new_event = {
        "id": new_id,
        "date": date,
        "tag_name": tag,
        "description": desc,
        "created_at": datetime.now().isoformat()
    }
    events.append(new_event)
    save_json(EVENTS_FILE, events)
    
    console.print(f"[bold green]Added Event:[/bold green] [{new_id}] {date} ({tag}) {desc}")

@app.command()
def delete(id: int = typer.Option(..., help="要刪除的行程 ID")):
    """刪除指定 ID 的行程"""
    events = load_json(EVENTS_FILE, [])
    
    original_length = len(events)
    events = [e for e in events if e["id"] != id]
    
    if len(events) == original_length:
        console.print(f"[bold red]Error:[/bold red] Event ID {id} not found.")
        raise typer.Exit(code=1)
        
    save_json(EVENTS_FILE, events)
    console.print(f"[bold green]Success:[/bold green] Event ID {id} has been deleted.")

# --- 3. 介面渲染層 (Display Layer) ---
@app.command()
def list(month: str = typer.Option(None, help="篩選特定月份 (YYYY-MM)，未提供則顯示全部")):
    """列出行程表"""
    if month and not validate_date(month, "%Y-%m"):
        console.print("[bold red]Error:[/bold red] Invalid month format. Use YYYY-MM.")
        raise typer.Exit(code=1)

    events = load_json(EVENTS_FILE, [])
    tags = load_json(TAGS_FILE, {})

    # 若有指定月份則進行過濾，並按照日期排序
    if month:
        events = [e for e in events if e["date"].startswith(month)]
    
    events.sort(key=lambda x: x["date"])

    if not events:
        console.print("[yellow]No events found.[/yellow]")
        return

    # 建立 Rich 表格
    table = Table(title="個人行事曆" if not month else f"📅 {month} 行程")
    table.add_column("ID", justify="right", style="cyan", no_wrap=True)
    table.add_column("日期", style="white")
    table.add_column("標籤", style="bold")
    table.add_column("內容", style="white")

    for e in events:
        tag_name = e["tag_name"]
        # 從 tags.json 找顏色，如果沒設定就用預設的 white
        color = tags.get(tag_name, "white")
        # 使用 Rich 的顏色標籤格式 [color]text[/color]
        formatted_tag = f"[{color}]{tag_name}[/{color}]"
        
        table.add_row(
            str(e["id"]), 
            e["date"], 
            formatted_tag, 
            e["description"]
        )

    console.print(table)

if __name__ == "__main__":
    app()
