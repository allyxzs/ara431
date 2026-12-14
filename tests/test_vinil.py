"""Testes do ARA 431 Vinil: núcleo, CLI, API e gráfico byte a byte."""

import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from vinil.cli import main  # noqa: E402
from vinil.core import (Commit, VERSAO_EXEMPLO, agrupar, exemplo,  # noqa: E402
                        exemplo_texto, ler_fonte, parse_texto)
from vinil.report import grafico_svg, markdown  # noqa: E402
from vinil.server import HOST, criar_servidor  # noqa: E402


class TestClassificacao(unittest.TestCase):
    def test_convencional_com_escopo(self):
        c = Commit("abc1234", "Ana", "2026-01-01", "feat(player): fila nova")
        self.assertEqual((c.tipo, c.escopo, c.descricao, c.breaking),
                         ("feat", "player", "fila nova", False))

    def test_breaking_com_exclamacao(self):
        c = Commit("", "Ana", "", "feat!: remove o formato legado")
        self.assertTrue(c.breaking)
        self.assertEqual(c.tipo, "feat")

    def test_tipo_desconhecido_vira_outros(self):
        c = Commit("", "Ana", "", "ajusta o README da vitrine")
        self.assertEqual(c.tipo, "outros")
        self.assertEqual(c.descricao, "ajusta o README da vitrine")

    def test_todos_os_tipos_conhecidos(self):
        for tipo in ("feat", "fix", "perf", "refactor", "docs", "test",
                     "build", "ci", "style", "revert", "chore"):
            c = Commit("", "Ana", "", f"{tipo}: algo")
            self.assertEqual(c.tipo, tipo)


class TestParseTexto(unittest.TestCase):
    def test_formato_completo(self):
        commits = parse_texto(
            "a1b2c3d|Marina Alves|2026-11-03|feat(player): fila\n"
            "b2c3d4e|Rafael Costa|2026-11-05|fix: estalo\n")
        self.assertEqual(len(commits), 2)
        self.assertEqual(commits[0].autor, "Marina Alves")
        self.assertEqual(commits[1].tipo, "fix")

    def test_so_assunto_e_oneline(self):
        commits = parse_texto("feat: busca nova\n"
                              "c3d4e5f docs: guia de privacidade\n")
        self.assertEqual([c.tipo for c in commits], ["feat", "docs"])
        self.assertEqual(commits[1].hash, "c3d4e5f")

    def test_breaking_change_no_corpo(self):
        commits = parse_texto(
            "feat(api): novo formato de resposta\n"
            "BREAKING CHANGE: o campo antigo saiu\n")
        self.assertTrue(commits[0].breaking)
        self.assertEqual(commits[0].detalhe_breaking, "o campo antigo saiu")

    def test_comentarios_e_vazios_ignorados(self):
        commits = parse_texto("# lista\n\nfix: um\n\n")
        self.assertEqual(len(commits), 1)

    def test_texto_vazio_erro(self):
        with self.assertRaises(ValueError):
            parse_texto("  \n# nada\n")

    def test_exemplo_texto_roundtrip(self):
        commits = parse_texto(exemplo_texto())
        self.assertEqual(len(commits), 12)
        self.assertEqual(commits[3].breaking, True)


class TestExemploEstatisticas(unittest.TestCase):
    """Valores-âncora do exemplo embutido determinístico."""

    def setUp(self):
        self.notas = agrupar(exemplo(), VERSAO_EXEMPLO)

    def test_ancoras(self):
        est = self.notas.estatisticas
        self.assertEqual(est["total_commits"], 12)
        self.assertEqual(est["total_autores"], 3)
        self.assertEqual(est["por_tipo"], {"feat": 4, "fix": 3, "perf": 1,
                                           "refactor": 1, "docs": 2,
                                           "chore": 1})
        self.assertEqual(est["breaking"], 1)
        self.assertEqual(est["convencionais"], 12)
        self.assertEqual(est["percentual_convencional"], 100.0)
        self.assertEqual(est["periodo"], ["2026-11-03", "2026-11-20"])
        self.assertEqual(len(est["escopos"]), 8)

    def test_autores_quatro_cada(self):
        self.assertEqual(dict(self.notas.autores),
                         {"Marina Alves": 4, "Rafael Costa": 4,
                          "Lia Prado": 4})

    def test_ordem_dos_grupos(self):
        self.assertEqual([t for t, _r, _c in self.notas.grupos],
                         ["feat", "fix", "perf", "refactor", "docs", "chore"])

    def test_markdown(self):
        md = markdown(self.notas)
        self.assertIn("# Notas da versão 2.4.0", md)
        self.assertIn("> 12 commits · 3 autores · 2026-11-03 a 2026-11-20", md)
        self.assertIn("## ⚠ Mudanças incompatíveis", md)
        self.assertIn("- **player:** adiciona fila de reprodução "
                      "(`a1b2c3d`) — Marina Alves", md)
        self.assertIn("## Créditos", md)
        self.assertIn("## Estatísticas da versão", md)
        # breaking vem antes das Novidades
        self.assertLess(md.index("Mudanças incompatíveis"),
                        md.index("## Novidades"))


