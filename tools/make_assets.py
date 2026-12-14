#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820×460) com PIL.

Desenha a cena da interface: capa quadrada, disco preto com sulcos e
rótulo girando, faixas do Lado A/B. No GIF o disco gira e o destaque
anda pelas faixas. Determinístico: mesmos bytes a cada execução.
"""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
LARGURA, ALTURA = 820, 460

PAPEL = (244, 234, 216)
TINTA = (36, 29, 20)
SUAVE = (107, 93, 69)
LARANJA = (200, 80, 46)
LARANJA2 = (168, 62, 32)
AMARELO = (232, 176, 75)
VERDE = (63, 90, 76)
DISCO = (23, 21, 18)
SULCO = (52, 47, 40)
CREME = (253, 246, 227)

SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_I = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def fonte(caminho, tamanho):
    return ImageFont.truetype(caminho, tamanho)


FAIXAS_A = [
    ("A1", "player: fila de reprodução", "Marina"),
    ("A2", "busca: por artista e álbum", "Rafael"),
    ("A3", "exporta em Markdown", "Marina"),
    ("A4", "remove o formato legado", "Lia"),
    ("A5", "indice: indexação rápida", "Rafael"),
]
FAIXAS_B = [
    ("B1", "audio: corrige o estalo", "Rafael"),
    ("B2", "capa: proporção quadrada", "Lia"),
    ("B3", "api: 400 p/ entrada inválida", "Marina"),
    ("B4", "nucleo: separa o parser", "Lia"),
    ("B5", "docs: privacidade local", "Lia"),
]


def cena(angulo: float, destaque: int) -> Image.Image:
    img = Image.new("RGB", (LARGURA, ALTURA), PAPEL)
    d = ImageDraw.Draw(img)
    # textura de papel: linhas finas
    for y in range(0, ALTURA, 5):
        d.line([(0, y), (LARGURA, y)], fill=(238, 226, 203))

    # ---- disco (atrás da capa, saindo à direita) ----
    cx, cy, r = 318, 210, 178
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=DISCO)
    for raio in range(r - 8, 74, -9):
        d.ellipse([cx - raio, cy - raio, cx + raio, cy + raio],
                  outline=SULCO, width=2)
    # brilho
    d.arc([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14],
          start=115, end=195, fill=(90, 84, 72), width=10)
    # ponto de referência girando + texto do rótulo acompanhando
    px = cx + (r - 26) * math.cos(angulo)
    py = cy + (r - 26) * math.sin(angulo)
    d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=AMARELO)
    d.ellipse([cx - 68, cy - 68, cx + 68, cy + 68], fill=LARANJA)
    d.ellipse([cx - 68, cy - 68, cx + 68, cy + 68], outline=CREME, width=2)
    for i, (texto, tam) in enumerate([("VINIL", 21), ("v2.4.0", 15),
                                      ("lado A", 13)]):
        f = fonte(MONO_B if i == 0 else MONO, tam)
        largura = d.textlength(texto, font=f)
        d.text((cx - largura / 2, cy - 34 + i * 24), texto, font=f, fill=CREME)
    # marcador no rótulo (mostra o giro)
    mx = cx + 52 * math.cos(angulo + 0.6)
    my = cy + 52 * math.sin(angulo + 0.6)
    d.ellipse([mx - 5, my - 5, mx + 5, my + 5], fill=CREME)
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=PAPEL)

    # ---- capa quadrada ----
    x0, y0, lado = 26, 40, 340
    for i in range(lado):  # degradê quente da capa
        t = i / lado
        cor = tuple(int(AMARELO[c] + (LARANJA2[c] - AMARELO[c]) * t)
                    for c in range(3))
        d.line([(x0, y0 + i), (x0 + lado, y0 + i)], fill=cor)
    d.rectangle([x0, y0, x0 + lado, y0 + lado], outline=LARANJA2, width=2)
    d.text((x0 + 30, y0 + 28), "ARA 431 · PRENSAGEM LOCAL",
           font=fonte(MONO, 13), fill=CREME)
    d.text((x0 + 26, y0 + 52), "Vinil", font=fonte(SERIF_B, 82), fill=CREME)
    d.text((x0 + 30, y0 + 148), "Cada lançamento,", font=fonte(SERIF_I, 22),
           fill=CREME)
    d.text((x0 + 30, y0 + 178), "um lado do disco.", font=fonte(SERIF_I, 22),
           fill=CREME)
    # adesivo verde de breaking
    ax, ay, ar = x0 + lado - 78, y0 + lado - 92, 56
    d.ellipse([ax - ar, ay - ar, ax + ar, ay + ar], fill=VERDE)
    d.text((ax - 9, ay - 34), "1", font=fonte(MONO_B, 34), fill=CREME)
    for i, linha in enumerate(["MUDANÇA", "INCOMPATÍVEL"]):
        f = fonte(MONO, 11)
        d.text((ax - d.textlength(linha, font=f) / 2, ay + 4 + i * 15),
               linha, font=f, fill=CREME)
    d.text((x0 + 30, y0 + lado - 42), "NOTAS DE LANÇAMENTO",
           font=fonte(MONO, 13), fill=CREME)
    d.text((x0 + 30, y0 + lado - 24), "ESTÉREO · LOCAL · 33⅓",
           font=fonte(MONO, 13), fill=CREME)

    # ---- faixas Lado A / B ----
    tx = 512
    d.text((tx, 36), "Versão 2.4.0", font=fonte(SERIF_B, 27), fill=TINTA)
    d.text((tx, 72), "12 faixas · 3 autores", font=fonte(SERIF_I, 16),
           fill=SUAVE)
    y = 108
    indice = 0
    for titulo, faixas in (("LADO A — O QUE CHEGA", FAIXAS_A),
                           ("LADO B — O QUE SE CONSERTA", FAIXAS_B)):
        d.text((tx, y), titulo, font=fonte(MONO_B, 12), fill=LARANJA2)
        d.line([(tx, y + 20), (LARGURA - 26, y + 20)], fill=TINTA, width=2)
        y += 30
        for numero, texto, autor in faixas:
            if indice == destaque:
                d.rectangle([tx - 6, y - 3, LARGURA - 20, y + 24],
                            fill=(253, 240, 213), outline=LARANJA2)
            d.text((tx, y), numero, font=fonte(MONO_B, 14), fill=LARANJA2)
            d.text((tx + 38, y), texto, font=fonte(SERIF, 13.5), fill=TINTA)
            f_autor = fonte(SERIF_I, 13)
            d.text((LARGURA - 26 - d.textlength(autor, font=f_autor), y + 1),
                   autor, font=f_autor, fill=SUAVE)
            y += 25
            indice += 1
        y += 14
    d.text((26, ALTURA - 34), "sem rede · sem push · sem tag — tudo nesta máquina",
           font=fonte(SERIF_I, 15), fill=SUAVE)
    return img


def main() -> None:
    assets = RAIZ / "assets"
    assets.mkdir(exist_ok=True)
    cena(math.radians(-50), destaque=0).save(assets / "print.png")
    quadros = []
    total = 40
    for i in range(total):
        angulo = math.radians(-50 + 360 * i / total)
        destaque = (i * 10 // total) % 10
        quadros.append(cena(angulo, destaque))
    quadros[0].save(assets / "demo.gif", save_all=True,
                    append_images=quadros[1:], duration=110, loop=0)
    print("print.png e demo.gif gerados em", assets)


if __name__ == "__main__":
    main()
