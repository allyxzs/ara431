"""Núcleo do Vinil: leitura de commits, agrupamento e estatísticas.

Duas fontes, ambas locais:
  1. um repositório Git na máquina — lido com ``git log``/``git rev-parse``
     (somente leitura; o Vinil nunca faz push, tag, commit ou checkout);
  2. um arquivo de texto com um commit por linha, no formato
     ``hash|autor|AAAA-MM-DD|assunto`` (ou só o assunto, um por linha).

Os assuntos seguem Conventional Commits (``feat(escopo)!: descrição``).
O ``!`` ou um rodapé ``BREAKING CHANGE:`` marca mudança incompatível.
"""

from __future__ import annotations

import os
import re
import subprocess
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

# Ordem fixa das seções nas notas (determinística, independente da entrada).
TIPOS: list[tuple[str, str]] = [
    ("feat", "Novidades"),
    ("fix", "Correções"),
    ("perf", "Desempenho"),
    ("refactor", "Refatorações"),
    ("docs", "Documentação"),
    ("test", "Testes"),
    ("build", "Build"),
    ("ci", "Integração contínua"),
    ("style", "Estilo"),
    ("revert", "Reversões"),
    ("chore", "Tarefas"),
    ("outros", "Outras mudanças"),
]
ROTULOS = dict(TIPOS)
TIPOS_CONHECIDOS = {tipo for tipo, _ in TIPOS} - {"outros"}

_RE_CONVENCIONAL = re.compile(
    r"^(?P<tipo>[A-Za-z]+)(?:\((?P<escopo>[^)]+)\))?(?P<bang>!)?:\s+(?P<descricao>.+)$"
)
_RE_ONELINE = re.compile(r"^(?P<hash>[0-9a-f]{7,40})\s+(?P<assunto>.+)$")
_RE_BREAKING = re.compile(r"^BREAKING[ -]CHANGE:\s*(?P<detalhe>.*)$", re.IGNORECASE)
_RE_REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-/]*$")


@dataclass
class Commit:
    hash: str
    autor: str
    data: str  # AAAA-MM-DD ou "" quando desconhecida
    assunto: str
    tipo: str = "outros"
    escopo: str = ""
    breaking: bool = False
    descricao: str = ""
    detalhe_breaking: str = ""

    def __post_init__(self) -> None:
        if not self.descricao:
            self._classificar()

    def _classificar(self) -> None:
        m = _RE_CONVENCIONAL.match(self.assunto.strip())
        if m and m.group("tipo").lower() in TIPOS_CONHECIDOS:
            self.tipo = m.group("tipo").lower()
            self.escopo = (m.group("escopo") or "").strip()
            self.descricao = m.group("descricao").strip()
            if m.group("bang"):
                self.breaking = True
        else:
            self.tipo = "outros"
            self.descricao = self.assunto.strip()
        if "BREAKING CHANGE" in self.assunto.upper() or \
                "BREAKING-CHANGE" in self.assunto.upper():
            self.breaking = True

    @property
    def hash_curto(self) -> str:
        return self.hash[:7] if self.hash else ""

    def to_dict(self) -> dict:
        return {
            "hash": self.hash,
            "hash_curto": self.hash_curto,
            "autor": self.autor,
            "data": self.data,
            "assunto": self.assunto,
            "tipo": self.tipo,
            "rotulo": ROTULOS[self.tipo],
            "escopo": self.escopo,
            "breaking": self.breaking,
            "descricao": self.descricao,
            "detalhe_breaking": self.detalhe_breaking,
        }


# --------------------------------------------------------------------------
# Exemplo embutido determinístico (commits sintéticos; demo e testes não
# dependem de nenhum repositório real).
# --------------------------------------------------------------------------

VERSAO_EXEMPLO = "2.4.0"

