<!-- markdownlint-disable-next-line MD041 -->
<div align="center">

<img src="../assets/logo.svg" alt="diff-review logo" width="88" height="88">

# diff-review

Revise alterações propostas ou concluídas em um visualizador de diffs, ou compare duas versões de um arquivo ou diretório.

[English](../README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | Português | [Русский](README.ru.md)

[![Tests](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml/badge.svg)](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Viewers](https://img.shields.io/badge/viewers-4%20%2B%20patch%20%2B%20md-indigo.svg)](#visualizadores-e-requisitos)
[![Languages](https://img.shields.io/badge/languages-10-teal.svg)](#idiomas-suportados)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](../LICENSE)

</div>

`diff-review` prepara snapshots verificáveis de `Before` e `After`, abre-os no visualizador escolhido (HTML offline com Pierre Diffs, interface web local com difit, Beyond Compare ou VS Code) e verifica se você editou `After` antes de o agente aplicar as mudanças aprovadas.

## Por que usar?

Revisar edições de vários arquivos diretamente na janela de chat facilita deixar passar diferenças de espaços em branco, renomeações apenas de maiúsculas/minúsculas ou exclusões acidentais.

- As alterações propostas ficam em snapshots temporários de `Before` e `After`, mantendo sua árvore de trabalho intacta até a aprovação.
- `review_after.py` registra um manifesto de `After` antes de exibir o diff e o verifica novamente antes de aplicar as alterações, retornando um patch caso você tenha editado `After` no visualizador.
- As revisões abrem como um único arquivo HTML offline em navegadores desktop ou móveis (Pierre Diffs), em aplicativos locais (`difit`, Beyond Compare, VS Code) ou são exportadas como diff em Markdown por arquivo ou patch Git padrão quando não há visualizador disponível.

## Início rápido

Execute este comando no diretório do seu projeto. A [Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill) requer Node.js 22.20 ou posterior.

```sh
# Escopo de projeto
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review

# Escopo global
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review -g
```

Após a instalação, teste isto em uma nova sessão:

> Use diff-review para me mostrar as alterações propostas. Aguarde minha aprovação antes de aplicá-las.

### Instruções de instalação para agentes

1. Identifique o projeto e o cliente de destino. Instale no escopo de projeto, a menos que o usuário solicite outro escopo.
2. Se o destino já tiver uma cópia, verifique primeiro o conteúdo e a origem. Execute o comando abaixo no projeto de destino, substituindo `<client-id>` pelo identificador do cliente (por exemplo, `codex`). Adicione `--global` para instalação em nível de usuário.

   ```sh
   npx skills add https://github.com/ichenpipi/diff-review --skill diff-review --agent "<client-id>" --yes
   ```

3. Para instalação manual, copie o diretório completo da skill conforme [Instalação manual](#instalação-manual).
4. Verifique se o caminho instalado contém `SKILL.md`, `LICENSE`, `scripts/`, `references/` e `assets/`. Siga [Verificar a instalação](#verificar-a-instalação) em uma nova sessão e informe o caminho instalado e o resultado.

### Instalação manual

Baixe o código-fonte do repositório e copie os arquivos extraídos para um diretório `diff-review` compatível com o seu cliente. Mantenha `SKILL.md`, `LICENSE`, `scripts/`, `references/` e `assets/` juntos. Esta skill segue a [especificação Agent Skills](https://agentskills.io/specification).

| Cliente | Diretório de skills do projeto |
| :--- | :--- |
| Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI, Antigravity | `.agents/skills/diff-review/` |
| Claude Code | `.claude/skills/diff-review/` |
| GitHub Copilot no VS Code | `.github/skills/diff-review/` |
| Cline | `.cline/skills/diff-review/` |
| Windsurf | `.windsurf/skills/diff-review/` |
| OpenClaw | `skills/diff-review/` no workspace do agente |
| Qwen Code | `.qwen/skills/diff-review/` |
| Trae | `.trae/skills/diff-review/` |

Para outros clientes e diretórios globais, consulte a documentação do seu cliente: [Referência de diretórios de clientes](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [Locais de skills no VS Code](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

### Verificar a instalação

Abra uma nova sessão no seu cliente e peça para usar `diff-review` na comparação de dois arquivos com conteúdos diferentes. Confirme que o cliente carrega a skill e exibe as diferenças esperadas.

## Visualizadores e requisitos

Os scripts Python exigem apenas Python 3.8 ou posterior com a biblioteca padrão. Use `python3` ou `py -3` no lugar de `python` conforme o seu sistema.

| Visualizador ou saída | `--viewer` | Requisitos adicionais |
| :--- | :--- | :--- |
| [Pierre Diffs](../references/pierre-diffs.md) | `pierre-diffs` | Git, Node.js 22+ e npm. Abre um relatório HTML offline em arquivo único no navegador. |
| [difit](../references/difit.md) | `difit` | Git, Node.js 22.12+, npm e um navegador capaz de acessar `127.0.0.1`. |
| [Beyond Compare](../references/beyond-compare.md) | `beyond-compare` | Beyond Compare instalado e sessão desktop. |
| [VS Code](../references/vscode.md) | `vscode` | VS Code 1.96+ instalado e sessão desktop (use uma versão não Snap no Linux). |
| [Exportar patch](../SKILL.md#export-a-patch-without-a-viewer) | `--patch-file` | Git. |
| [Exportar diff em Markdown](../SKILL.md#export-a-markdown-diff-without-a-viewer) | `--markdown-file` | Git. Suporta `--title` e `--exact-eol`, e gera um diff unificado por arquivo. |

Para pré-instalar os pacotes npm de um visualizador web, execute o comando `npm ci` do respectivo guia no diretório da skill. Se faltarem pacotes durante o uso, o agente segue o guia e tenta novamente. Aplicativos desktop e runtimes são usados a partir das instalações já existentes no sistema. Em ambientes que encerram processos filhos ao terminar um comando, passe `--no-open` (e opcionalmente `--output`) ao Pierre Diffs para gerar apenas o HTML offline, use `--wait` com `difit`, Beyond Compare ou VS Code em uma tarefa em segundo plano do host, ou exporte diretamente como diff em Markdown ou patch Git.

## Idiomas suportados

Tanto a documentação quanto o relatório HTML offline do Pierre Diffs suportam 10 idiomas:

`en` (padrão), `zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, `ru`

Passe `--language <code>` ao gerar um relatório Pierre Diffs ou alterne o idioma diretamente no menu de configurações de exibição do relatório. Apelidos e códigos regionais comuns (`zh`, `zh-HK`, `zh-Hant`, `ja-JP`, `ko-KR`, `pt-BR`, `en-GB`, etc.) são normalizados automaticamente.

## Compartilhar uma revisão

Para revisão offline ou no celular, peça um relatório HTML do Pierre Diffs:

> Use diff-review para comparar `before.txt` e `after.txt` e gerar um relatório HTML offline.

Antes de compartilhar o arquivo HTML, confira o que ele contém:

- Por padrão, o relatório incorpora cópias completas dos menores arquivos alterados (até 1 MiB de contexto completo dentro de um limite total de 4 MiB). Use `--diff-only` para manter apenas o diff e o contexto padrão, ou `--include-full-files` para incorporar todos os arquivos de texto alterados.
- Use `--no-open` para gerar o HTML offline sem abrir o navegador e `--output "review.html"` para gravar em um arquivo específico fora dos dois snapshots (não sobrescreve arquivos existentes por padrão; adicione `--overwrite` para substituir um arquivo comum existente).
- Passar `--original-path` ativa a cópia dos caminhos absolutos originais, gravando esse caminho local no HTML.
- Quando há mudanças de fim de linha entre CRLF e LF, Pierre Diffs, difit e a exportação em Markdown recolhem por padrão o ruído exclusivo de finais de linha e destacam cada transição nos selos de cabeçalho, nas estatísticas laterais e na saída JSON (`eol_changes`). Use o botão **Ignorar finais de linha** nas configurações do Pierre Diffs ou passe `--exact-eol` na CLI para ver diferenças exatas byte a byte; `--patch-file` gera sempre um patch Git exato byte a byte.
- Consulte o [guia do Pierre Diffs](../references/pierre-diffs.md) para todos os controles e limites.

Para exportar um patch Git padrão ou um diff em Markdown por arquivo, grave-o em um arquivo fora dos dois snapshots (não sobrescreve arquivos existentes por padrão; adicione `--overwrite` para substituir um arquivo comum existente):

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --patch-file "review.patch"
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --markdown-file "review.md" --title "Review"
```

O script retorna em JSON o caminho do arquivo, a contagem de arquivos alterados e de adições e remoções (além de `eol_changes` quando houver mudança de finais de linha). Veja [SKILL.md](../SKILL.md) para o fluxo completo do agente.

## Estrutura do repositório

```text
diff-review/
├── SKILL.md                    # Instruções da skill para o agente
├── README.md                   # Documentação em inglês
├── docs/                       # READMEs traduzidos (9 idiomas)
├── references/                 # Guias por visualizador (EN, zh-CN) e referência de argumentos e modos
├── scripts/                    # Scripts Python 3.8+ de inicialização, snapshots, patches e exportação Markdown
├── tests/                      # Suíte de testes automatizados de Python, documentação e Pierre Diffs
└── assets/
    ├── logo.svg / logo.png     # Ícones da skill
    ├── pierre-diffs/           # Modelo HTML offline, interface, idiomas e licenças
    ├── difit/                  # Manifesto npm e lockfile do difit
    └── vscode-review/          # Extensão temporária de diff/changes para VS Code
```

## Executar testes

```sh
python -B -m unittest discover -s tests -v
```

Para incluir os testes de renderização em Node.js do Pierre Diffs, execute antes `npm ci --ignore-scripts --prefix assets/pierre-diffs`.

## Licença

O código original e a documentação do projeto estão disponíveis sob a [Licença MIT](../LICENSE). Componentes de terceiros mantêm suas próprias licenças.

## Avisos de terceiros

O visualizador Pierre Diffs inclui [recursos Pierre](../assets/pierre-diffs/LICENSE-pierre.txt) e [fontes Geist](../assets/pierre-diffs/LICENSE-geist.txt). Consulte [fontes de dependências empacotadas](../assets/pierre-diffs/licenses/README.md) para avisos de terceiros e arquivos-fonte de gramáticas sob licença MPL. Ao compartilhar um relatório HTML, forneça separadamente os avisos aplicáveis e informe aos destinatários como obter as fontes MPL correspondentes.
