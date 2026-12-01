# -*- coding: utf-8 -*-
"""
Gera o card 1200x627 para LinkedIn a partir da capa sintética do relatório.

A imagem não contém dados reais. A capa de origem é uma demonstração
gerada com a base 100% sintética do repositório.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
COVER = BASE_DIR / "preview_relatorio_sintetico.png"
OUTPUT = BASE_DIR / "linkedin_sirmo_1200x627.png"

W, H = 1200, 627
GRAPHITE = (60, 60, 59)
GRAPHITE_2 = (43, 43, 42)
RED = (227, 6, 19)
RED_DARK = (174, 15, 10)
ROSE = (228, 173, 181)
LIGHT = (245, 245, 243)
WHITE = (255, 255, 255)
GRAY = (116, 116, 114)
LIGHT_TEXT = (231, 231, 228)
BORDER = (217, 217, 215)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.ImageFont,
         max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        test = f"{current} {word}".strip()
        if draw.textlength(test, font=fnt) <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def main() -> None:
    if not COVER.exists():
        raise FileNotFoundError(
            f"Capa sintética não encontrada: {COVER}\n"
            "Gere-a a partir de exemplos/base_sintetica.xlsx."
        )

    img = Image.new("RGB", (W, H), LIGHT)
    draw = ImageDraw.Draw(img)

    # painel esquerdo
    draw.rectangle([0, 0, 720, H], fill=GRAPHITE)
    draw.rectangle([720, 0, 726, H], fill=RED)

    # marca e assinatura
    mark_size = 66
    try:
        mark = Image.open(BASE_DIR.parent / "assets" / "emblema_sirmo.png").convert("RGBA")
        mark = mark.resize((mark_size, mark_size), Image.Resampling.LANCZOS)
        img.paste(mark, (52, 42), mark)
    except Exception:
        pass

    draw.text((132, 48), "SIRMO", font=font(34, True), fill=WHITE)
    draw.text(
        (132, 90),
        "Sistema de Inteligência para Relatórios Mensais de Ocorrências",
        font=font(11), fill=ROSE,
    )
    draw.rounded_rectangle([52, 138, 190, 143], radius=2, fill=RED)

    # chamada principal
    draw.text((52, 172), "Da manifestação", font=font(31, True), fill=WHITE)
    draw.text((52, 210), "à fiscalização.", font=font(31, True), fill=WHITE)
    sub = (
        "Tecnologia local para transformar dados do SATU em prioridades "
        "de fiscalização e evidências para o SINTRAN."
    )
    y = 260
    for line in wrap(draw, sub, font(12), 600):
        draw.text((52, y), line, font=font(12), fill=LIGHT_TEXT)
        y += 17

    # blocos de valor
    features = [
        (
            "Triagem automática",
            "Classifica manifestações por tema, empresa, linha e criticidade.",
        ),
        (
            "Análise quantitativa + qualitativa",
            "Indicadores, trechos representativos e leitura explicativa.",
        ),
        (
            "Dossiê para o SINTRAN",
            "PDF institucional com prioridades, reincidência e comparativo mensal.",
        ),
        (
            "LGPD e processamento local",
            "Dados não saem da máquina; trechos com anonimização por padrão.",
        ),
    ]
    y = 317
    for title, desc in features:
        draw.ellipse([52, y + 3, 60, y + 11], fill=ROSE)
        draw.text((72, y), title, font=font(13, True), fill=ROSE)
        yy = y + 20
        for line in wrap(draw, desc, font(10), 590):
            draw.text((72, yy), line, font=font(10), fill=LIGHT_TEXT)
            yy += 14
        y += 66

    # rodapé
    draw.text((52, 584), "STIM  •  SUBMOB-SEINFRA", font=font(10, True), fill=ROSE)
    draw.text((52, 602), "github.com/nomadcoy/sirmo", font=font(10),
              fill=(200, 200, 197))

    # capa do relatório
    cover = Image.open(COVER).convert("RGB")
    target_h = 520
    target_w = int(cover.width * target_h / cover.height)
    cover = cover.resize((target_w, target_h), Image.Resampling.LANCZOS)
    x = 756
    y = 38

    draw.rounded_rectangle(
        [x + 9, y + 9, x + target_w + 9, y + target_h + 9],
        radius=4, fill=(213, 213, 211),
    )
    img.paste(cover, (x, y))
    draw.rectangle([x, y, x + target_w, y + target_h], outline=BORDER, width=1)

    draw.text((x, 16), "PRÉVIA DO RELATÓRIO", font=font(9, True), fill=RED)

    # etiqueta de dados sintéticos
    tag_text = "DEMONSTRAÇÃO  •  BASE SINTÉTICA"
    tag_font = font(9, True)
    tag_w = int(draw.textlength(tag_text, font=tag_font)) + 32
    tag_h = 23
    tx = x + (target_w - tag_w) // 2
    ty = y + target_h + 10
    draw.rounded_rectangle([tx, ty, tx + tag_w, ty + tag_h], radius=3, fill=RED_DARK)
    draw.text((tx + 16, ty + 6), tag_text, font=tag_font, fill=WHITE)

    img.save(OUTPUT, "PNG")
    print(f"Card gerado: {OUTPUT} ({W}x{H})")


if __name__ == "__main__":
    main()
