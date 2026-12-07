"""Quest App core: Vault parsing, task state, write-back to Obsidian."""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import date, datetime, timedelta
from pathlib import Path

TASK_RE = re.compile(r"^(\s*)-\s+\[([ xX])\]\s+(\S.*)$")
QUEST_TAG_RE = re.compile(r"\s+#quest/([A-Za-z0-9_-]+)")

SKIP_DIRS = {".git", ".obsidian", ".trash", ".stfolder"}
DEFAULT_SKIP = ("Templates",)

PALETTE = ["#e8465f", "#3b82f6", "#f59e0b", "#10b981", "#a855f7", "#06b6d4", "#f97316"]


def task_id(rel_path: str, raw: str, seen: dict) -> str:
    """Stable id from file + task text (duplicates get a counter suffix)."""
    base = hashlib.sha1(f"{rel_path}|{raw}".encode("utf-8")).hexdigest()[:10]
    n = seen.get(base, 0)
    seen[base] = n + 1
    return base if n == 0 else f"{base}-{n}"


class Vault:
    def __init__(self, root, extra_skip=DEFAULT_SKIP):
        self.root = Path(root).expanduser().resolve()
        self.skip = SKIP_DIRS | set(extra_skip)

    def _files(self):
        for dirpath, dirnames, filenames in os.walk(self.root):
            dirnames[:] = sorted(
                d for d in dirnames if d not in self.skip and not d.startswith(".")
            )
            for fn in sorted(filenames):
                if fn.lower().endswith(".md"):
                    yield Path(dirpath) / fn

    def scan(self):
        """Return every checkbox line in the vault with a stable id."""
        tasks, seen = [], {}
        for path in self._files():
            rel = str(path.relative_to(self.root))
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError):
                continue
            for i, line in enumerate(lines, 1):
                m = TASK_RE.match(line)
                if not m:
                    continue
                raw = m.group(3).strip()
                if not raw:
                    continue
                tag = QUEST_TAG_RE.search(raw)
                tasks.append(
                    {
                        "id": task_id(rel, raw, seen),
                        "text": QUEST_TAG_RE.sub("", raw).strip(),
                        "raw": raw,
                        "file": rel,
                        "line": i,
                        "done": m.group(2).lower() == "x",
                        "quest_tag": tag.group(1) if tag else None,
                    }
                )
        return tasks

    def set_done(self, rel_file: str, line_no: int, raw: str, done: bool) -> bool:
        """Flip a checkbox in place. Returns True when the file was rewritten."""
        path = self.root / rel_file
        if not path.is_file():
            return False
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        mark = "x" if done else " "

        def flip(idx):
            body = lines[idx].rstrip("\r\n")
            m = TASK_RE.match(body)
            if not m or m.group(3).strip() != raw:
                return False
            ending = lines[idx][len(body):]
            lines[idx] = f"{m.group(1)}- [{mark}] {m.group(3)}{ending}"
            return True

        candidates = []
        if 0 < line_no <= len(lines):
            candidates.append(line_no - 1)
        candidates.extend(i for i in range(len(lines)) if i != line_no - 1)

        for idx in candidates:
            if flip(idx):
                path.write_text("".join(lines), encoding="utf-8")
                return True
        return False


class Store:
    """Persistent per-task state: day, quest, order, seconds, notes."""

    def __init__(self, path):
        self.path = Path(path).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data = {"tasks": {}, "quests": [], "log": []}
        if self.path.is_file():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                for key in ("tasks", "quests", "log"):
                    if key in loaded:
                        self.data[key] = loaded[key]
            except (OSError, json.JSONDecodeError):
                pass

    def save(self):
        self.path.write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    # --- quests -------------------------------------------------------
    def quests(self):
        return self.data["quests"]

    def ensure_quest(self, name):
        for q in self.data["quests"]:
            if q["name"].lower() == name.lower():
                return q
        quest = {
            "name": name,
            "color": PALETTE[len(self.data["quests"]) % len(PALETTE)],
            "target_hours": 0,
        }
        self.data["quests"].append(quest)
        return quest

    def update_quest(self, name, **fields):
        quest = self.ensure_quest(name)
        for key in ("color", "target_hours"):
            if key in fields and fields[key] is not None:
                quest[key] = fields[key]
        self.save()
        return quest

    # --- tasks --------------------------------------------------------
    def entry(self, task_id_):
        return self.data["tasks"].setdefault(
            task_id_,
            {"day": None, "quest": None, "order": 0.0, "seconds": 0, "notes": ""},
        )

    def merged(self):
        """Vault tasks enriched with stored state."""
        vault_tasks = self.vault.scan()
        seen = set()
        for t in vault_tasks:
            tag = t["quest_tag"]
            if tag and tag.lower() not in seen:
                seen.add(tag.lower())
                self.ensure_quest(tag)

        out, next_order = [], {}
        for t in vault_tasks:
            st = self.data["tasks"].get(t["id"], {})
            quest = st.get("quest") or t["quest_tag"] or None
            if quest and not any(q["name"].lower() == quest.lower() for q in self.quests()):
                self.ensure_quest(quest)
            day = st.get("day")
            order = st.get("order")
            if order is None:
                # deterministic append order inside its bucket
                bucket = day or "backlog"
                next_order.setdefault(bucket, 0.0)
                next_order[bucket] += 1.0
                order = next_order[bucket]
            out.append(
                {
                    **t,
                    "day": day,
                    "quest": quest,
                    "order": order,
                    "seconds": int(st.get("seconds", 0)),
                    "notes": st.get("notes", ""),
                }
            )
        out.sort(key=lambda x: (x["day"] or "~", x["order"]))
        return out


