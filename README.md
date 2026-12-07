# Quest

Lokaler Task-Manager für Obsidian-Vaults im Stil der Quest-App aus dem Video
(Daily Planning statt Time-Blocking). Läuft als kleiner Python-Server, das
Frontend ist eine Web-App im Browser — Drag-and-Drop, Timer, Fokus-Screen.

Keine Abhängigkeiten außer Python 3.10+ (nur Standardbibliothek).

## Start

```bash
./quest.sh ~/Documents/obsidian-vault
```

Öffnet http://127.0.0.1:8765. Anderer Port:

```bash
python3 server.py --vault ~/Documents/obsidian-vault --port 9000
```

## Was es macht

Der Vault ist die Quelle der Wahrheit für Aufgaben und Erledigt-Status:

```markdown
- [ ] Kundenakquise: 5 Mails schreiben #quest/Revenue
- [x] Team-Meeting vorbereiten #quest/Hiring
- [ ] Steuerunterlagen zusammenstellen
```

- `- [ ]` offen, `- [x]` erledigt — beides wird eingelesen
- `#quest/Name` ordnet die Aufgabe einem Quest zu (Farbe wird automatisch vergeben)
- Erledigt-Häkchen in der App schreibt **direkt in die .md-Datei zurück**
- Der `Templates/`-Ordner und leere Checkboxen werden ignoriert

Alles, was nur die Planung betrifft (welcher Tag, Reihenfolge, Zeiten, Notizen),
liegt in `data/state.json` — der Vault bleibt sauber.

## Die vier Ansichten

**Board** — Spalten: Backlog, heute, morgen und jeder weitere Tag mit Aufgaben.
Karten per Drag-and-Drop verschieben; auf eine andere Karte fallen lässt sie
davor einsortieren. `⋯` öffnet Quest- und Tagesauswahl.

**Fokus** — genau eine Aufgabe, Timer mit Start/Pause (Leertaste), Notizfeld,
`Fertig` hakt sie im Vault ab und zieht die nächste nach. `Später` schiebt auf morgen.

**Erledigt** — Done-Liste statt To-Do-Liste, gruppiert nach Tag, mit Zeiten und
`↺` zum Wiederöffnen.

**Woche** — investierte Zeit pro Quest (Input-Ziel statt Output-Ziel),
optional mit Soll-Stunden pro Quest.

## Die sechs Prinzipien aus dem Video

- Immer nur **eine** Aufgabe sichtbar → Fokus-Screen
- **Zeit messen** statt schätzen → Timer schreibt Sekunden pro Aufgabe mit
- **Done-Liste** statt To-Do-Liste → eigene Ansicht
- **Ritualisierte Reflexion** → Wochenansicht mit Quest-Stunden
- **Input statt Output** → gemessen wird investierte Zeit, nicht Ergebnis
- **Vertikale Kohärenz** → Aufgaben hängen über Quests an den übergeordneten Zielen

Tasks werden nach Tag geplant und innerhalb des Tages in eine Reihenfolge
gebracht — nicht nach Uhrzeit. Kein Time-Blocking.

## Dateien

```
quest_core.py    Vault parsen, State, Rückschreiben
server.py        HTTP-Server + JSON-API (stdlib)
static/          Frontend (HTML/CSS/JS, kein Build-Schritt)
data/state.json  Tag, Reihenfolge, Zeiten, Notizen (gitignored)
```

## API

`GET /api/state` · `POST /api/task/{toggle,move,quest,notes,time}` ·
`POST /api/quest` · `POST /api/scan`

## Grenzen

- Kein Sync zwischen Geräten — dafür ist der Vault da (Obsidian Git)
- Timer läuft im Browser; schließt du den Tab, ist die laufende Session weg
  (bereits pausierte Zeit ist gespeichert)
- Sehr große Vaults: jede Anfrage scannt alle .md-Dateien (~ms bei einigen Hundert)