class TestRepositorioReal(unittest.TestCase):
    """Lê um repositório Git de verdade (criado no teste, só leitura)."""

    def _git(self, repo, *args):
        env = dict(os.environ, GIT_AUTHOR_NAME="Ana Teste",
                   GIT_AUTHOR_EMAIL="ana@exemplo.local",
                   GIT_COMMITTER_NAME="Ana Teste",
                   GIT_COMMITTER_EMAIL="ana@exemplo.local")
        subprocess.run(["git", "-C", str(repo), *args], check=True,
                       capture_output=True, env=env)

    def test_ler_desde_tag(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            self._git(repo, "init", "-q")
            (repo / "a.txt").write_text("um\n")
            self._git(repo, "add", ".")
            self._git(repo, "commit", "-q", "-m", "feat: primeira versão")
            self._git(repo, "tag", "v1.0.0")
            (repo / "a.txt").write_text("dois\n")
            self._git(repo, "add", ".")
            self._git(repo, "commit", "-q", "-m",
                      "fix(core): corrige a leitura",
                      "-m", "BREAKING CHANGE: formato novo")
            (repo / "b.txt").write_text("três\n")
            self._git(repo, "add", ".")
            self._git(repo, "commit", "-q", "-m", "docs: atualiza o guia")

            commits = ler_fonte(repo, desde="v1.0.0")
            self.assertEqual(len(commits), 2)
            notas = agrupar(commits, "1.1.0")
            self.assertEqual(notas.estatisticas["breaking"], 1)
            self.assertEqual(notas.breaking[0].detalhe_breaking,
                             "formato novo")
            self.assertEqual(notas.autores, [("Ana Teste", 2)])

    def test_pasta_sem_git_erro(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                ler_fonte(Path(tmp))

    def test_ref_invalida_erro(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            self._git(repo, "init", "-q")
            with self.assertRaises(ValueError):
                ler_fonte(repo, desde="--upload-pack=evil")


class TestCLI(unittest.TestCase):
    def test_demo_exit_zero(self):
        self.assertEqual(main(["demo"]), 0)

    def test_help_exit_zero(self):
        self.assertEqual(main(["help"]), 0)
        self.assertEqual(main([]), 0)

    def test_comando_desconhecido(self):
        self.assertEqual(main(["dancar"]), 2)

    def test_gerar_arquivo_exemplo(self):
        codigo = main(["gerar", str(RAIZ / "exemplo" / "commits.txt"),
                       "--versao", "2.4.0"])
        self.assertEqual(codigo, 0)

    def test_gerar_inexistente(self):
        self.assertEqual(main(["gerar", "/nao/existe/mesmo"]), 1)

    def test_grafico_byte_a_byte(self):
        esperado = (RAIZ / "assets" / "grafico.svg").read_bytes()
        gerado = grafico_svg(agrupar(exemplo(), VERSAO_EXEMPLO))
        self.assertEqual(gerado.encode("utf-8"), esperado)
        # determinístico: gerar de novo dá os mesmos bytes
        self.assertEqual(grafico_svg(agrupar(exemplo(), VERSAO_EXEMPLO)),
                         gerado)


class TestAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(0)  # porta efêmera, só 127.0.0.1
        cls.porta = cls.servidor.server_address[1]
        cls.thread = threading.Thread(target=cls.servidor.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def _pedir(self, rota, metodo="GET", corpo=None):
        dados = json.dumps(corpo).encode() if corpo is not None else None
        req = urllib.request.Request(
            f"http://{HOST}:{self.porta}{rota}", data=dados, method=metodo,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode("utf-8")

    def test_bind_so_localhost(self):
        self.assertEqual(self.servidor.server_address[0], "127.0.0.1")

    def test_pagina_tem_disco_e_lados(self):
        status, corpo = self._pedir("/")
        self.assertEqual(status, 200)
        for trecho in ("Vinil", "Lado A", "Lado B", "Encarte",
                       "prefers-reduced-motion"):
            self.assertIn(trecho, corpo)

    def test_saude(self):
        status, corpo = self._pedir("/api/saude")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(corpo)["ok"])

    def test_exemplo(self):
        status, corpo = self._pedir("/api/exemplo")
        dados = json.loads(corpo)
        self.assertEqual(status, 200)
        self.assertEqual(dados["estatisticas"]["total_commits"], 12)
        self.assertEqual(dados["estatisticas"]["breaking"], 1)
        self.assertIn("# Notas da versão 2.4.0", dados["markdown"])

    def test_gerar_texto(self):
        status, corpo = self._pedir(
            "/api/gerar", "POST",
            {"versao": "3.0.0",
             "texto": "feat: busca\nfix(ui): botão\nfeat!: quebra tudo\n"})
        dados = json.loads(corpo)
        self.assertEqual(status, 200)
        self.assertEqual(dados["estatisticas"]["total_commits"], 3)
        self.assertEqual(dados["estatisticas"]["breaking"], 1)
        self.assertEqual(len(dados["autores"]), 1)

    def test_gerar_sem_entrada_400(self):
        status, _ = self._pedir("/api/gerar", "POST", {"versao": "1"})
        self.assertEqual(status, 400)

    def test_gerar_caminho_invalido_400(self):
        status, _ = self._pedir("/api/gerar", "POST",
                                {"caminho": "/nao/existe/mesmo"})
        self.assertEqual(status, 400)

    def test_rota_desconhecida_404(self):
        status, _ = self._pedir("/api/vitrine")
        self.assertEqual(status, 404)

    def test_metodo_errado_405(self):
        status, _ = self._pedir("/api/gerar", "GET")
        self.assertEqual(status, 405)
        status, _ = self._pedir("/api/exemplo", "POST", {})
        self.assertEqual(status, 405)
        status, _ = self._pedir("/api/exemplo", "DELETE")
        self.assertEqual(status, 405)


if __name__ == "__main__":
    unittest.main()