class App:
    def __init__(self, vault_path, data_path):
        self.vault = Vault(vault_path)
        self.store = Store(data_path)
        self.store.vault = self.vault
        self.store.save()

    # --- queries ------------------------------------------------------
    def snapshot(self):
        tasks = self.store.merged()
        self.store.save()
        today = date.today()
        days = {today.isoformat(), (today + timedelta(days=1)).isoformat()}
        days |= {t["day"] for t in tasks if t["day"]}
        columns = [{"day": None, "label": "Backlog"}] + [
            {"day": d, "label": day_label(d)} for d in sorted(days)
        ]
        return {
            "tasks": tasks,
            "quests": self.store.quests(),
            "columns": columns,
            "today": today.isoformat(),
            "stats": self.week_stats(),
        }

    def week_stats(self):
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        per_quest, per_day = {}, {}
        for t in self.store.merged():
            if not t["seconds"]:
                continue
            key = t["quest"] or "Ohne Quest"
            per_quest[key] = per_quest.get(key, 0) + t["seconds"]
            if t["day"]:
                per_day[t["day"]] = per_day.get(t["day"], 0) + t["seconds"]
        return {
            "week_start": monday.isoformat(),
            "per_quest": per_quest,
            "per_day": per_day,
            "total": sum(per_quest.values()),
        }

    def day_tasks(self, day):
        return [t for t in self.store.merged() if t["day"] == day and not t["done"]]

    def focus_task(self):
        today = date.today().isoformat()
        candidates = self.day_tasks(today)
        return candidates[0] if candidates else None

    # --- mutations ----------------------------------------------------
    def toggle(self, tid, done=None):
        task = next((t for t in self.store.merged() if t["id"] == tid), None)
        if task is None:
            raise KeyError(tid)
        target = (not task["done"]) if done is None else bool(done)
        if not self.vault.set_done(task["file"], task["line"], task["raw"], target):
            raise RuntimeError(f"Task not found in {task['file']}")
        return target

    def move(self, tid, day, before=None):
        st = self.store.entry(tid)
        st["day"] = day
        siblings = [
            (t["id"], t["order"])
            for t in self.store.merged()
            if t["day"] == day and t["id"] != tid
        ]
        siblings.sort(key=lambda x: x[1])
        if before:
            idx = next((i for i, (q, _) in enumerate(siblings) if q == before), None)
        else:
            idx = None
        if idx is None:
            st["order"] = (siblings[-1][1] + 1.0) if siblings else 1.0
        elif idx == 0:
            st["order"] = siblings[0][1] - 1.0
        else:
            st["order"] = (siblings[idx - 1][1] + siblings[idx][1]) / 2.0
        self.store.save()

    def set_quest(self, tid, quest):
        st = self.store.entry(tid)
        st["quest"] = quest or None
        if quest:
            self.store.ensure_quest(quest)
        self.store.save()

    def set_notes(self, tid, notes):
        self.store.entry(tid)["notes"] = notes
        self.store.save()

    def add_time(self, tid, seconds):
        st = self.store.entry(tid)
        st["seconds"] = int(st.get("seconds", 0)) + int(seconds)
        self.store.data["log"].append(
            {"id": tid, "seconds": int(seconds), "at": datetime.now().isoformat(timespec="seconds")}
        )
        self.store.save()
        return st["seconds"]


def day_label(iso):
    d = datetime.strptime(iso, "%Y-%m-%d").date()
    names = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
    today = date.today()
    delta = (d - today).days
    if delta == 0:
        return f"Heute · {d.strftime('%d.%m')}"
    if delta == 1:
        return f"Morgen · {d.strftime('%d.%m')}"
    if delta == -1:
        return f"Gestern · {d.strftime('%d.%m')}"
    return f"{names[d.weekday()]} · {d.strftime('%d.%m')}"
