"""Servidor local do Vinil — somente 127.0.0.1, somente biblioteca padrão.

API JSON:
  GET  /                  interface (capa, disco, lados e encarte)
  GET  /api/saude         {"ok": true, ...}
  GET  /api/exemplo       notas do exemplo embutido determinístico
  GET  /api/grafico.svg   gráfico SVG do exemplo
  POST /api/gerar         {"texto"|"caminho", "versao", "desde"?} → notas
Erros: 400 entrada inválida · 404 rota desconhecida · 405 método errado.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import __version__
from .core import (VERSAO_EXEMPLO, agrupar, exemplo, exemplo_texto,
                   ler_fonte, parse_texto)
from .report import grafico_svg, markdown
from .web import PAGINA

HOST = "127.0.0.1"
PORTA_PADRAO = 4310
LIMITE_CORPO = 1_000_000  # 1 MB de JSON é mais que suficiente


def payload(notas) -> dict:
    return {
        "versao": notas.versao,
        "markdown": markdown(notas),
        "estatisticas": notas.estatisticas,
        "grupos": [
            {"tipo": tipo, "rotulo": rotulo,
             "commits": [c.to_dict() for c in commits]}
            for tipo, rotulo, commits in notas.grupos
        ],
        "breaking": [c.to_dict() for c in notas.breaking],
        "autores": [{"autor": a, "commits": n} for a, n in notas.autores],
    }


class Manipulador(BaseHTTPRequestHandler):
    server_version = f"Vinil/{__version__}"

    # -- utilidades -----------------------------------------------------
    def _enviar(self, status: int, corpo: bytes, tipo: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _json(self, status: int, dados: dict) -> None:
        self._enviar(status,
                     json.dumps(dados, ensure_ascii=False).encode("utf-8"),
                     "application/json; charset=utf-8")

    def _erro(self, status: int, mensagem: str) -> None:
        self._json(status, {"erro": mensagem})

    def log_message(self, formato, *args):  # silêncio no terminal
        pass

    # -- rotas ----------------------------------------------------------
    def do_GET(self) -> None:
        rota = self.path.split("?", 1)[0]
        if rota == "/":
            self._enviar(200, PAGINA.encode("utf-8"),
                         "text/html; charset=utf-8")
        elif rota == "/api/saude":
            self._json(200, {"ok": True, "app": "ara431-vinil",
                             "versao": __version__})
        elif rota == "/api/exemplo":
            dados = payload(agrupar(exemplo(), VERSAO_EXEMPLO))
            dados["texto_exemplo"] = exemplo_texto()
            self._json(200, dados)
        elif rota == "/api/grafico.svg":
            svg = grafico_svg(agrupar(exemplo(), VERSAO_EXEMPLO))
            self._enviar(200, svg.encode("utf-8"),
                         "image/svg+xml; charset=utf-8")
        elif rota == "/api/gerar":
            self._erro(405, "use POST /api/gerar")
        else:
            self._erro(404, f"rota não encontrada: {rota}")

    def do_POST(self) -> None:
        rota = self.path.split("?", 1)[0]
        if rota != "/api/gerar":
            if rota in {"/", "/api/saude", "/api/exemplo", "/api/grafico.svg"}:
                self._erro(405, "método não permitido nesta rota")
            else:
                self._erro(404, f"rota não encontrada: {rota}")
            return
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            tamanho = 0
        if tamanho <= 0 or tamanho > LIMITE_CORPO:
            self._erro(400, "corpo JSON ausente ou grande demais (máx. 1 MB)")
            return
        try:
            dados = json.loads(self.rfile.read(tamanho).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._erro(400, "JSON inválido")
            return
        if not isinstance(dados, dict):
            self._erro(400, "esperado um objeto JSON")
            return
        versao = str(dados.get("versao") or "").strip() or "sem-versão"
        try:
            if dados.get("caminho"):
                commits = ler_fonte(
                    Path(str(dados["caminho"])).expanduser(),
                    desde=str(dados.get("desde") or ""),
                    ate=str(dados.get("ate") or "HEAD"),
                    incluir_merges=bool(dados.get("incluir_merges")),
                )
            elif dados.get("texto"):
                commits = parse_texto(str(dados["texto"]))
            else:
                self._erro(400, "informe 'texto' (commits) ou 'caminho' "
                                "(repositório ou arquivo local)")
                return
            notas = agrupar(commits, versao)
        except ValueError as exc:
            self._erro(400, str(exc))
            return
        self._json(200, payload(notas))

    def _metodo_errado(self) -> None:
        self._erro(405, "método não permitido")

    do_PUT = _metodo_errado
    do_DELETE = _metodo_errado
    do_PATCH = _metodo_errado


def criar_servidor(porta: int = PORTA_PADRAO) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((HOST, porta), Manipulador)


def serve(porta: int = PORTA_PADRAO) -> None:
    servidor = criar_servidor(porta)
    print(f"ARA 431 Vinil em http://{HOST}:{porta}  (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nDisco guardado. Até a próxima prensagem.")
    finally:
        servidor.server_close()
