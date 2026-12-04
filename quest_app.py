#!/usr/bin/env python3
"""
Quest App Clone - Local Ubuntu Task Manager

Converts Obsidian markdown TODOs into a Quest-like daily planning system.
Features:
- Import Obsidian vault TODOs
- Quest alignment (color-coded tasks)
- Drag-and-drop daily scheduling
- Time tracking
- Done list
- Weekly review

Usage: python quest_app.py /path/to/obsidian/vault
"""

import os
import re
import json
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from collections import defaultdict

# Try to import GUI libraries, fallback to terminal if not available
try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    GUI_AVAILABLE = True
except ImportError:
    GUI_AVAILABLE = False


@dataclass
class Task:
    """Represents a single task/TO-DO"""
    text: str
    filepath: str
    line_number: int
    quest: str = "Uncategorized"
    completed: bool = False
    time_spent: float = 0.0  # minutes
    due_date: Optional[str] = None
    priority: str = "medium"  # low, medium, high

    def to_dict(self):
        return {
            "text": self.text,
            "filepath": self.filepath,
            "line_number": self.line_number,
            "quest": self.quest,
            "completed": self.completed,
            "time_spent": self.time_spent,
            "due_date": self.due_date,
            "priority": self.priority
        }


@dataclass
class Quest:
    """Represents a Quest/Goal"""
    name: str
    description: str = ""
    tasks: List[Task] = field(default_factory=list)
    hours_target: float = 0.0
    hours_logged: float = 0.0

    def progress(self) -> float:
        return (self.hours_logged / self.hours_target * 100) if self.hours_target > 0 else 0


