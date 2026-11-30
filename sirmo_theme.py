# -*- coding: utf-8 -*-
"""
SIRMO - identidade visual, fontes e marcas institucionais.

Paleta extraída da marca SEINFRA/Infraestrutura e Mobilidade:
vermelho, vermelho escuro, rosa e grafite.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

# Paleta institucional (SEINFRA)
RED = "#E30613"
RED_DARK = "#AE0F0A"
ROSE = "#E4ADB5"
ROSE_DARK = "#C77E88"
ROSE_LIGHT = "#F7ECEE"
GRAPHITE = "#3C3C3B"
GRAPHITE_LIGHT = "#5A5A58"
GRAY = "#747472"
INK = "#2E2E2D"
MUTED = "#6B6B69"
GRID = "#D9D9D7"
LIGHT = "#F5F5F3"
LIGHT_2 = "#ECECEA"
WHITE = "#FFFFFF"
GREEN = "#5F7A4E"
ORANGE = "#A66A2B"

# Aliases mantidos para compatibilidade com o restante do código.
NAVY = GRAPHITE
NAVY_DARK = "#2B2B2A"
NAVY_MID = "#555553"
BLUE = GRAPHITE_LIGHT
TEAL = RED
TEAL_DARK = RED_DARK
GOLD = RED
GOLD_LIGHT = ROSE
GOLD_PALE = ROSE_LIGHT
RED_LIGHT = ROSE
GREEN_LIGHT = "#DCE7D6"

FONT_REGULAR = "SirmoSans"
FONT_BOLD = "SirmoSans-Bold"
FONT_ITALIC = "SirmoSans-Italic"
FONT_BOLD_ITALIC = "SirmoSans-BoldItalic"

WINDOW_FONTS = {
    FONT_REGULAR: r"C:\Windows\Fonts\arial.ttf",
    FONT_BOLD: r"C:\Windows\Fonts\arialbd.ttf",
    FONT_ITALIC: r"C:\Windows\Fonts\ariali.ttf",
    FONT_BOLD_ITALIC: r"C:\Windows\Fonts\arialbi.ttf",
}

DEJAVU_DIR = (
    Path(__import__("matplotlib").get_data_path()) / "fonts" / "ttf"
)
DEJAVU_FONTS = {
    FONT_REGULAR: DEJAVU_DIR / "DejaVuSans.ttf",
    FONT_BOLD: DEJAVU_DIR / "DejaVuSans-Bold.ttf",
    FONT_ITALIC: DEJAVU_DIR / "DejaVuSans-Oblique.ttf",
    FONT_BOLD_ITALIC: DEJAVU_DIR / "DejaVuSans-BoldOblique.ttf",
}


def register_report_fonts() -> None:
    """Registra as fontes do PDF no ReportLab (Arial, com fallback DejaVu)."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    for name, path in WINDOW_FONTS.items():
        source = Path(path)
        if not source.exists():
            source = DEJAVU_FONTS[name]
        if source.exists():
            try:
                pdfmetrics.registerFont(TTFont(name, str(source)))
            except Exception:
                continue
    try:
        pdfmetrics.registerFontFamily(
            FONT_REGULAR,
            normal=FONT_REGULAR,
            bold=FONT_BOLD,
            italic=FONT_ITALIC,
            boldItalic=FONT_BOLD_ITALIC,
        )
    except Exception:
        pass


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def mix_hex(a: str, b: str, t: float) -> str:
    t = max(0.0, min(1.0, t))
    ar, ag, ab = hex_to_rgb(a)
    br, bg, bb = hex_to_rgb(b)
    return "#{:02X}{:02X}{:02X}".format(
        int(ar + (br - ar) * t),
        int(ag + (bg - ag) * t),
        int(ab + (bb - ab) * t),
    )


def _font(size_px: int, bold: bool = True) -> ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        str(DEJAVU_DIR / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")),
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size_px)
        except Exception:
            continue
    return ImageFont.load_default()


