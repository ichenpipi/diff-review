<!-- markdownlint-disable-next-line MD041 -->
<div align="center">

<img src="../assets/logo.svg" alt="diff-review logo" width="88" height="88">

# diff-review

Examinez des modifications proposées ou appliquées dans une visionneuse de diffs, ou comparez deux versions d’un fichier ou d’un répertoire.

[English](../README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | Français | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

[![Tests](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml/badge.svg)](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Viewers](https://img.shields.io/badge/viewers-4%20%2B%20patch%20%2B%20md-indigo.svg)](#visionneuses-et-prérequis)
[![Languages](https://img.shields.io/badge/languages-10-teal.svg)](#langues-prises-en-charge)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](../LICENSE)

</div>

`diff-review` prépare des instantanés vérifiables `Before` et `After`, les ouvre dans la visionneuse choisie (HTML hors ligne via Pierre Diffs, interface web locale via difit, Beyond Compare ou VS Code) et vérifie si vous avez modifié `After` avant que l’agent n’applique les changements approuvés.

## Pourquoi l’utiliser ?

Examiner des modifications multi-fichiers directement dans un fil de discussion rend facile de manquer des changements d’espaces, des renommages ne changeant que la casse ou des suppressions involontaires.

- Les modifications proposées restent dans des instantanés temporaires `Before` et `After`, laissant votre arbre de travail intact jusqu’à votre validation.
- `review_after.py` enregistre un manifeste de `After` avant d’afficher le diff puis le vérifie à nouveau avant d’appliquer les changements, en renvoyant un patch si vous avez édité `After` dans la visionneuse.
- Les revues s’ouvrent sous forme de fichier HTML unique hors ligne sur ordinateur ou mobile (Pierre Diffs), dans des outils locaux (`difit`, Beyond Compare, VS Code), ou s’exportent en diff Markdown par fichier ou en patch Git standard si aucune visionneuse n’est disponible.

## Démarrage rapide

Exécutez cette commande depuis le répertoire de votre projet. [Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill) nécessite Node.js 22.20 ou ultérieur.

```sh
# Portée projet
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review

# Portée globale
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review -g
```

Après l’installation, essayez ceci dans une nouvelle session :

> Utilise diff-review pour me montrer les modifications proposées. Attends mon approbation avant de les appliquer.

### Instructions d’installation pour les agents

1. Identifiez le projet et le client cibles. Installez à la portée du projet sauf demande contraire.
2. Si une copie existe déjà à destination, vérifiez d’abord son contenu et sa source. Exécutez la commande suivante depuis le projet cible en remplaçant `<client-id>` par l’identifiant du client (par exemple `codex`). Ajoutez `--global` pour une installation utilisateur.

   ```sh
   npx skills add https://github.com/ichenpipi/diff-review --skill diff-review --agent "<client-id>" --yes
   ```

3. Pour une installation manuelle, copiez tout le répertoire de la skill en suivant [Installation manuelle](#installation-manuelle).
4. Vérifiez que le chemin installé contient `SKILL.md`, `LICENSE`, `scripts/`, `references/` et `assets/`. Suivez [Vérifier votre installation](#vérifier-votre-installation) dans une nouvelle session, puis indiquez le chemin installé et le résultat.

### Installation manuelle

Téléchargez les sources du dépôt et copiez les fichiers extraits dans un répertoire `diff-review` pris en charge par votre client. Conservez ensemble `SKILL.md`, `LICENSE`, `scripts/`, `references/` et `assets/`. Cette skill suit la [spécification Agent Skills](https://agentskills.io/specification).

| Client | Répertoire de skills du projet |
| :--- | :--- |
| Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI, Antigravity | `.agents/skills/diff-review/` |
| Claude Code | `.claude/skills/diff-review/` |
| GitHub Copilot dans VS Code | `.github/skills/diff-review/` |
| Cline | `.cline/skills/diff-review/` |
| Windsurf | `.windsurf/skills/diff-review/` |
| OpenClaw | `skills/diff-review/` dans l’espace de travail de l’agent |
| Qwen Code | `.qwen/skills/diff-review/` |
| Trae | `.trae/skills/diff-review/` |

Pour d’autres clients ou une installation globale, consultez la documentation de votre client : [Référence des répertoires clients](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [Emplacements des skills VS Code](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

### Vérifier votre installation

Ouvrez une nouvelle session dans votre client et demandez-lui d’utiliser `diff-review` pour comparer deux fichiers aux contenus différents. Vérifiez que le client charge la skill et affiche les différences attendues.

## Visionneuses et prérequis

Les scripts Python nécessitent uniquement Python 3.8 ou ultérieur avec la bibliothèque standard. Remplacez `python` par `python3` ou `py -3` selon votre système.

| Visionneuse ou sortie | `--viewer` | Prérequis supplémentaires |
| :--- | :--- | :--- |
| [Pierre Diffs](../references/pierre-diffs.md) | `pierre-diffs` | Git, Node.js 22+ et npm. Ouvre un rapport HTML hors ligne en un seul fichier dans votre navigateur. |
| [difit](../references/difit.md) | `difit` | Git, Node.js 22.12+, npm et un navigateur pouvant accéder à `127.0.0.1`. |
| [Beyond Compare](../references/beyond-compare.md) | `beyond-compare` | Beyond Compare installé et session graphique. |
| [VS Code](../references/vscode.md) | `vscode` | VS Code 1.96+ installé et session graphique (utilisez une version non Snap sous Linux). |
| [Export de patch](../SKILL.md#export-a-patch-without-a-viewer) | `--patch-file` | Git. |
| [Export diff Markdown](../SKILL.md#export-a-markdown-diff-without-a-viewer) | `--markdown-file` | Git. Prend en charge `--title` et `--exact-eol`, et produit un diff unifié par fichier. |

Pour préinstaller les paquets npm d’une visionneuse web, exécutez la commande `npm ci` indiquée dans son guide depuis le répertoire de la skill. Si des paquets manquent à l’exécution, l’agent suit le guide puis réessaie. Les applications de bureau et environnements déjà installés sur votre machine sont utilisés directement. Dans les environnements qui terminent les processus enfants à la fin d’une commande, passez `--no-open` (et éventuellement `--output`) à Pierre Diffs pour générer uniquement le HTML hors ligne, passez `--wait` avec `difit`, Beyond Compare ou VS Code dans une tâche d’arrière-plan de l’hôte, ou exportez directement un diff Markdown ou un patch Git.

## Langues prises en charge

La documentation et le rapport HTML hors ligne Pierre Diffs prennent en charge 10 langues :

`en` (par défaut), `zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, `ru`

Passez `--language <code>` lors de la génération d’un rapport Pierre Diffs, ou changez de langue à tout moment depuis le menu des paramètres d’affichage. Les alias et balises régionales courants (`zh`, `zh-HK`, `zh-Hant`, `ja-JP`, `ko-KR`, `pt-BR`, `en-GB`, etc.) sont normalisés automatiquement.

## Partager une revue

Pour une revue hors ligne ou sur mobile, demandez un rapport HTML Pierre Diffs :

> Utilise diff-review pour comparer `before.txt` et `after.txt` et générer un rapport HTML hors ligne.

Avant de partager le fichier HTML, vérifiez ce qu’il contient :

- Par défaut, le rapport intègre le contenu complet des plus petits fichiers modifiés (jusqu’à 1 Mio de contexte complet dans un budget total de 4 Mio). Passez `--diff-only` pour ne garder que le diff et son contexte habituel, ou `--include-full-files` pour embarquer tous les fichiers texte modifiés.
- Passez `--no-open` pour générer uniquement le HTML hors ligne sans ouvrir le navigateur, et `--output "review.html"` pour l’écrire dans un fichier précis en dehors des deux instantanés (n’écrase pas un fichier existant par défaut ; ajoutez `--overwrite` pour remplacer un fichier ordinaire existant).
- L’option `--original-path` active la copie des chemins absolus d’origine, ce qui écrit ce chemin local dans le fichier HTML.
- Lorsque des fichiers changent entre CRLF et LF, Pierre Diffs, difit et l’export Markdown masquent par défaut le bruit lié aux fins de ligne tout en signalant chaque changement dans les badges d’en-tête, les statistiques latérales et la sortie JSON (`eol_changes`). Utilisez l’interrupteur **Ignorer les fins de ligne** dans les paramètres de Pierre Diffs ou passez `--exact-eol` en ligne de commande pour afficher les différences exactes octet par octet ; `--patch-file` produit toujours un patch Git exact octet par octet.
- Consultez le [guide Pierre Diffs](../references/pierre-diffs.md) pour tous les contrôles et limites.

Pour exporter un patch Git standard ou un diff Markdown par fichier, écrivez-le dans un fichier en dehors des deux instantanés (n’écrase pas un fichier existant par défaut ; ajoutez `--overwrite` pour remplacer un fichier ordinaire existant) :

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --patch-file "review.patch"
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --markdown-file "review.md" --title "Review"
```

Le script retourne au format JSON le chemin du fichier, le nombre de fichiers modifiés ainsi que les ajouts et suppressions (et `eol_changes` lorsque les fins de ligne changent). Voir [SKILL.md](../SKILL.md) pour le flux complet de l’agent.

## Structure du dépôt

```text
diff-review/
├── SKILL.md                    # Instructions de la skill pour l’agent
├── README.md                   # Documentation anglaise
├── docs/                       # READMEs traduits (9 langues)
├── references/                 # Guides par visionneuse (EN, zh-CN) et référence des arguments et modes
├── scripts/                    # Scripts Python 3.8+ de lancement, d’instantanés, de patch et d’export Markdown
├── tests/                      # Suite de tests Python, documentation et Pierre Diffs
└── assets/
    ├── logo.svg / logo.png     # Icônes de la skill
    ├── pierre-diffs/           # Modèle HTML hors ligne, interface, langues et licences
    ├── difit/                  # Manifeste npm et lockfile de difit
    └── vscode-review/          # Extension temporaire VS Code Diff/Changes
```

## Lancer les tests

```sh
python -B -m unittest discover -s tests -v
```

Pour inclure les tests de rendu Node.js de Pierre Diffs, exécutez d’abord `npm ci --ignore-scripts --prefix assets/pierre-diffs`.

## Licence

Le code original et la documentation du projet sont distribués sous [licence MIT](../LICENSE). Les composants tiers conservent leurs licences respectives.

## Mentions tierces

La visionneuse Pierre Diffs inclut les [ressources Pierre](../assets/pierre-diffs/LICENSE-pierre.txt) et les [polices Geist](../assets/pierre-diffs/LICENSE-geist.txt). Voir [sources des dépendances incluses](../assets/pierre-diffs/licenses/README.md) pour les mentions tierces et les sources de grammaires sous licence MPL. Lorsque vous partagez un rapport HTML, fournissez séparément les mentions applicables et indiquez aux destinataires comment obtenir les sources MPL correspondantes.
