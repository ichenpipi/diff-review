# Third-party license sources for offline reports

Offline reports bundle the following third-party resources. Their licenses and notices are distributed with the skill directory. When sharing an HTML report, provide the applicable notices separately.

| Resource | Pinned version / source | Licenses and notices |
| --- | --- | --- |
| TextMate grammars | [`tm-grammars@1.32.22`](https://registry.npmjs.org/tm-grammars/1.32.22) | [Package license](LICENSE-textmate.txt), [Grammar notices](NOTICE-tm-grammars-1.32.22.txt) |
| TextMate themes | [`tm-themes@1.12.12`](https://registry.npmjs.org/tm-themes/1.12.12) | [Package license](LICENSE-textmate.txt), [Theme notices](NOTICE-tm-themes-1.12.12.txt) |
| GLSL grammar | [shader-validator GLSL grammar](https://github.com/antaalt/shader-validator/blob/41c85da5c3a0fbdcbe87d3347583dabe59608b52/syntaxes/glsl.tmLanguage.json) | [MIT License](LICENSE-glsl-shader-validator.txt); grammar JSON vendored verbatim from this commit |
| Aurora palette | [Raj Joshi's Zed Aurora](https://github.com/iamrajjoshi/aurora/blob/83477d4b4abc4aeca9465d9b1b56409e2cd6da97/themes/aurora.json) | [MIT License](LICENSE-aurora.txt); ported to TextMate format |
| Oniguruma WebAssembly | [`vscode-oniguruma@1.7.0`](https://registry.npmjs.org/vscode-oniguruma/1.7.0) | [Bindings license](LICENSE-vscode-oniguruma-1.7.0.txt), [Oniguruma notice](NOTICE-vscode-oniguruma-1.7.0.txt) |

Versions are pinned from the [Shiki v4.6.0 lockfile](https://github.com/shikijs/shiki/blob/v4.6.0/pnpm-lock.yaml). The skill keeps the original license texts from the npm packages above. The grammar and theme NOTICE files cover the content distributed with reports: the grammar notice omits the GPL-3.0 entries for Ada, Gnuplot, Nginx, Org, and Racket (which render as plain text), and the theme notice omits the `aurora-x.json` section replaced by Aurora. Redistribution terms for the pinned versions of APL, DAX, Dream Maker, and Tcl have not been confirmed, so those files also render as plain text. When updating Shiki, re-verify the source versions against the new lockfile and update these files accordingly.

Verified pinned-version sources and license texts beyond the upstream grammar NOTICE are recorded in [supplemental grammar notices](NOTICE-tm-grammars-supplement.txt). Offline reports use the GLSL grammar listed above consistently, including GLSL embedded inside grammars such as C++.

## MPL-licensed grammar sources

The table below links to the MPL-2.0 licenses, the pinned upstream source files, and the grammar sources packaged by `tm-grammars` 1.32.22. Shiki's Terraform module adds language aliases on top of that JSON. When sharing a report that embeds these grammars, tell recipients how to obtain the corresponding source files.

| Grammar | Upstream source | Local source copies | License |
| --- | --- | --- | --- |
| HCL | [Pinned commit](https://github.com/hashicorp/syntax/blob/2ec7cd10c9d6134e836bf85eb0f5aa010512bff4/syntaxes/hcl.tmGrammar.json) | [Upstream JSON](mpl-grammar-sources/hcl-upstream.json) · [tm-grammars JSON](mpl-grammar-sources/hcl-tm-grammars.json) | [MPL-2.0](mpl-grammar-sources/LICENSE-hashicorp-syntax.txt) |
| Terraform | [Pinned commit](https://github.com/hashicorp/syntax/blob/cc2b4d4fe389f14b8a13937f4e0d7b2811b57588/syntaxes/terraform.tmGrammar.json) | [Upstream JSON](mpl-grammar-sources/terraform-upstream.json) · [tm-grammars JSON](mpl-grammar-sources/terraform-tm-grammars.json) | [MPL-2.0](mpl-grammar-sources/LICENSE-hashicorp-syntax.txt) |
| BIRD 2 | [Pinned commit](https://github.com/bird-chinese-community/BIRD-tm-language-grammar/blob/42fec06af41a569aa4c7d055ed9751603354b5e4/grammars/bird2.tmLanguage.json) | [Upstream JSON](mpl-grammar-sources/bird2-upstream.json) · [tm-grammars JSON](mpl-grammar-sources/bird2-tm-grammars.json) | [MPL-2.0](mpl-grammar-sources/LICENSE-bird2-grammar.txt) |

## Other pinned-version licenses

- Apex uses the [pinned Salesforce license](https://github.com/forcedotcom/apex-tmLanguage/blob/611becc66c4553876ac6fd0287f57135581e2e59/LICENSE), which lists the 3-Clause BSD license for modifications and items not otherwise marked ([bundled copy](LICENSE-apex-tmlanguage.txt)).
- Wolfram uses the [pinned Wolfram Research license](https://github.com/WolframResearch/vscode-wolfram/blob/8b55fb1724d971a303120b3f5b981d654c308c59/LICENSE) ([bundled copy](LICENSE-wolfram-grammar.txt)).

Notices for adapted DiffsHub code, Pierre Icons, and Geist fonts are in the [Pierre license](../LICENSE-pierre.txt) and [Geist license](../LICENSE-geist.txt).
