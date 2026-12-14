<p align="center">
  <img src="assets/demo.gif" alt="ARA 431 Vinil em ação: capa quadrada, disco girando e faixas do Lado A e do Lado B" width="820">
</p>

<p align="center">
  <img src="assets/logo.svg" alt="Logo do ARA 431 Vinil" width="180">
</p>

<h1 align="center">ARA 431 · Vinil</h1>

<p align="center"><em>Cada lançamento, um lado do disco.</em></p>

O **Vinil** é um gerador **local** de notas de lançamento (*release notes*).
Ele lê o histórico Git da sua máquina — somente leitura, via `git log` — ou um
arquivo de commits, agrupa as mudanças por tipo (`feat`, `fix`, `docs`, … e
mudanças incompatíveis) e entrega notas em Markdown prontas para colar no
release, com estatísticas da versão e os créditos de quem tocou em cada faixa.

Sem rede, sem conta, sem nuvem: o seu histórico nunca sai da máquina, e o
Vinil **nunca** faz push, tag, commit ou checkout — ele só lê e escreve as
notas que você pedir.

![Interface do Vinil: capa, disco e faixas](assets/print.png)

## O que ele faz

- **Lê um repositório Git local** (`git log`, somente leitura), com intervalo
  por tag/ref (`--desde v1.2.0`), limite de commits e opção de incluir merges.
- **Lê um arquivo de commits**: um por linha, no formato
  `hash|autor|AAAA-MM-DD|assunto` — também aceita só o assunto, ou a saída de
  `git log --oneline`.
- **Agrupa por Conventional Commits**: Novidades, Correções, Desempenho,
  Refatorações, Documentação, Testes, Build, Integração contínua, Estilo,
  Reversões, Tarefas e Outras mudanças — sempre nesta ordem.
- **Destaca mudanças incompatíveis** (`feat!:` ou rodapé `BREAKING CHANGE:`)
  numa seção própria, no topo das notas.
- **Gera Markdown pronto**, com escopos, hashes curtos, autores, créditos e
  estatísticas (por tipo, % de commits convencionais, escopos tocados, período).
- **Interface web em forma de disco**: capa quadrada, disco preto com sulcos
  girando devagar (respeita `prefers-reduced-motion`), Lado A (o que chega),
  Lado B (o que se conserta e se organiza), faixas numeradas e encarte com
  créditos, controles e o Markdown para copiar ou baixar.

## Como rodar

Requer apenas **Python 3.10+** (biblioteca padrão) e, para ler repositórios,
o `git` no PATH. Nada para instalar.

```bash
# demonstração com o exemplo embutido (12 commits sintéticos)
./bin/ara431 demo

# notas de um repositório local, desde a última tag
./bin/ara431 gerar ~/meu-projeto --desde v1.2.0 --versao 1.3.0

# gravando o Markdown em arquivo
./bin/ara431 gerar ~/meu-projeto --desde v1.2.0 --saida NOTAS.md

# a partir de um arquivo de commits
./bin/ara431 gerar exemplo/commits.txt --versao 2.4.0

# estatísticas e grupos em JSON
./bin/ara431 gerar ~/meu-projeto --json

# interface web (somente 127.0.0.1)
./bin/ara431 serve            # http://127.0.0.1:4310

# gráfico SVG dos commits por tipo
./bin/ara431 grafico          # assets/grafico.svg

./bin/ara431 help
```

Também há atalhos no `Makefile`: `make demo`, `make test`, `make serve`,
`make grafico`, `make assets`, `make check`.

### API JSON (local)

| Rota | Método | O que devolve |
|---|---|---|
| `/` | GET | a interface (capa, disco, lados e encarte) |
| `/api/saude` | GET | `{"ok": true, ...}` |
| `/api/exemplo` | GET | notas do exemplo embutido |
| `/api/grafico.svg` | GET | gráfico SVG do exemplo |
| `/api/gerar` | POST | `{"texto"\|"caminho", "versao", "desde"?}` → notas |

Erros seguem o contrato: **400** entrada inválida, **404** rota desconhecida,
**405** método errado — sempre em JSON, com a mensagem em português.

## Valores-âncora do exemplo

O exemplo embutido é determinístico (commits sintéticos; demo e testes não
dependem de nenhum repositório real) e serve de referência:

- Versão **2.4.0** · **12 commits** · **3 autores** (Marina Alves, Rafael
  Costa e Lia Prado, **4 commits cada**) · período **2026-11-03 a 2026-11-20**.
- Por tipo: **Novidades 4 · Correções 3 · Desempenho 1 · Refatorações 1 ·
  Documentação 2 · Tarefas 1**.
- **1 mudança incompatível**: `feat!: remove o formato legado de playlist`.
- **12 de 12 commits convencionais (100%)** · **8 escopos** tocados
  (api, audio, busca, capa, exportacao, indice, nucleo, player).

![Gráfico de commits por tipo](assets/grafico.svg)

O gráfico acima é gerado pelo próprio código (`./bin/ara431 grafico`) e os
testes conferem que ele bate **byte a byte** com `assets/grafico.svg`.

## Privacidade

- Tudo roda na sua máquina: o servidor escuta **somente em 127.0.0.1:4310** e
  nenhum dado é enviado para fora — não há rede, telemetria nem conta.
- A leitura do Git é **somente leitura** (`git log`, `git rev-parse`,
  `git describe`): o Vinil nunca faz push, tag, commit, checkout ou qualquer
  escrita no seu repositório.
- As notas só são gravadas em arquivo quando você pede (`--saida`) ou baixa
  pela interface.

## Limitações

- O agrupamento segue Conventional Commits; assuntos fora do padrão caem em
  "Outras mudanças" (o percentual de convencionais mostra a cobertura).
- A leitura de repositório usa o `git` do sistema e lê até 500 commits por
  padrão (`--limite` ajusta); merges ficam fora, salvo `--incluir-merges`.
- Não há integração com GitHub/GitLab nem publicação automática: o Vinil gera
  o Markdown e você cola onde quiser — de propósito.

## Estrutura

```
bin/ara431            lançador (demo/gerar/serve/grafico/help)
src/vinil/core.py     leitura de commits, agrupamento, estatísticas
src/vinil/report.py   Markdown, resumo de terminal e gráfico SVG
src/vinil/web.py      interface: capa, disco, Lado A/B e encarte
src/vinil/server.py   servidor 127.0.0.1 + API JSON (200/400/404/405)
src/vinil/cli.py      linha de comando
exemplo/commits.txt   os 12 commits sintéticos do exemplo
tests/test_vinil.py   testes (núcleo, CLI, API, gráfico byte a byte)
tools/make_assets.py  gera print.png e demo.gif (820×460, PIL)
assets/               logo.svg, demo.gif, print.png, grafico.svg
```

## Testes

```bash
make test
```

A suíte cobre a classificação de commits, o parser de arquivo, os
valores-âncora do exemplo, a leitura de um repositório Git real criado no
teste, a CLI, a API (200/400/404/405) e o gráfico byte a byte.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
