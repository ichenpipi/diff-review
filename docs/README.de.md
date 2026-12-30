<!-- markdownlint-disable-next-line MD041 -->
<div align="center">

<img src="../assets/logo.svg" alt="diff-review logo" width="88" height="88">

# diff-review

Prüfe vorgeschlagene oder durchgeführte Änderungen in einem Diff-Viewer, oder vergleiche zwei Versionen einer Datei oder eines Verzeichnisses.

[English](../README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | Deutsch | [Português](README.pt.md) | [Русский](README.ru.md)

[![Tests](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml/badge.svg)](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Viewers](https://img.shields.io/badge/viewers-4%20%2B%20patch%20%2B%20md-indigo.svg)](#viewer-und-voraussetzungen)
[![Languages](https://img.shields.io/badge/languages-10-teal.svg)](#unterstützte-sprachen)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](../LICENSE)

</div>

`diff-review` erstellt überprüfbare `Before`- und `After`-Snapshots, öffnet sie im gewählten Viewer (Offline-HTML mit Pierre Diffs, lokale Weboberfläche mit difit, Beyond Compare oder VS Code) und prüft, ob du `After` bearbeitet hast, bevor der Agent die freigegebenen Änderungen anwendet.

## Warum nutzen?

Bei Mehrdatei-Änderungen im Chat-Fenster übersieht man leicht Whitespace-Unterschiede, reine Groß-/Kleinschreibungs-Umbenennungen oder unbeabsichtigte Löschungen.

- Vorgeschlagene Änderungen liegen in temporären `Before`- und `After`-Snapshots, sodass dein Arbeitsverzeichnis bis zur Freigabe unverändert bleibt.
- `review_after.py` erstellt vor der Anzeige ein Manifest von `After` und prüft es vor dem Anwenden erneut; bei manuellen Bearbeitungen im Viewer liefert es einen Patch zurück.
- Reviews öffnen als einzelne Offline-HTML-Datei im Desktop- oder Mobilbrowser (Pierre Diffs), in lokalen Programmen (`difit`, Beyond Compare, VS Code) oder werden als dateiweiser Markdown-Diff bzw. Standard-Git-Patch exportiert, wenn kein Viewer verfügbar ist.

## Schnellstart

Führe diesen Befehl in deinem Projektverzeichnis aus. Die [Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill) erfordert Node.js 22.20 oder neuer.

```sh
# Projektweit
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review

# Global
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review -g
```

Probiere nach der Installation in einer neuen Sitzung Folgendes aus:

> Zeige mir die vorgeschlagenen Änderungen mit diff-review. Warte auf meine Freigabe, bevor du sie anwendest.

### Installationsanleitung für Agenten

1. Ermittle das Zielprojekt und den Client. Installiere projektweit, sofern der Nutzer nichts anderes vorgibt.
2. Falls am Zielort bereits eine Kopie vorhanden ist, prüfe zuerst deren Inhalt und Quelle. Führe den folgenden Befehl im Zielprojekt aus und ersetze `<client-id>` durch die Client-ID (z. B. `codex`). Für eine benutzerweite Installation ergänze `--global`.

   ```sh
   npx skills add https://github.com/ichenpipi/diff-review --skill diff-review --agent "<client-id>" --yes
   ```

3. Kopiere für eine manuelle Installation das vollständige Skill-Verzeichnis gemäß [Manuelle Installation](#manuelle-installation).
4. Prüfe, ob der Zielpfad `SKILL.md`, `LICENSE`, `scripts/`, `references/` und `assets/` enthält. Folge [Installation prüfen](#installation-prüfen) in einer neuen Sitzung und melde Installationspfad und Ergebnis.

### Manuelle Installation

Lade den Quellcode des Repositories herunter und kopiere die entpackten Dateien in ein von deinem Client unterstütztes `diff-review`-Verzeichnis. Behalte `SKILL.md`, `LICENSE`, `scripts/`, `references/` und `assets/` zusammen. Der Skill folgt der [Agent Skills-Spezifikation](https://agentskills.io/specification).

| Client | Projekt-Skill-Verzeichnis |
| :--- | :--- |
| Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI, Antigravity | `.agents/skills/diff-review/` |
| Claude Code | `.claude/skills/diff-review/` |
| GitHub Copilot in VS Code | `.github/skills/diff-review/` |
| Cline | `.cline/skills/diff-review/` |
| Windsurf | `.windsurf/skills/diff-review/` |
| OpenClaw | `skills/diff-review/` im Agent-Workspace |
| Qwen Code | `.qwen/skills/diff-review/` |
| Trae | `.trae/skills/diff-review/` |

Für weitere Clients und benutzerweite Pfade siehe die Dokumentation deines Clients: [Client-Verzeichnisübersicht](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [VS Code Skill-Speicherorte](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

### Installation prüfen

Öffne eine neue Sitzung in deinem Client und bitte ihn, mit `diff-review` zwei Dateien mit unterschiedlichem Inhalt zu vergleichen. Prüfe, ob der Skill geladen wird und die erwarteten Unterschiede anzeigt.

## Viewer und Voraussetzungen

Die Python-Skripte benötigen Python 3.8 oder neuer ausschließlich mit der Standardbibliothek. Ersetze `python` bei Bedarf durch `python3` oder `py -3`.

| Viewer oder Ausgabe | `--viewer` | Zusätzliche Voraussetzungen |
| :--- | :--- | :--- |
| [Pierre Diffs](../references/pierre-diffs.md) | `pierre-diffs` | Git, Node.js 22+ und npm. Öffnet einen einzelnen Offline-HTML-Bericht im Browser. |
| [difit](../references/difit.md) | `difit` | Git, Node.js 22.12+, npm und ein Browser mit Zugriff auf `127.0.0.1`. |
| [Beyond Compare](../references/beyond-compare.md) | `beyond-compare` | Installiertes Beyond Compare und eine Desktop-Sitzung. |
| [VS Code](../references/vscode.md) | `vscode` | Installiertes VS Code 1.96+ und eine Desktop-Sitzung (unter Linux kein Snap-Build). |
| [Patch-Export](../SKILL.md#export-a-patch-without-a-viewer) | `--patch-file` | Git. |
| [Markdown-Diff-Export](../SKILL.md#export-a-markdown-diff-without-a-viewer) | `--markdown-file` | Git. Unterstützt `--title` und `--exact-eol` und erzeugt einen dateiweisen Unified Diff. |

Um die npm-Pakete eines Web-Viewers vorab zu installieren, führe den `npm ci`-Befehl aus dem jeweiligen Guide im Skill-Verzeichnis aus. Fehlen Pakete zur Laufzeit, folgt der Agent dem Guide und startet den Viewer erneut. Desktop-Programme und Laufzeitumgebungen werden aus der vorhandenen Systeminstallation genutzt. In Umgebungen, die Kindprozesse beim Beenden eines Befehls abbrechen, übergib `--no-open` (optional mit `--output`) für eine reine Offline-HTML-Ausgabe mit Pierre Diffs, nutze `--wait` für `difit`, Beyond Compare oder VS Code in einem Hintergrundprozess des Hosts, oder exportiere direkt als Markdown-Diff bzw. Git-Patch.

## Unterstützte Sprachen

Sowohl die Dokumentation als auch der Pierre-Diffs-Offline-HTML-Bericht unterstützen 10 Sprachen:

`en` (Standard), `zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, `ru`

Übergebe `--language <code>` beim Erzeugen eines Pierre-Diffs-Berichts oder wechsle die Sprache direkt im Einstellungsmenü des Berichts. Gängige Kürzel und Region-Tags (`zh`, `zh-HK`, `zh-Hant`, `ja-JP`, `ko-KR`, `pt-BR`, `en-GB` usw.) werden automatisch normalisiert.

## Review teilen

Fordere für Offline- oder Mobil-Reviews einen Pierre-Diffs-HTML-Bericht an:

> Vergleiche `before.txt` und `after.txt` mit diff-review und erstelle einen Offline-HTML-Bericht.

Prüfe vor dem Weitergeben, was in der HTML-Datei enthalten ist:

- Standardmäßig bettet der Bericht die kleinsten geänderten Dateien vollständig ein (bis zu 1 MiB Volltext-Kontext innerhalb eines Gesamtbudgets von 4 MiB). Mit `--diff-only` bleiben nur der Diff und der übliche Kontext enthalten; `--include-full-files` bettet alle geänderten Textdateien vollständig ein.
- Mit `--no-open` wird die Offline-HTML-Datei ohne Browserstart erzeugt; mit `--output "review.html"` wird sie in eine bestimmte Datei außerhalb beider Snapshots geschrieben (überschreibt standardmäßig keine vorhandene Datei; mit `--overwrite` lässt sich eine vorhandene reguläre Datei ersetzen).
- `--original-path` aktiviert das Kopieren der ursprünglichen absoluten Pfade und schreibt diesen lokalen Pfad in die HTML-Datei.
- Bei Zeilenendwechseln zwischen CRLF und LF blenden Pierre Diffs, difit und Markdown-Exporte reines Zeilenend-Rauschen standardmäßig aus und kennzeichnen jeden Wechsel in den Datei-Badges, der Seitenleisten-Statistik und der JSON-Ausgabe (`eol_changes`). Über den Schalter **Zeilenenden ignorieren** in den Pierre-Diffs-Einstellungen oder per `--exact-eol` in der CLI lassen sich bytegenaue Zeilenend-Diffs anzeigen; `--patch-file` schreibt stets einen bytegenauen Git-Patch.
- Alle Bedienelemente und Größenlimits beschreibt der [Pierre Diffs-Guide](../references/pierre-diffs.md).

Um stattdessen einen Standard-Git-Patch oder einen dateiweisen Markdown-Diff zu exportieren, schreibe ihn in eine Datei außerhalb beider Snapshots (überschreibt standardmäßig keine vorhandene Datei; mit `--overwrite` lässt sich eine vorhandene reguläre Datei ersetzen):

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --patch-file "review.patch"
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --markdown-file "review.md" --title "Review"
```

Das Skript gibt den Ausgabepfad sowie Datei-, Einfüge- und Löschzählung als JSON aus (bei Zeilenendwechseln zusätzlich `eol_changes`). Der vollständige Ablauf steht in [SKILL.md](../SKILL.md).

## Repository-Aufbau

```text
diff-review/
├── SKILL.md                    # Agent-Skill-Anweisungen
├── README.md                   # Englische Dokumentation
├── docs/                       # Übersetzte READMEs (9 Sprachen)
├── references/                 # Viewer-Guides (EN, zh-CN) sowie Argument- und Modusreferenz
├── scripts/                    # Python 3.8+ Start-, Snapshot-, Patch- und Markdown-Export-Skripte
├── tests/                      # Automatisierte Python-, Dokumentations- und Pierre-Diffs-Tests
└── assets/
    ├── logo.svg / logo.png     # Skill-Icons
    ├── pierre-diffs/           # Offline-HTML-Vorlage, UI, Sprachen und Lizenzen
    ├── difit/                  # difit npm-Manifest und Lockfile
    └── vscode-review/          # Temporäre VS Code Diff/Changes-Erweiterung
```

## Tests ausführen

```sh
python -B -m unittest discover -s tests -v
```

Um die Node.js-Rendering-Tests für Pierre Diffs mit auszuführen, installiere vorher die Pakete mit `npm ci --ignore-scripts --prefix assets/pierre-diffs`.

## Lizenz

Der eigene Code und die Dokumentation dieses Projekts stehen unter der [MIT-Lizenz](../LICENSE). Komponenten von Drittanbietern behalten ihre jeweiligen Lizenzen.

## Hinweise zu Drittanbietern

Der Pierre-Diffs-Viewer enthält [Pierre-Assets](../assets/pierre-diffs/LICENSE-pierre.txt) und [Geist-Schriftarten](../assets/pierre-diffs/LICENSE-geist.txt). Hinweise zu Drittanbietern und MPL-lizenzierte Grammatik-Quellen stehen unter [gebündelte Abhängigkeitsquellen](../assets/pierre-diffs/licenses/README.md). Lege beim Teilen eines HTML-Berichts die geltenden Lizenzhinweise separat bei und erkläre Empfängern, wie sie die zugehörigen MPL-Grammatikquellen erhalten können.
