# Quest App - Lokaler Task Manager

Ein lokaler Task Manager für Ubuntu, der Obsidian Vaults in ein Quest-ähnliches System umwandelt.

## Features

- 📂 Scannt alle TODOs (`-[ ]`) aus deinem Obsidian Vault
- 🎯 Quest-Aligment (Tasks nach Zielen gruppieren)
- 📅 Drag-and-Drop Tagesplanung (via TODO-Listen)
- ⏱️ Zeit-Tracking
- ✅ Done-Liste
- 📊 Wochen-Review

## Installation

```bash
cd /pfad/zu/quest-app
chmod +x install.sh
./install.sh
python3 quest_app.py /pfad/zu/dem/obsidian/vault
```

## Anwendung

### 1. Vault öffnen
Starte die App mit deinem Vault-Pfad:
```bash
python3 quest_app.py ~/Documents/obsidian-vault
```

### 2. Quest-Extraktion
Die App erkennt automatisch:
- Quest-Dateien im Vault
- Tasks nach Schlüsselwörtern (Revenue, Launch, Hiring)
- Verknüpfungen zwischen Tasks

### 3. Daily Plan erstellen
Für jeden Tag erstellt die App:
```
daily/2026-11-28.md
├── 🎯 PRIMARY TASK (Single Task Focus)
├── Weitere Tasks für den Tag
└── Zeit-Log
```

### 4. Zeit tracken
Klicke auf "Zeit tracken" oder markiere Tasks als erledigt.

## Ausgabe-Ordnerstruktur

```
quest_output/
├── quests/
│   ├── revenue_goal.md
│   ├── product_launch.md
│   └── team_hiring.md
├── daily/
│   ├── 2026-11-28.md
│   └── 2026-11-29.md
└── time-log.json
```

## Beispiel-Output

### Quest-Datei (`quests/revenue_goal.md`)
```markdown
# Quest: Revenue Goal

**Hours Target:** 40h
**Hours Logged:** 25h
**Progress:** 62.5%

## Tasks
- [ ] Bachelor Thesis Schreiben
- [ ] Kundenakquise durchführen
```

### Daily Plan (`daily/2026-11-28.md`)
```markdown
# Daily Plan: 2026-11-28 (Friday)

## 🎯 PRIMARY TASK
> **Quest:** [[Revenue Goal]]
> **Time Budget:** 2h

**📝 Bachelor Thesis Kapitel 3 schreiben**
⏰ Status: [ ]

## Other Tasks
- [ ] E-Mails beantworten
- [ ] Team-Meeting vorbereiten
```

## The 6 Principles

1. **Einzelne Aufgabe sichtbar** - Im Fokus-Task immer nur 1 Hauptaufgabe
2. **Zeit messen** - Automatische Zeit-Erfassung
3. **Done-Liste** - Erledigte Tasks sammeln
4. **Ritualisierte Reflexion** - Wöchentliche Reviews
5. **Input statt Output** - Stunden statt Ergebnisse
6. **Vertikale Kohärenz** - Tasks zu Quests zuordnen

## Systemanforderungen

- Python 3.8+
- Ubuntu 20.04+ (oder anderes Linux mit Tkinter)
- Obsidian Vault im Zugriff

## Lizenz

MIT - Open Source, frei für alle Anpassungen