_EXEMPLO_BRUTO: list[tuple[str, str, str, str]] = [
    ("a1b2c3d4e5f6", "Marina Alves", "2026-11-03",
     "feat(player): adiciona fila de reprodução"),
    ("b2c3d4e5f6a1", "Rafael Costa", "2026-11-05",
     "feat(busca): busca por artista e álbum"),
    ("c3d4e5f6a1b2", "Marina Alves", "2026-11-08",
     "feat(exportacao): exporta as notas em Markdown"),
    ("d4e5f6a1b2c3", "Lia Prado", "2026-11-10",
     "feat!: remove o formato legado de playlist"),
    ("e5f6a1b2c3d4", "Rafael Costa", "2026-11-11",
     "fix(audio): corrige o estalo ao trocar de faixa"),
    ("f6a1b2c3d4e5", "Lia Prado", "2026-11-12",
     "fix(capa): ajusta a proporção da capa quadrada"),
    ("a7b8c9d0e1f2", "Marina Alves", "2026-11-14",
     "fix(api): retorna 400 para entrada inválida"),
    ("b8c9d0e1f2a3", "Rafael Costa", "2026-11-15",
     "perf(indice): acelera a indexação da biblioteca"),
    ("c9d0e1f2a3b4", "Lia Prado", "2026-11-16",
     "refactor(nucleo): separa o parser de commits"),
    ("d0e1f2a3b4c5", "Marina Alves", "2026-11-18",
     "docs: documenta o formato do arquivo de commits"),
    ("e1f2a3b4c5d6", "Lia Prado", "2026-11-19",
     "docs: adiciona o guia de privacidade local"),
    ("f2a3b4c5d6e7", "Rafael Costa", "2026-11-20",
     "chore: atualiza o Makefile de testes"),
]


def exemplo() -> list[Commit]:
    """Os 12 commits sintéticos do exemplo (cópia nova a cada chamada)."""
    return [Commit(h, autor, data, assunto)
            for h, autor, data, assunto in _EXEMPLO_BRUTO]


def exemplo_texto() -> str:
    """O exemplo no formato de arquivo de commits (para a interface)."""
    return "\n".join(f"{h}|{autor}|{data}|{assunto}"
                     for h, autor, data, assunto in _EXEMPLO_BRUTO)


# --------------------------------------------------------------------------
# Arquivo de commits
# --------------------------------------------------------------------------

def parse_texto(texto: str) -> list[Commit]:
    """Interpreta o texto de um arquivo de commits.

    Formatos aceitos, um commit por linha:
      ``hash|autor|AAAA-MM-DD|assunto``
      ``autor|AAAA-MM-DD|assunto``
      ``hash assunto``  (saída de ``git log --oneline``)
      ``assunto``       (só o assunto)
    Linhas em branco e comentários (``#``) são ignorados. Uma linha
    ``BREAKING CHANGE: detalhe`` marca o commit anterior como incompatível.
    """
    commits: list[Commit] = []
    for linha_bruta in texto.splitlines():
        linha = linha_bruta.strip()
        if not linha or linha.startswith("#"):
            continue
        m_break = _RE_BREAKING.match(linha)
        if m_break:
            if commits:
                commits[-1].breaking = True
                commits[-1].detalhe_breaking = m_break.group("detalhe").strip()
            continue
        if "|" in linha:
            partes = [p.strip() for p in linha.split("|", 3)]
            if len(partes) == 4:
                hash_, autor, data, assunto = partes
            elif len(partes) == 3:
                hash_, autor, data, assunto = "", partes[0], partes[1], partes[2]
            else:
                raise ValueError(f"linha de commit inválida: {linha!r}")
            if not assunto:
                raise ValueError(f"commit sem assunto: {linha!r}")
            commits.append(Commit(hash_, autor or "autor desconhecido",
                                  data, assunto))
            continue
        m_one = _RE_ONELINE.match(linha)
        if m_one and _RE_CONVENCIONAL.match(m_one.group("assunto")):
            commits.append(Commit(m_one.group("hash"), "autor desconhecido",
                                  "", m_one.group("assunto")))
        else:
            commits.append(Commit("", "autor desconhecido", "", linha))
    if not commits:
        raise ValueError("nenhum commit encontrado no texto")
    return commits


def ler_arquivo(caminho: Path) -> list[Commit]:
    try:
        texto = caminho.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"não consegui ler {caminho}: {exc.strerror or exc}")
    return parse_texto(texto)


# --------------------------------------------------------------------------
# Repositório Git local (somente leitura)
# --------------------------------------------------------------------------

def _git(repo: Path, *args: str) -> str:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", LC_ALL="C")
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True, text=True, timeout=30, env=env,
        )
    except FileNotFoundError:
        raise ValueError("git não encontrado no PATH")
    except subprocess.TimeoutExpired:
        raise ValueError("o git demorou demais para responder (30 s)")
    if proc.returncode != 0:
        detalhe = (proc.stderr or proc.stdout).strip().splitlines()
        raise ValueError(detalhe[0] if detalhe else "falha ao ler o repositório")
    return proc.stdout


def _validar_ref(ref: str, nome: str) -> str:
    if not _RE_REF.match(ref) or ".." in ref:
        raise ValueError(f"{nome} inválido: {ref!r}")
    return ref