class QuestApp:
    def __init__(self, vault_path: str = None):
        self.vault_path = Path(vault_path) if vault_path else Path.home() / "Documents" / "obsidian-vault"
        self.tasks: List[Task] = []
        self.quests: Dict[str, Quest] = {}
        self.daily_plans: Dict[str, List[Task]] = defaultdict(list)
        self.time_log: Dict[str, List[Dict]] = defaultdict(list)
        self.done_tasks: List[Dict] = []  # Track completed tasks

    def scan_vault(self):
        """Scan all markdown files for TODOs"""
        # Fixed regex: matches - [ ] or - [x] or - [X] 
        # Format: - [ ] Task text - Quest hint (optional)
        # Note: No MULTILINE flag - match line by line to prevent cross-line matching
        todo_pattern = re.compile(r'^-\s+\[([xX ])\]\s+(\S.*?)(?:\s*-\s*(.+))?$')

        for root, dirs, files in os.walk(self.vault_path):
            # Skip hidden dirs and .git
            dirs[:] = [d for d in dirs if not d.startswith('.') and d != '.git']

            for file in files:
                if not file.endswith('.md'):
                    continue

                filepath = Path(root) / file
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        lines = f.readlines()

                    for i, line in enumerate(lines, 1):
                        match = todo_pattern.match(line.strip())
                        if match:
                            completed, text, quest_hint = match.groups()
                            task = Task(
                                text=text.strip(),
                                filepath=str(filepath),
                                line_number=i,
                                completed=bool(completed.lower() == 'x'),
                                quest=quest_hint.strip() if quest_hint else "Uncategorized"
                            )
                            self.tasks.append(task)
                except Exception as e:
                    print(f"Error reading {filepath}: {e}")

        print(f"Scanned {len(self.tasks)} tasks from vault")

    def detect_quests(self):
        """Auto-detect Quests from existing quest files or task grouping"""
        for task in self.tasks:
            # Check if task mentions a quest
            if any(keyword in task.text.lower() for keyword in ['revenue', 'launch', 'hiring', 'project', 'goal']):
                task.quest = task.text.split('-')[0].strip() if '-' in task.text else "Main Quest"

        # Create Quest objects
        for task in self.tasks:
            if task.quest not in self.quests:
                self.quests[task.quest] = Quest(name=task.quest)
            self.quests[task.quest].tasks.append(task)

    def generate_daily_plan(self, date: str = None, primary_task: Task = None):
        """Generate a daily plan for the given date"""
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")

        # Reset daily plan
        self.daily_plans[date] = []

        # Get upcoming tasks (not completed)
        upcoming = [t for t in self.tasks if not t.completed]

        # Sort by priority and time spent (ascending)
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        upcoming.sort(key=lambda t: (priority_order.get(t.priority, 1), t.time_spent))

        # Assign up to 5 tasks to the day
        for task in upcoming[:5]:
            task.quest = task.quest  # Ensure quest assignment
            self.daily_plans[date].append(task)

        # Set primary task if provided
        if primary_task and primary_task in self.daily_plans[date]:
            # Move to top
            self.daily_plans[date].remove(primary_task)
            self.daily_plans[date].insert(0, primary_task)

    def log_time(self, date: str, task_index: int, minutes: float):
        """Log time spent on a task"""
        if date not in self.daily_plans:
            self.generate_daily_plan(date)

        if 0 <= task_index < len(self.daily_plans[date]):
            task = self.daily_plans[date][task_index]
            task.time_spent += minutes

            self.time_log[date].append({
                "task": task.text[:50],
                "minutes": minutes,
                "timestamp": datetime.now().isoformat()
            })

            # Update Quest hours
            if task.quest in self.quests:
                self.quests[task.quest].hours_logged += minutes / 60

    def mark_complete(self, date: str, task_index: int):
        """Mark a task as complete"""
        if date in self.daily_plans and 0 <= task_index < len(self.daily_plans[date]):
            task = self.daily_plans[date][task_index]
            task.completed = True

            # Add to done list
            done_entry = {
                "date": date,
                "task": task.text,
                "quest": task.quest,
                "time_spent": task.time_spent
            }
            self.done_tasks.append(done_entry)

    def get_quest_progress(self):
        """Return quest progress summary"""
        return {name: q.progress() for name, q in self.quests.items()}

    def generate_output_files(self, output_dir: str = "./quest_output"):
        """Generate structured output files"""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)

        # Generate quests directory
        quests_dir = output_path / "quests"
        quests_dir.mkdir(exist_ok=True)

        for quest_name, quest in self.quests.items():
            safe_name = quest_name.lower().replace(' ', '_').replace('/', '_')
            quest_file = quests_dir / f"{safe_name}.md"
            content = f"""# Quest: {quest.name}

**Description:** {quest.description}

## Hours
- Target: {quest.hours_target}h
- Logged: {quest.hours_logged:.1f}h
- Progress: {quest.progress():.1f}%

## Tasks
"""
            for task in quest.tasks:
                status = "✅" if task.completed else "○"
                content += f"- {status} {task.text}\n"

            with open(quest_file, 'w', encoding='utf-8') as f:
                f.write(content)

        # Generate daily plans
        daily_dir = output_path / "daily"
        daily_dir.mkdir(exist_ok=True)

        for date, tasks in self.daily_plans.items():
            daily_file = daily_dir / f"{date}.md"
            primary = tasks[0] if tasks else None

            if primary is None:
                content = f"""# Daily Plan: {date} ({datetime.strptime(date, '%Y-%m-%d').strftime('%A')})

## 🎯 PRIMARY TASK (Single Task Focus)
> No tasks scheduled for this day.

## Other Tasks Today
None scheduled.

---
## Weekly Review (Sundays)
- [ ] All completed tasks review
- [ ] Time tracking verification  
- [ ] Quest progress analysis

## Time Log

| Time | Quest | Task | Duration |
|------|-------|------|----------|
"""
            else:
                content = f"""# Daily Plan: {date} ({datetime.strptime(date, '%Y-%m-%d').strftime('%A')})

## 🎯 PRIMARY TASK (Single Task Focus)
> **Quest:** [[{primary.quest}]] 
> **Time Budget:** 2h (Input Goal)
> 
> **{primary.text}**
> ⏰ Status: [ ]

## Other Tasks Today
"""
                for i, task in enumerate(tasks[1:], 1):
                    content += f"- [ ] {task.text} (Quest: {task.quest})\n"

                content += """---
## Weekly Review (Sundays)
- [ ] All completed tasks review
- [ ] Time tracking verification  
- [ ] Quest progress analysis

## Time Log

| Time | Quest | Task | Duration |
|------|-------|------|----------|
"""

            with open(daily_file, 'w', encoding='utf-8') as f:
                f.write(content)

        # Generate time log
        time_log_file = output_path / "time-log.json"
        with open(time_log_file, 'w', encoding='utf-8') as f:
            json.dump(dict(self.time_log), f, indent=2)

        # Generate done list
        if self.done_tasks:
            done_file = output_path / "done.md"
            done_content = "# Done Tasks\n\n"
            for entry in sorted(self.done_tasks, key=lambda x: x["date"], reverse=True):
                done_content += f"- [x] {entry['task']} (Quest: {entry['quest']}, {entry['time_spent']}min) -- {entry['date']}\n"
            with open(done_file, 'w', encoding='utf-8') as f:
                f.write(done_content)

        print(f"Generated output in {output_path}")
        return str(output_path)


class QuestGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Quest App - Obsidian Task Manager")
        self.app = QuestApp()

        # Main frame
        main_frame = ttk.Frame(root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Scan button
        ttk.Button(main_frame, text="📂 Öffne Obsidian Vault", 
                   command=self.open_vault).grid(row=0, column=0, pady=5)

        # Generate button
        ttk.Button(main_frame, text="🚀 Quest System erstellen", 
                   command=self.generate_quests).grid(row=0, column=1, pady=5)

        # Tasks list
        self.tasks_list = tk.Listbox(main_frame, height=15, width=60)
        self.tasks_list.grid(row=1, column=0, columnspan=2, pady=10)

        # Daily plan
        ttk.Label(main_frame, text="📅 Tagesplan").grid(row=2, column=0, sticky=tk.W)
        self.daily_text = tk.Text(main_frame, height=10, width=60)
        self.daily_text.grid(row=3, column=0, columnspan=2, pady=5)

        # Time tracking
        ttk.Label(main_frame, text="⏱️ Zeit tracken (Minuten):").grid(row=4, column=0, sticky=tk.W)
        self.time_entry = ttk.Entry(main_frame, width=10)
        self.time_entry.grid(row=4, column=1, sticky=tk.W)
        ttk.Button(main_frame, text="Speichern", command=self.save_time).grid(row=4, column=2, padx=5)

    def open_vault(self):
        path = filedialog.askdirectory(title="Wähle deinen Obsidian Vault")
        if path:
            self.app.vault_path = Path(path)
            self.app.scan_vault()
            self.refresh_tasks()

    def refresh_tasks(self):
        self.tasks_list.delete(0, tk.END)
        for i, task in enumerate(self.app.tasks[:50]):  # Show first 50
            status = "✓" if task.completed else "○"
            self.tasks_list.insert(tk.END, f"{status} {task.text[:60]}")

    def generate_quests(self):
        self.app.detect_quests()
        self.app.generate_daily_plan()  # Generate plan before output
        output = self.app.generate_output_files()
        messagebox.showinfo("Erfolg", f"Quest System erstellt in:\n{output}")

    def save_time(self):
        try:
            minutes = int(self.time_entry.get())
            # Track time for selected task
            selected = self.tasks_list.curselection()
            if selected and self.app.tasks:
                task_idx = selected[0]
                if task_idx < len(self.app.tasks):
                    today = datetime.now().strftime("%Y-%m-%d")
                    self.app.log_time(today, task_idx, minutes)
            self.time_entry.delete(0, tk.END)
        except ValueError:
            messagebox.showerror("Fehler", "Bitte gültige Zeit eintragen")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Quest App - Obsidian Task Manager")
    parser.add_argument("vault_path", nargs="?", help="Path to Obsidian vault")
    args = parser.parse_args()

    if GUI_AVAILABLE:
        root = tk.Tk()
        app = QuestGUI(root)
        if args.vault_path:
            app.app.vault_path = Path(args.vault_path)
            app.app.scan_vault()
            app.refresh_tasks()
        root.mainloop()
    else:
        print("Tkinter nicht verfügbar, verwende Terminal-Modus:")
        print("python quest_app.py /path/to/vault")
        if args.vault_path:
            app = QuestApp(args.vault_path)
            app.scan_vault()
            app.detect_quests()
            app.generate_daily_plan()  # Generate plan before output
            output = app.generate_output_files()
            print(f"\nAusgabe erstellt: {output}")


if __name__ == "__main__":
    main()