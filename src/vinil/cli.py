"""CLI do ARA 431 Vinil: demo, gerar, serve, grafico, help."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from . import __version__
from .core import (VERSAO_EXEMPLO, agrupar, exemplo, ler_fonte, ultima_tag)
from .report import grafico_svg, markdown, resumo_terminal
from .server import PORTA_PADRAO, serve

RAIZ = Path(__file__).resolve().parents[2]

HELP = """ARA 431 Vinil — cada lançamento, um lado do disco.

Gerador local de notas de lançamento (release notes): lê o histórico Git
da sua máquina (somente leitura) ou um arquivo de commits, agrupa por tipo
(feat/fix/docs/… e mudanças incompatíveis) e gera Markdown pronto.
Sem rede. Nunca faz push, tag, commit ou checkout.

Uso:
  bin/ara431 demo                  Notas do exemplo embutido (determinístico)
  bin/ara431 gerar <repo|arquivo>  Gera as notas de um repositório Git local
                                   ou de um arquivo de commits
      --versao X                   Rótulo da versão (padrão: última tag,
                                   ou "sem-versão")
      --desde REF                  Só commits depois de REF (ex.: uma tag)
      --ate REF                    Até REF (padrão: HEAD)
      --limite N                   Máximo de commits lidos (padrão: 500)
      --incluir-merges             Inclui commits de merge (padrão: fora)
      --saida arquivo.md           Grava o Markdown em arquivo (padrão: tela)
      --json                       Estatísticas e grupos em JSON
  bin/ara431 serve [--port N]      Interface web em 127.0.0.1:4310
  bin/ara431 grafico [saida]       Gráfico SVG (padrão: assets/grafico.svg)
  bin/ara431 help                  Esta ajuda

Arquivo de commits: um por linha, "hash|autor|AAAA-MM-DD|assunto"
(também aceita só o assunto, ou a saída de "git log --oneline").
Assuntos em Conventional Commits: feat(escopo)!: descrição.
"""


def _opcao(args: list[str], nome: str, padrao: str = "") -> str:
    if nome in args:
        idx = args.index(nome)
        if idx + 1 < len(args):
            return args[idx + 1]
    return padrao


def _gerar(args: list[str]) -> int:
    com_valor = {"--versao", "--desde", "--ate", "--limite", "--saida"}
    posicional: list[str] = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in com_valor:
            i += 2
        elif arg.startswith("--"):
            i += 1
        else:
            posicional.append(arg)
            i += 1
    if len(posicional) != 1:
        print("uso: bin/ara431 gerar <repo|arquivo> [--versao X] "
              "[--desde REF] [--saida arquivo.md] [--json]", file=sys.stderr)
        return 2
    caminho = Path(posicional[0]).expanduser()
    try:
        limite = int(_opcao(args, "--limite", "500"))
    except ValueError:
        print("--limite precisa ser um número inteiro", file=sys.stderr)
        return 2
    try:
        commits = ler_fonte(
            caminho,
            desde=_opcao(args, "--desde"),
            ate=_opcao(args, "--ate", "HEAD"),
            limite=limite,
            incluir_merges="--incluir-merges" in args,
        )
    except ValueError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 1
    versao = _opcao(args, "--versao")
    if not versao and caminho.is_dir():
        versao = ultima_tag(caminho).lstrip("v")
    notas = agrupar(commits, versao or "sem-versão")

    if "--json" in args:
        from .server import payload
        print(json.dumps(payload(notas), ensure_ascii=False, indent=2))
        return 0
    texto = markdown(notas)
    saida = _opcao(args, "--saida")
    if saida:
        Path(saida).expanduser().write_text(texto, encoding="utf-8")
        print(resumo_terminal(notas, "Vinil — notas geradas"), end="")
        print(f"Markdown gravado em {saida}")
    else:
        print(texto, end="")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in {"help", "-h", "--help"}:
        print(HELP)
        return 0
    cmd, rest = args[0], args[1:]

    if cmd == "demo":
        notas = agrupar(exemplo(), VERSAO_EXEMPLO)
        print(resumo_terminal(
            notas, "Vinil — demo (exemplo embutido, 12 commits sintéticos)"),
            end="")
        print(markdown(notas), end="")
        return 0

    if cmd == "gerar":
        return _gerar(rest)

    if cmd == "serve":
        porta = PORTA_PADRAO
        if "--port" in rest:
            try:
                porta = int(rest[rest.index("--port") + 1])
            except (IndexError, ValueError):
                print("uso: bin/ara431 serve [--port N]", file=sys.stderr)
                return 2
        serve(porta)
        return 0

    if cmd == "grafico":
        saida = Path(rest[0]) if rest else RAIZ / "assets" / "grafico.svg"
        saida.parent.mkdir(parents=True, exist_ok=True)
        saida.write_text(grafico_svg(agrupar(exemplo(), VERSAO_EXEMPLO)),
                         encoding="utf-8")
        print(f"gráfico escrito em {saida}")
        return 0

    if cmd in {"--version", "version"}:
        print(f"ara431-vinil {__version__}")
        return 0

    print(f"comando desconhecido: {cmd}\n\n{HELP}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