def eh_repositorio(caminho: Path) -> bool:
    return caminho.is_dir() and (caminho / ".git").exists()


def ler_repositorio(repo: Path, desde: str = "", ate: str = "HEAD",
                    limite: int = 500, incluir_merges: bool = False) -> list[Commit]:
    """Lê commits com ``git log`` (somente leitura; nada é alterado)."""
    if not repo.is_dir():
        raise ValueError(f"pasta não encontrada: {repo}")
    _git(repo, "rev-parse", "--git-dir")  # confirma que é um repositório
    _validar_ref(ate, "referência final")
    intervalo = ate
    if desde:
        _validar_ref(desde, "referência inicial")
        intervalo = f"{desde}..{ate}"
    args = ["log", "--date=short", f"--max-count={max(1, limite)}",
            "--format=%H%x1f%an%x1f%ad%x1f%s%x1f%b%x1e"]
    if not incluir_merges:
        args.append("--no-merges")
    args.append(intervalo)
    saida = _git(repo, *args)
    commits: list[Commit] = []
    for registro in saida.split("\x1e"):
        registro = registro.strip("\n")
        if not registro.strip():
            continue
        campos = registro.split("\x1f", 4)
        if len(campos) < 4:
            continue
        hash_, autor, data, assunto = (c.strip() for c in campos[:4])
        corpo = campos[4] if len(campos) > 4 else ""
        commit = Commit(hash_, autor or "autor desconhecido", data, assunto)
        for linha in corpo.splitlines():
            m = _RE_BREAKING.match(linha.strip())
            if m:
                commit.breaking = True
                commit.detalhe_breaking = m.group("detalhe").strip()
        commits.append(commit)
    if not commits:
        raise ValueError("nenhum commit no intervalo pedido")
    return commits


def ultima_tag(repo: Path) -> str:
    """Tag mais recente alcançável de HEAD, ou "" se não houver."""
    try:
        return _git(repo, "describe", "--tags", "--abbrev=0").strip()
    except ValueError:
        return ""


def ler_fonte(caminho: Path, desde: str = "", ate: str = "HEAD",
              limite: int = 500, incluir_merges: bool = False) -> list[Commit]:
    """Despacha: pasta com .git → histórico; arquivo → lista de commits."""
    if caminho.is_dir():
        return ler_repositorio(caminho, desde, ate, limite, incluir_merges)
    if caminho.is_file():
        return ler_arquivo(caminho)
    raise ValueError(f"caminho não encontrado: {caminho}")


# --------------------------------------------------------------------------
# Agrupamento e estatísticas
# --------------------------------------------------------------------------

@dataclass
class Notas:
    versao: str
    commits: list[Commit]
    grupos: list[tuple[str, str, list[Commit]]] = field(default_factory=list)
    breaking: list[Commit] = field(default_factory=list)
    autores: list[tuple[str, int]] = field(default_factory=list)
    estatisticas: dict = field(default_factory=dict)


def agrupar(commits: list[Commit], versao: str) -> Notas:
    """Agrupa por tipo (ordem fixa), separa breaking e calcula estatísticas."""
    if not commits:
        raise ValueError("nenhum commit para gerar as notas")
    por_tipo: dict[str, list[Commit]] = {tipo: [] for tipo, _ in TIPOS}
    for commit in commits:
        por_tipo[commit.tipo].append(commit)
    grupos = [(tipo, rotulo, por_tipo[tipo]) for tipo, rotulo in TIPOS
              if por_tipo[tipo]]
    breaking = [c for c in commits if c.breaking]
    contagem_autores = Counter(c.autor for c in commits)
    autores = sorted(contagem_autores.items(), key=lambda kv: (-kv[1], kv[0]))
    datas = sorted(c.data for c in commits if c.data)
    convencionais = sum(1 for c in commits if c.tipo != "outros")
    escopos = sorted({c.escopo for c in commits if c.escopo})
    estatisticas = {
        "total_commits": len(commits),
        "total_autores": len(autores),
        "por_tipo": {tipo: len(por_tipo[tipo]) for tipo, _ in TIPOS
                     if por_tipo[tipo]},
        "breaking": len(breaking),
        "convencionais": convencionais,
        "percentual_convencional": round(100 * convencionais / len(commits), 1),
        "escopos": escopos,
        "periodo": [datas[0], datas[-1]] if datas else [],
    }
    return Notas(versao=versao, commits=commits, grupos=grupos,
                 breaking=breaking, autores=autores,
                 estatisticas=estatisticas)
