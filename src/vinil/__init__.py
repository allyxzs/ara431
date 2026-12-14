"""ARA 431 Vinil — gerador local de notas de lançamento (release notes).

Lê o histórico Git local (somente leitura, via git CLI) ou um arquivo de
commits, agrupa por tipo (feat/fix/docs/… e mudanças incompatíveis) e gera
notas em Markdown prontas para publicar — sem rede, sem push, sem tag.
"""

__version__ = "1.0.0"