def make_emblem(path: str | Path, size: int = 512) -> Path:
    """Marca do SIRMO: triângulo SEINFRA + rota em 'S'."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    scale = 4
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    red = hex_to_rgb(RED)
    red_dark = hex_to_rgb(RED_DARK)
    rose = hex_to_rgb(ROSE)
    white = hex_to_rgb(WHITE)

    # triângulo principal
    top = (s * 0.50, s * 0.075)
    left = (s * 0.105, s * 0.865)
    right = (s * 0.895, s * 0.865)
    draw.polygon([top, left, right], fill=red)

    # pequeno recorte de profundidade no topo (identidade SEINFRA)
    mid_l = (s * 0.275, s * 0.505)
    mid_r = (s * 0.725, s * 0.505)
    draw.polygon([top, mid_l, mid_r], fill=red_dark)
    # faixa de base em rosa, como um "piso" de mobilidade
    draw.polygon(
        [(s * 0.345, s * 0.755), (s * 0.655, s * 0.755),
         (s * 0.735, s * 0.865), (s * 0.265, s * 0.865)],
        fill=rose,
    )

    # "S" de SIRMO, desenhado como linha de rota
    line_width = max(5, int(s * 0.052))
    route = [
        (s * 0.635, s * 0.300),
        (s * 0.445, s * 0.390),
        (s * 0.610, s * 0.515),
        (s * 0.390, s * 0.620),
    ]
    draw.line(route, fill=white, width=line_width, joint="curve")
    for x, y in route:
        r = int(s * 0.028)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=white)
    # nós de parada nas extremidades
    for x, y in ((s * 0.635, s * 0.300), (s * 0.390, s * 0.620)):
        r = int(s * 0.043)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=rose)
        r2 = int(s * 0.021)
        draw.ellipse([x - r2, y - r2, x + r2, y + r2], fill=red_dark)

    img = img.resize((size, size), Image.LANCZOS)
    img.save(path, "PNG")
    return path


def ensure_emblem(base_dir: str | Path) -> Path:
    path = Path(base_dir) / "assets" / "emblema_sirmo.png"
    if not path.exists():
        make_emblem(path)
    return path


def ensure_seinfra_assets(base_dir: str | Path) -> tuple[Path, Path]:
    """Prepara a logo oficial da SEINFRA (completa e ícone do triângulo)."""
    assets = Path(base_dir) / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    full_path = assets / "logo_seinfra.png"
    icon_path = assets / "logo_seinfra_icon.png"

    if not full_path.exists():
        candidates = [
            assets / "logo_seinfra_original.png",
            assets / "logo_seinfra_source.png",
            assets / "1652841478743.png",
        ]
        candidates += sorted(
            p for p in assets.glob("*.png")
            if p.name not in {"emblema_sirmo.png", "emblema_stim.png",
                              "logo_seinfra.png", "logo_seinfra_icon.png"}
        )
        source = next((p for p in candidates if p.exists()), None)
        if source is None:
            emblem = ensure_emblem(base_dir)
            return emblem, emblem
        try:
            raw = Image.open(source).convert("RGBA")
            bg = Image.new("RGBA", raw.size, (255, 255, 255, 255))
            bg.alpha_composite(raw)
            im = bg.convert("RGB")
            bg = Image.new("RGB", im.size, (255, 255, 255))
            diff = ImageChops.difference(im, bg).convert("L")
            mask = diff.point(lambda p: 255 if p > 12 else 0)
            bbox = mask.getbbox()
            if bbox:
                im = im.crop(bbox)
            pad = max(18, int(max(im.size) * 0.03))
            canvas = Image.new(
                "RGB", (im.width + pad * 2, im.height + pad * 2), (255, 255, 255)
            )
            canvas.paste(im, (pad, pad))
            canvas.save(full_path, "PNG")
        except Exception:
            emblem = ensure_emblem(base_dir)
            return emblem, emblem

    if not icon_path.exists() and full_path.exists():
        try:
            import numpy as np
            im = Image.open(full_path).convert("RGB")
            arr = np.asarray(im)
            red_mask = (
                (arr[:, :, 0] > 150)
                & (arr[:, :, 1] < 100)
                & (arr[:, :, 2] < 100)
            )
            rows = np.where(red_mask.any(axis=1))[0]
            cols = np.where(red_mask.any(axis=0))[0]
            if len(rows) and len(cols):
                pad = max(10, int(im.width * 0.03))
                box = (
                    max(0, int(cols.min()) - pad),
                    max(0, int(rows.min()) - pad),
                    min(im.width, int(cols.max()) + pad),
                    min(im.height, int(rows.max()) + pad),
                )
                icon = im.crop(box)
            else:
                icon = im.crop((0, 0, im.width, int(im.height * 0.72)))
            icon.save(icon_path, "PNG")
        except Exception:
            icon_path = full_path

    return full_path, icon_path


def ensure_brand_assets(base_dir: str | Path) -> tuple[Path, Path, Path]:
    """Retorna (marca SIRMO, logo SEINFRA completa, ícone SEINFRA)."""
    sirmo = ensure_emblem(base_dir)
    seinfra, icon = ensure_seinfra_assets(base_dir)
    return sirmo, seinfra, icon
