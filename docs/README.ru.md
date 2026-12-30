<!-- markdownlint-disable-next-line MD041 -->
<div align="center">

<img src="../assets/logo.svg" alt="diff-review logo" width="88" height="88">

# diff-review

Просматривайте предлагаемые или внесённые изменения в diff-просмотрщике либо сравнивайте две версии файла или каталога.

[English](../README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt.md) | Русский

[![Tests](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml/badge.svg)](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Viewers](https://img.shields.io/badge/viewers-4%20%2B%20patch%20%2B%20md-indigo.svg)](#просмотрщики-и-требования)
[![Languages](https://img.shields.io/badge/languages-10-teal.svg)](#поддерживаемые-языки)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](../LICENSE)

</div>

`diff-review` подготавливает проверяемые снимки `Before` и `After`, открывает их в выбранном просмотрщике (автономный HTML в Pierre Diffs, локальный веб-интерфейс difit, Beyond Compare или VS Code) и проверяет, редактировали ли вы `After`, прежде чем агент применит одобренные изменения.

## Зачем это нужно?

При проверке изменений сразу в нескольких файлах через окно чата легко упустить изменения пробелов, переименования с изменением только регистра или случайные удаления.

- Предлагаемые правки хранятся во временных снимках `Before` и `After`, поэтому рабочее дерево остаётся нетронутым до вашего одобрения.
- `review_after.py` сохраняет манифест `After` перед показом diff и повторно проверяет его перед применением изменений, возвращая патч, если вы отредактировали `After` в просмотрщике.
- Отчёты открываются в виде одного офлайн HTML-файла в браузере на компьютере или телефоне (Pierre Diffs), в локальных программах (`difit`, Beyond Compare, VS Code) либо экспортируются как пофайловый Markdown-diff или стандартный Git-патч при отсутствии просмотрщика.

## Быстрый старт

Выполните команду в каталоге проекта. Для [Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill) требуется Node.js 22.20 или новее.

```sh
# Установка для проекта
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review

# Глобальная установка
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review -g
```

После установки попробуйте выполнить в новой сессии:

> Покажи предлагаемые изменения через diff-review. Дождись моего одобрения перед их применением.

### Инструкции по установке для агентов

1. Определите целевой проект и клиент. Устанавливайте на уровне проекта, если пользователь не указал иное.
2. Если в целевом каталоге уже есть копия, сначала проверьте её содержимое и источник. Выполните команду ниже из целевого проекта, заменив `<client-id>` на идентификатор клиента (например, `codex`). Для установки на уровне пользователя добавьте `--global`.

   ```sh
   npx skills add https://github.com/ichenpipi/diff-review --skill diff-review --agent "<client-id>" --yes
   ```

3. Для ручной установки скопируйте весь каталог навыка по разделу [Ручная установка](#ручная-установка).
4. Убедитесь, что в установленном каталоге есть `SKILL.md`, `LICENSE`, `scripts/`, `references/` и `assets/`. Выполните [Проверка установки](#проверка-установки) в новой сессии и сообщите путь и результат.

### Ручная установка

Скачайте исходники репозитория и скопируйте распакованные файлы в каталог `diff-review`, поддерживаемый вашим клиентом. Сохраните вместе `SKILL.md`, `LICENSE`, `scripts/`, `references/` и `assets/`. Навык соответствует [спецификации Agent Skills](https://agentskills.io/specification).

| Клиент | Каталог навыков проекта |
| :--- | :--- |
| Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI, Antigravity | `.agents/skills/diff-review/` |
| Claude Code | `.claude/skills/diff-review/` |
| GitHub Copilot в VS Code | `.github/skills/diff-review/` |
| Cline | `.cline/skills/diff-review/` |
| Windsurf | `.windsurf/skills/diff-review/` |
| OpenClaw | `skills/diff-review/` в рабочем пространстве агента |
| Qwen Code | `.qwen/skills/diff-review/` |
| Trae | `.trae/skills/diff-review/` |

Для других клиентов и глобальных путей обратитесь к документации вашего клиента: [Справочник каталогов клиентов](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [Расположение навыков в VS Code](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

### Проверка установки

Откройте новую сессию в клиенте и попросите сравнить два файла с разным содержимым с помощью `diff-review`. Убедитесь, что клиент загрузил навык и показал ожидаемые различия.

## Просмотрщики и требования

Скрипты Python требуют только Python 3.8 или новее и стандартную библиотеку. При необходимости используйте `python3` или `py -3` вместо `python`.

| Просмотрщик или формат вывода | `--viewer` | Дополнительные требования |
| :--- | :--- | :--- |
| [Pierre Diffs](../references/pierre-diffs.md) | `pierre-diffs` | Git, Node.js 22+ и npm. Открывает однофайловый офлайн HTML-отчёт в браузере. |
| [difit](../references/difit.md) | `difit` | Git, Node.js 22.12+, npm и браузер с доступом к `127.0.0.1`. |
| [Beyond Compare](../references/beyond-compare.md) | `beyond-compare` | Установленный Beyond Compare и графическая сессия. |
| [VS Code](../references/vscode.md) | `vscode` | Установленный VS Code 1.96+ и графическая сессия (в Linux используйте сборку не из Snap). |
| [Экспорт патча](../SKILL.md#export-a-patch-without-a-viewer) | `--patch-file` | Git. |
| [Экспорт Markdown-diff](../SKILL.md#export-a-markdown-diff-without-a-viewer) | `--markdown-file` | Git. Поддерживает `--title` и `--exact-eol` и формирует пофайловый unified diff. |

Чтобы заранее установить npm-пакеты веб-просмотрщика, выполните команду `npm ci` из соответствующего руководства в каталоге навыка. Если пакеты отсутствуют при запуске, агент установит их по руководству и повторит попытку. Настольные приложения и среды выполнения используются из уже установленных в системе. В средах, завершающих дочерние процессы сразу после выхода команды, передайте `--no-open` (и при необходимости `--output`) в Pierre Diffs для генерации только офлайн HTML, используйте `--wait` с `difit`, Beyond Compare или VS Code в фоновой задаче хоста либо экспортируйте Markdown-diff или Git-патч напрямую.

## Поддерживаемые языки

И документация, и офлайн HTML-отчёт Pierre Diffs поддерживают 10 языков:

`en` (по умолчанию), `zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, `ru`

Передайте `--language <code>` при генерации отчёта Pierre Diffs или переключите язык в меню параметров отображения самого отчёта. Распространённые сокращения и региональные теги (`zh`, `zh-HK`, `zh-Hant`, `ja-JP`, `ko-KR`, `pt-BR`, `en-GB` и т. п.) нормализуются автоматически.

## Отправка отчёта на ревью

Для офлайн-проверки или просмотра на телефоне запросите HTML-отчёт Pierre Diffs:

> Сравни `before.txt` и `after.txt` с помощью diff-review и создай офлайн HTML-отчёт.

Перед отправкой HTML-файла проверьте его содержимое:

- По умолчанию отчёт встраивает полные копии наименьших изменённых файлов (до 1 МиБ полного контекста в пределах общего бюджета 4 МиБ). Передайте `--diff-only`, чтобы оставить только diff и обычный контекст, или `--include-full-files`, чтобы встроить все изменённые текстовые файлы.
- Передайте `--no-open`, чтобы создать офлайн HTML без запуска браузера, и `--output "review.html"`, чтобы записать его в указанный файл вне обоих снимков (по умолчанию существующие файлы не перезаписываются; добавьте `--overwrite`, чтобы заменить существующий обычный файл).
- Параметр `--original-path` включает копирование исходных абсолютных путей и записывает этот локальный путь в HTML.
- При изменении окончаний строк между CRLF и LF режимы Pierre Diffs, difit и экспорт в Markdown по умолчанию скрывают шум, связанный только с переводами строк, и отмечают каждый переход в бейджах заголовков файлов, статистике боковой панели и JSON-выводе (`eol_changes`). Переключатель **Игнорировать окончания строк** в настройках Pierre Diffs или флаг `--exact-eol` в CLI позволяют переключиться на побайтовое отображение; `--patch-file` всегда записывает побайтово точный Git-патч.
- Все элементы управления и ограничения описаны в [руководстве по Pierre Diffs](../references/pierre-diffs.md).

Чтобы экспортировать стандартный Git-патч или пофайловый Markdown-diff, запишите его в файл вне обоих снимков (по умолчанию существующие файлы не перезаписываются; добавьте `--overwrite`, чтобы заменить существующий обычный файл):

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --patch-file "review.patch"
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --markdown-file "review.md" --title "Review"
```

Скрипт возвращает в JSON путь к файлу, число изменённых файлов, добавленных и удалённых строк (а при изменении окончаний строк — также `eol_changes`). Полный сценарий работы агента описан в [SKILL.md](../SKILL.md).

## Структура репозитория

```text
diff-review/
├── SKILL.md                    # Инструкции навыка для агента
├── README.md                   # Документация на английском
├── docs/                       # Локализованные README (9 языков)
├── references/                 # Руководства по просмотрщикам (EN, zh-CN) и справочник параметров и режимов
├── scripts/                    # Скрипты Python 3.8+ для запуска, снимков, патчей и экспорта Markdown
├── tests/                      # Автотесты Python, документации и Pierre Diffs
└── assets/
    ├── logo.svg / logo.png     # Иконки навыка
    ├── pierre-diffs/           # Шаблон офлайн HTML, интерфейс, локализации и лицензии
    ├── difit/                  # npm-манифест и lockfile для difit
    └── vscode-review/          # Временное расширение VS Code для Diff/Changes
```

## Запуск тестов

```sh
python -B -m unittest discover -s tests -v
```

Чтобы включить тесты рендеринга Pierre Diffs на Node.js, сначала выполните `npm ci --ignore-scripts --prefix assets/pierre-diffs`.

## Лицензия

Оригинальный код и документация проекта распространяются по [лицензии MIT](../LICENSE). Сторонние компоненты сохраняют собственные лицензии.

## Уведомления о сторонних компонентах

Просмотрщик Pierre Diffs включает [ресурсы Pierre](../assets/pierre-diffs/LICENSE-pierre.txt) и [шрифты Geist](../assets/pierre-diffs/LICENSE-geist.txt). Сторонние уведомления и исходники грамматик под лицензией MPL приведены в [списке встроенных зависимостей](../assets/pierre-diffs/licenses/README.md). При передаче HTML-отчёта приложите применимые уведомления отдельно и сообщите получателям, как получить соответствующие исходные файлы MPL.
