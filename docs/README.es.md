<!-- markdownlint-disable-next-line MD041 -->
<div align="center">

<img src="../assets/logo.svg" alt="diff-review logo" width="88" height="88">

# diff-review

Revisa cambios propuestos o aplicados en un visor de diffs, o compara dos versiones de un archivo o directorio.

[English](../README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | Español | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

[![Tests](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml/badge.svg)](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Viewers](https://img.shields.io/badge/viewers-4%20%2B%20patch%20%2B%20md-indigo.svg)](#visores-y-requisitos)
[![Languages](https://img.shields.io/badge/languages-10-teal.svg)](#idiomas-admitidos)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](../LICENSE)

</div>

`diff-review` prepara instantáneas verificables de `Before` y `After`, las abre en el visor que elijas (HTML sin conexión con Pierre Diffs, interfaz web local con difit, Beyond Compare o VS Code) y comprueba si editaste `After` antes de que el agente aplique los cambios aprobados.

## ¿Por qué usarlo?

Revisar cambios de varios archivos dentro de un chat hace fácil pasar por alto espacios en blanco, cambios de mayúsculas en nombres de archivo o eliminaciones accidentales.

- Los cambios propuestos se guardan en instantáneas temporales de `Before` y `After`, dejando tu árbol de trabajo intacto hasta que los apruebes.
- `review_after.py` registra un manifiesto de `After` antes de mostrar el diff y lo comprueba de nuevo antes de aplicar los cambios, devolviendo un parche si editaste `After` en el visor.
- Las revisiones se abren como un único archivo HTML sin conexión en navegadores de escritorio o móvil (Pierre Diffs), en aplicaciones locales (`difit`, Beyond Compare, VS Code), o se exportan como diff en Markdown por archivo o parche estándar de Git cuando no hay visor disponible.

## Inicio rápido

Ejecuta este comando desde el directorio de tu proyecto. [Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill) requiere Node.js 22.20 o posterior.

```sh
# Ámbito de proyecto
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review

# Ámbito global
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review -g
```

Después de instalarlo, prueba esto en una nueva sesión:

> Usa diff-review para mostrarme los cambios propuestos. Espera mi aprobación antes de aplicarlos.

### Instrucciones de instalación para agentes

1. Identifica el proyecto y el cliente de destino. Instala en el ámbito del proyecto salvo que el usuario indique otro ámbito.
2. Si el destino ya tiene una copia, revisa primero su contenido y origen. Ejecuta el comando siguiente desde el proyecto de destino, reemplazando `<client-id>` por el identificador del cliente (por ejemplo, `codex`). Añade `--global` si el usuario pide una instalación de usuario.

   ```sh
   npx skills add https://github.com/ichenpipi/diff-review --skill diff-review --agent "<client-id>" --yes
   ```

3. Para una instalación manual, copia el directorio completo de la skill siguiendo [Instalación manual](#instalación-manual).
4. Comprueba que la ruta instalada incluya `SKILL.md`, `LICENSE`, `scripts/`, `references/` y `assets/`. Sigue [Verificar la instalación](#verificar-la-instalación) en una nueva sesión y luego informa la ruta y el resultado.

### Instalación manual

Descarga el código del repositorio y copia los archivos extraídos en un directorio `diff-review` admitido por tu cliente. Mantén juntos `SKILL.md`, `LICENSE`, `scripts/`, `references/` y `assets/`. Esta skill sigue la [especificación Agent Skills](https://agentskills.io/specification).

| Cliente | Directorio de skills del proyecto |
| :--- | :--- |
| Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI, Antigravity | `.agents/skills/diff-review/` |
| Claude Code | `.claude/skills/diff-review/` |
| GitHub Copilot en VS Code | `.github/skills/diff-review/` |
| Cline | `.cline/skills/diff-review/` |
| Windsurf | `.windsurf/skills/diff-review/` |
| OpenClaw | `skills/diff-review/` en el espacio de trabajo del agente |
| Qwen Code | `.qwen/skills/diff-review/` |
| Trae | `.trae/skills/diff-review/` |

Para otros clientes e instalaciones de usuario, consulta la documentación de tu cliente: [Referencia de directorios de clientes](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [Ubicaciones de skills en VS Code](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

### Verificar la instalación

Abre una nueva sesión en tu cliente y pídele que use `diff-review` para comparar dos archivos con distinto contenido. Comprueba que el cliente cargue la skill y muestre las diferencias esperadas.

## Visores y requisitos

Los scripts de Python requieren Python 3.8 o posterior con módulos de la biblioteca estándar únicamente. Sustituye `python` por `python3` o `py -3` si hace falta en tu sistema.

| Visor o salida | `--viewer` | Requisitos adicionales |
| :--- | :--- | :--- |
| [Pierre Diffs](../references/pierre-diffs.md) | `pierre-diffs` | Git, Node.js 22+ y npm. Abre un informe HTML sin conexión de un solo archivo en tu navegador. |
| [difit](../references/difit.md) | `difit` | Git, Node.js 22.12+, npm y un navegador que pueda conectarse a `127.0.0.1`. |
| [Beyond Compare](../references/beyond-compare.md) | `beyond-compare` | Beyond Compare instalado y sesión de escritorio. |
| [VS Code](../references/vscode.md) | `vscode` | VS Code 1.96+ instalado y sesión de escritorio (usa una compilación que no sea Snap en Linux). |
| [Exportar parche](../SKILL.md#export-a-patch-without-a-viewer) | `--patch-file` | Git. |
| [Exportar diff en Markdown](../SKILL.md#export-a-markdown-diff-without-a-viewer) | `--markdown-file` | Git. Admite `--title` y `--exact-eol`, y genera un diff unificado por archivo. |

Para preinstalar los paquetes npm de un visor web, ejecuta el comando `npm ci` de su guía desde el directorio de la skill. Si faltan dependencias al ejecutarlo, el agente sigue la guía y vuelve a intentarlo. Los visores de escritorio y los entornos de ejecución se detectan en tu sistema actual. En entornos que finalizan los procesos hijos al terminar un comando, pasa `--no-open` (y opcionalmente `--output`) a Pierre Diffs para generar solo el HTML sin conexión, pasa `--wait` con `difit`, Beyond Compare o VS Code dentro de una tarea en segundo plano del host, o exporta directamente un diff en Markdown o un parche Git.

## Idiomas admitidos

Tanto la documentación como el informe HTML sin conexión de Pierre Diffs admiten 10 idiomas:

`en` (predeterminado), `zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, `ru`

Pasa `--language <code>` al generar un informe de Pierre Diffs, o cambia el idioma en cualquier momento desde el menú de ajustes de visualización. Los alias y etiquetas regionales habituales (`zh`, `zh-HK`, `zh-Hant`, `ja-JP`, `ko-KR`, `pt-BR`, `en-GB`, etc.) se normalizan automáticamente.

## Compartir una revisión

Para revisar sin conexión o desde un móvil, pide un informe HTML de Pierre Diffs:

> Usa diff-review para comparar `before.txt` y `after.txt` y generar un informe HTML sin conexión.

Antes de compartir el archivo HTML, comprueba qué incluye:

- De forma predeterminada, el informe incrusta copias completas de los archivos modificados más pequeños (hasta 1 MiB de contexto completo dentro de un presupuesto total de 4 MiB). Usa `--diff-only` para incluir solo el diff con su contexto habitual, o `--include-full-files` para incrustar todos los archivos de texto modificados.
- Usa `--no-open` para generar el HTML sin conexión sin abrir el navegador y `--output "review.html"` para guardarlo en un archivo específico fuera de ambas instantáneas (no sobrescribe archivos existentes por defecto; añade `--overwrite` para reemplazar un archivo normal existente).
- Pasar `--original-path` permite copiar las rutas absolutas originales, lo que escribe esa ruta local dentro del HTML.
- Cuando hay cambios de fin de línea entre CRLF y LF, Pierre Diffs, difit y la exportación en Markdown ocultan por defecto el ruido exclusivo de finales de línea e indican cada cambio en las insignias de cabecera, las estadísticas laterales y la salida JSON (`eol_changes`). Usa el interruptor **Ignorar finales de línea** en los ajustes de Pierre Diffs o pasa `--exact-eol` en la CLI para ver diferencias exactas byte a byte; `--patch-file` siempre genera un parche Git exacto byte a byte.
- Consulta la [guía de Pierre Diffs](../references/pierre-diffs.md) para ver todos los controles y límites.

Para exportar un parche estándar de Git o un diff en Markdown por archivo, escríbelo en un archivo fuera de ambas instantáneas (no sobrescribe archivos existentes por defecto; añade `--overwrite` para reemplazar un archivo normal existente):

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --patch-file "review.patch"
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --markdown-file "review.md" --title "Review"
```

El script devuelve en JSON la ruta del archivo, el número de archivos modificados y el conteo de inserciones y eliminaciones (además de `eol_changes` cuando cambian los finales de línea). Consulta [SKILL.md](../SKILL.md) para ver el flujo completo del agente.

## Estructura del repositorio

```text
diff-review/
├── SKILL.md                    # Instrucciones de la skill para el agente
├── README.md                   # Documentación en inglés
├── docs/                       # READMEs localizados (9 idiomas)
├── references/                 # Guías por visor (EN, zh-CN) y referencia de argumentos y modos
├── scripts/                    # Scripts Python 3.8+ de lanzamiento, instantáneas, parches y Markdown
├── tests/                      # Pruebas automáticas de Python, documentación y Pierre Diffs
└── assets/
    ├── logo.svg / logo.png     # Iconos de la skill
    ├── pierre-diffs/           # Plantilla HTML sin conexión, UI, idiomas y licencias
    ├── difit/                  # Manifiesto npm y lockfile de difit
    └── vscode-review/          # Extensión temporal de diff/changes para VS Code
```

## Ejecutar pruebas

```sh
python -B -m unittest discover -s tests -v
```

Para incluir las pruebas de renderizado con Node.js de Pierre Diffs, ejecuta primero `npm ci --ignore-scripts --prefix assets/pierre-diffs`.

## Licencia

El código original y la documentación del proyecto están disponibles bajo la [Licencia MIT](../LICENSE). Los componentes de terceros conservan sus propias licencias.

## Avisos de terceros

El visor Pierre Diffs incluye [recursos de Pierre](../assets/pierre-diffs/LICENSE-pierre.txt) y [fuentes Geist](../assets/pierre-diffs/LICENSE-geist.txt). Consulta [fuentes de dependencias incluidas](../assets/pierre-diffs/licenses/README.md) para los avisos de terceros y los archivos fuente de gramáticas bajo licencia MPL. Al compartir un informe HTML, entrega los avisos aplicables por separado e indica a los destinatarios cómo obtener las fuentes MPL correspondientes.
