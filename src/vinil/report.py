"""Saídas do Vinil: notas em Markdown, resumo de terminal e gráfico SVG."""

from __future__ import annotations

import html

from .core import Commit, Notas, ROTULOS


def _linha_commit(commit: Commit) -> str:
    partes = []
    if commit.escopo:
        partes.append(f"**{commit.escopo}:**")
    partes.append(commit.descricao)
    texto = " ".join(partes)
    if commit.hash_curto:
        texto += f" (`{commit.hash_curto}`)"
    if commit.autor and commit.autor != "autor desconhecido":
        texto += f" — {commit.autor}"
    return f"- {texto}"


def markdown(notas: Notas) -> str:
    """Notas de lançamento em Markdown, prontas para colar no release."""
    est = notas.estatisticas
    linhas: list[str] = [f"# Notas da versão {notas.versao}", ""]
    resumo = f"{est['total_commits']} commits · {est['total_autores']} autores"
    if est["periodo"]:
        resumo += f" · {est['periodo'][0]} a {est['periodo'][-1]}"
    linhas += [f"> {resumo}", ""]

    if notas.breaking:
        linhas += ["## ⚠ Mudanças incompatíveis", ""]
        for commit in notas.breaking:
            linhas.append(_linha_commit(commit))
            if commit.detalhe_breaking:
                linhas.append(f"  - {commit.detalhe_breaking}")
        linhas.append("")

    for _tipo, rotulo, commits in notas.grupos:
        linhas += [f"## {rotulo}", ""]
        linhas += [_linha_commit(c) for c in commits]
        linhas.append("")

    linhas += ["## Créditos", ""]
    for autor, n in notas.autores:
        linhas.append(f"- {autor} — {n} {'commit' if n == 1 else 'commits'}")
    linhas += ["", "## Estatísticas da versão", ""]
    por_tipo = " · ".join(f"{ROTULOS[t]}: {n}"
                           for t, n in est["por_tipo"].items())
    linhas.append(f"- Por tipo: {por_tipo}")
    linhas.append(f"- Mudanças incompatíveis: {est['breaking']}")
    linhas.append(
        f"- Commits convencionais: {est['convencionais']} de "
        f"{est['total_commits']} ({est['percentual_convencional']}%)")
    if est["escopos"]:
        linhas.append(f"- Escopos tocados: {', '.join(est['escopos'])}")
    linhas += ["", "---", "",
               "_Gerado localmente pelo ARA 431 Vinil — sem rede, sem push, "
               "sem tag._", ""]
    return "\n".join(linhas)


def resumo_terminal(notas: Notas, titulo: str) -> str:
    est = notas.estatisticas
    linhas = [titulo, "=" * len(titulo), ""]
    linhas.append(f"Versão: {notas.versao}")
    linhas.append(f"Commits: {est['total_commits']} · "
                  f"autores: {est['total_autores']} · "
                  f"incompatíveis: {est['breaking']}")
    if est["periodo"]:
        linhas.append(f"Período: {est['periodo'][0]} a {est['periodo'][-1]}")
    linhas.append("")
    faixa = 0
    for _tipo, rotulo, commits in notas.grupos:
        linhas.append(f"{rotulo} ({len(commits)})")
        for commit in commits:
            faixa += 1
            marca = " [BREAKING]" if commit.breaking else ""
            escopo = f"({commit.escopo}) " if commit.escopo else ""
            linhas.append(f"  {faixa:>2}. {escopo}{commit.descricao}{marca}")
        linhas.append("")
    linhas.append("Créditos: " + ", ".join(f"{a} ({n})" for a, n in notas.autores))
    linhas.append("")
    return "\n".join(linhas)


def grafico_svg(notas: Notas) -> str:
    """Gráfico SVG determinístico: commits por tipo, com o disco ao lado."""
    itens = [(ROTULOS[t], n) for t, n in notas.estatisticas["por_tipo"].items()]
    maior = max(n for _r, n in itens)
    largura, altura = 820, 120 + 44 * len(itens)
    x0, largura_max = 300, 420
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" '
        f'height="{altura}" viewBox="0 0 {largura} {altura}" '
        f'font-family="Georgia, serif">',
        f'<rect width="{largura}" height="{altura}" fill="#f4ead8"/>',
        # o disco: círculos concêntricos dos sulcos + rótulo central
        f'<circle cx="130" cy="{altura // 2}" r="104" fill="#171512"/>',
    ]
    for r in range(96, 44, -8):
        partes.append(
            f'<circle cx="130" cy="{altura // 2}" r="{r}" fill="none" '
            f'stroke="#2c2822" stroke-width="2"/>')
    partes += [
        f'<circle cx="130" cy="{altura // 2}" r="42" fill="#c8502e"/>',
        f'<circle cx="130" cy="{altura // 2}" r="7" fill="#f4ead8"/>',
        f'<text x="130" y="{altura // 2 - 12}" text-anchor="middle" '
        f'font-size="15" fill="#f4ead8" font-weight="bold">VINIL</text>',
        f'<text x="130" y="{altura // 2 + 24}" text-anchor="middle" '
        f'font-size="13" fill="#f4ead8">v{html.escape(notas.versao)}</text>',
        f'<text x="{x0}" y="52" font-size="24" fill="#241d14" '
        f'font-weight="bold">Commits por tipo — versão '
        f'{html.escape(notas.versao)}</text>',
        f'<text x="{x0}" y="78" font-size="14" fill="#6b5d45">'
        f'{notas.estatisticas["total_commits"]} commits · '
        f'{notas.estatisticas["total_autores"]} autores · '
        f'{notas.estatisticas["breaking"]} incompatível(is)</text>',
    ]
    y = 118
    for rotulo, n in itens:
        w = round(largura_max * n / maior, 1)
        partes.append(
            f'<text x="{x0 - 12}" y="{y + 17}" text-anchor="end" '
            f'font-size="15" fill="#241d14">{html.escape(rotulo)}</text>')
        partes.append(
            f'<rect x="{x0}" y="{y}" width="{w}" height="24" rx="3" '
            f'fill="#c8502e"/>')
        partes.append(
            f'<text x="{x0 + w + 10}" y="{y + 17}" font-size="15" '
            f'fill="#241d14" font-weight="bold">{n}</text>')
        y += 44
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
