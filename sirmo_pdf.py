# -*- coding: utf-8 -*-
"""
SIRMO - geração do relatório PDF institucional.
"""
from __future__ import annotations

import os
import textwrap
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    BaseDocTemplate, CondPageBreak, Flowable, Frame, Image as RLImage,
    KeepTogether, LongTable, NextPageTemplate, PageBreak, PageTemplate,
    Paragraph, Spacer, Table, TableStyle,
)

from sirmo_theme import (
    BLUE, FONT_BOLD, FONT_BOLD_ITALIC, FONT_ITALIC, FONT_REGULAR, GOLD,
    GOLD_LIGHT, GOLD_PALE, GRAPHITE, GRAPHITE_LIGHT, GRAY, GRID, GREEN, INK,
    LIGHT, LIGHT_2, MUTED, NAVY, NAVY_DARK, NAVY_MID, ORANGE, RED, RED_DARK,
    ROSE, ROSE_DARK, ROSE_LIGHT, TEAL, TEAL_DARK, WHITE, ensure_brand_assets, mix_hex,
    register_report_fonts,
)

PAGE_W, PAGE_H = A4
LAND_W, LAND_H = landscape(A4)
LM = 2.0 * cm
RM = 1.9 * cm
TM = 2.35 * cm
BM = 1.85 * cm
CONTENT_W = PAGE_W - LM - RM

LAND_LM = 1.4 * cm
LAND_RM = 1.4 * cm
LAND_TM = 1.1 * cm
LAND_BM = 1.15 * cm
LAND_CONTENT_W = LAND_W - LAND_LM - LAND_RM


def esc(value: Any) -> str:
    return xml_escape(str(value if value is not None else ""))


def count_label(value: int, singular: str, plural: str) -> str:
    return singular if value == 1 else plural


def fmt_date(value: Any) -> str:
    if isinstance(value, (datetime,)):
        return value.strftime("%d/%m/%Y")
    if hasattr(value, "strftime"):
        return value.strftime("%d/%m/%Y")
    return str(value)



TIPO_ABREV = {
    "Descumprimento de quadro de horário": "Descumpr. quadro de horário",
    "Alteração do quadro de horários": "Alteração quadro horários",
    "Quadro de horários – férias/dias atípicos": "Quadro férias/atípicos",
    "Criação de novos horários": "Criação novos horários",
    "Solicitação de quadro de horário": "Solic. quadro horário",
    "Descumprimento de ponto de embarque/desembarque": "Descumpr. ponto emb./desemb.",
    "Alteração de ponto de embarque/desembarque": "Alteração ponto emb./desemb.",
    "Recusa de passageiro": "Recusa de passageiro",
    "Não aguardando embarque": "Não aguardando embarque",
    "Não aguardando desembarque": "Não aguardando desembarque",
    "Estado de conservação do veículo": "Conservação do veículo",
    "Ar-condicionado – desligado/defeito": "Ar-condicionado",
    "Elevador inoperante": "Elevador inoperante",
    "Relacionamento usuário/operador": "Relacionamento usuário/operador",
    "Excesso de velocidade/imprudência": "Velocidade/imprudência",
    "Segurança": "Segurança",
    "Motorista utilizando telefone celular": "Uso de celular",
    "Circulando com porta aberta": "Porta aberta",
    "Manipulação de roleta": "Manipulação de roleta",
    "Permitir entrada de vendedor ambulante": "Vendedor ambulante",
    "Descumprimento de itinerário": "Descumpr. itinerário",
    "Alteração de itinerário": "Alteração de itinerário",
    "Itinerário de linhas (informação)": "Itinerário (informação)",
    "Ônibus sem identificação": "Sem identificação",
    "Cobrança abusiva": "Cobrança abusiva",
    "Cartão Ótimo": "Cartão Ótimo",
    "Superlotação": "Superlotação",
    "Veículo sem cobrador": "Veículo sem cobrador",
    "Dados: linhas/veículos/empresa": "Dados cadastrais",
    "Cópia de auto de infração": "Auto de infração",
    "Solicitação de pontos de parada (PED)": "Solicitação PED",
    "Retardando a viagem": "Retardando a viagem",
    "Acidente": "Acidente",
    "Outros": "Outros",
}

TEMA_ABREV = {
    "Pontualidade e omissão de viagens": "Pontualidade",
    "Descaso, reincidência e demanda por fiscalização": "Descaso/reincidência",
    "Impacto social e essencialidade do serviço": "Impacto social",
    "Cobrança, tarifa e bilhetagem": "Cobrança/bilhetagem",
    "Conservação, limpeza e conforto": "Conservação/conforto",
    "Superlotação e capacidade": "Superlotação",
    "Recusa, queima de parada e atendimento no ponto": "Recusa/queima de parada",
    "Acessibilidade e público prioritário": "Acessibilidade",
    "Segurança e imprudência": "Segurança",
    "Conduta do operador e relacionamento": "Conduta do operador",
    "Itinerário e identificação": "Itinerário",
    "Climatização e ar-condicionado": "Climatização",
}


@dataclass
class ReportContext:
    report: Any
    stats: dict[str, Any]
    content: dict[str, Any]
    narrative: dict[str, Any]
    charts: dict[str, Path]
    comparison: dict[str, Any] | None
    options: dict[str, Any]
    base_dir: Path
    emblem: Path
    generated_at: datetime
    seinfra_logo: Path | None = None
    seinfra_icon: Path | None = None
    warnings: list[str] = field(default_factory=list)
    fig_count: int = 0
    total_pages: int = 0
    output_path: Path | None = None


# ---------------------------------------------------------------------------
# Flowables personalizados
# ---------------------------------------------------------------------------

class Bookmark(Flowable):
    def __init__(self, key: str, title: str, level: int = 0):
        super().__init__()
        self.key = key
        self.title = title
        self.level = level
        self.width = 0
        self.height = 0

    def wrap(self, availWidth, availHeight):
        return 0, 0

    def draw(self):
        self.canv.bookmarkPage(self.key)
        self.canv.addOutlineEntry(self.title, self.key, self.level, 0)


class SectionBanner(Flowable):
    def __init__(self, number: int, title: str, width: float = CONTENT_W):
        super().__init__()
        self.number = f"{number:02d}"
        self.title = title
        self.width = width
        self.height = 1.05 * cm

    def wrap(self, availWidth, availHeight):
        self.width = min(self.width, availWidth)
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.saveState()
        c.setFillColor(HexColor(NAVY))
        c.roundRect(0, 0, self.width, self.height, 2.5, fill=1, stroke=0)
        c.setFillColor(HexColor(GOLD))
        c.roundRect(0, 0, 0.13 * cm, self.height, 2, fill=1, stroke=0)
        c.setFillColor(HexColor(GOLD_LIGHT))
        c.setFont(FONT_BOLD, 10.5)
        c.drawString(0.38 * cm, 0.33 * cm, self.number)
        c.setFillColor(HexColor(WHITE))
        c.setFont(FONT_BOLD, 11.5)
        c.drawString(1.35 * cm, 0.33 * cm, self.title)
        c.restoreState()


class MetricStrip(Flowable):
    def __init__(self, items: list[tuple[str, str, str]],
                 width: float = CONTENT_W, height: float = 2.2 * cm):
        super().__init__()
        self.items = items
        self.width = width
        self.height = height

    def wrap(self, availWidth, availHeight):
        self.width = min(self.width, availWidth)
        return self.width, self.height

    def draw(self):
        c = self.canv
        n = max(1, len(self.items))
        gap = 0.18 * cm
        card_w = (self.width - gap * (n - 1)) / n
        h = self.height
        for i, (value, label, accent) in enumerate(self.items):
            x = i * (card_w + gap)
            c.saveState()
            c.setFillColor(HexColor(GRID))
            c.roundRect(x + 0.03 * cm, 0.03 * cm, card_w, h - 0.03 * cm, 2.5,
                        fill=1, stroke=0)
            c.setFillColor(HexColor(WHITE))
            c.roundRect(x, 0, card_w, h, 2.5, fill=1, stroke=0)
            c.setFillColor(HexColor(accent))
            c.roundRect(x, h - 0.11 * cm, card_w, 0.11 * cm, 2, fill=1, stroke=0)
            c.setFillColor(HexColor(NAVY))
            c.setFont(FONT_BOLD, 15.5)
            c.drawString(x + 0.28 * cm, h - 0.92 * cm, value)
            c.setFillColor(HexColor(MUTED))
            c.setFont(FONT_BOLD, 5.6)
            lines = simpleSplit(label.upper(), FONT_BOLD, 5.6, card_w - 0.5 * cm)[:2]
            y = 0.48 * cm
            for line in reversed(lines):
                c.drawString(x + 0.28 * cm, y, line)
                y += 0.24 * cm
            c.restoreState()


# ---------------------------------------------------------------------------
# Builder
# ---------------------------------------------------------------------------

class ReportBuilder:
    def __init__(self, ctx: ReportContext):
        self.ctx = ctx
        self.s = self._styles()
        self.meta = ctx.report.meta
        self.stats = ctx.stats
        self.content = ctx.content
        self.nar = ctx.narrative
        self.df = ctx.report.df

    # ------------------------------------------------------------------
    # Estilos
    # ------------------------------------------------------------------
    def _styles(self) -> dict[str, ParagraphStyle]:
        base = dict(fontName=FONT_REGULAR, textColor=HexColor(INK))
        s: dict[str, ParagraphStyle] = {}
        s["body"] = ParagraphStyle(
            "body", **base, fontSize=9.35, leading=14.0,
            alignment=TA_JUSTIFY, spaceAfter=6,
        )
        s["lead"] = ParagraphStyle(
            "lead", fontName=FONT_REGULAR, fontSize=10.15, leading=15.4,
            textColor=HexColor(NAVY), spaceAfter=7,
        )
        s["bullet"] = ParagraphStyle(
            "bullet", **base, fontSize=9.0, leading=13.2,
            leftIndent=12, bulletIndent=2, spaceAfter=3.5,
            bulletFontName=FONT_BOLD, bulletFontSize=7,
            bulletColor=HexColor(GOLD),
        )
        s["bullet_small"] = ParagraphStyle(
            "bullet_small", parent=s["bullet"], fontSize=8.2, leading=11.8,
            spaceAfter=2.5,
        )
        s["small"] = ParagraphStyle(
            "small", fontSize=7.9, leading=11.0, textColor=HexColor(MUTED),
        )
        s["tiny"] = ParagraphStyle(
            "tiny", fontSize=7.0, leading=9.4, textColor=HexColor(MUTED),
        )
        s["caption"] = ParagraphStyle(
            "caption", fontSize=7.1, leading=9.5, textColor=HexColor(MUTED),
            alignment=TA_CENTER, spaceBefore=3, spaceAfter=7,
            fontName=FONT_ITALIC,
        )
        s["h2"] = ParagraphStyle(
            "h2", fontName=FONT_BOLD, fontSize=12.2, leading=15.0,
            textColor=HexColor(NAVY), spaceBefore=2, spaceAfter=2,
        )
        s["h3"] = ParagraphStyle(
            "h3", fontName=FONT_BOLD, fontSize=10.1, leading=12.8,
            textColor=HexColor(NAVY), spaceBefore=9, spaceAfter=3,
        )
        s["rec_title"] = ParagraphStyle(
            "rec_title", fontName=FONT_BOLD, fontSize=9.6, leading=12.4,
            textColor=HexColor(NAVY), spaceBefore=7, spaceAfter=2,
        )
        s["table_cell"] = ParagraphStyle(
            "table_cell", fontName=FONT_REGULAR, fontSize=7.55, leading=9.35,
            textColor=HexColor(INK),
        )
        s["table_cell_r"] = ParagraphStyle(
            "table_cell_r", parent=s["table_cell"], alignment=TA_RIGHT,
        )
        s["table_cell_c"] = ParagraphStyle(
            "table_cell_c", parent=s["table_cell"], alignment=TA_CENTER,
        )
        s["table_small"] = ParagraphStyle(
            "table_small", fontName=FONT_REGULAR, fontSize=6.85, leading=8.35,
            textColor=HexColor(INK),
        )
        s["table_small_r"] = ParagraphStyle(
            "table_small_r", parent=s["table_small"], alignment=TA_RIGHT,
        )
        s["table_small_c"] = ParagraphStyle(
            "table_small_c", parent=s["table_small"], alignment=TA_CENTER,
        )
        s["table_tiny"] = ParagraphStyle(
            "table_tiny", fontName=FONT_REGULAR, fontSize=6.15, leading=7.45,
            textColor=HexColor(INK),
        )
        s["table_tiny_c"] = ParagraphStyle(
            "table_tiny_c", parent=s["table_tiny"], alignment=TA_CENTER,
        )
        s["table_header"] = ParagraphStyle(
            "table_header", fontName=FONT_BOLD, fontSize=6.95, leading=8.4,
            textColor=HexColor(WHITE),
        )
        s["table_header_c"] = ParagraphStyle(
            "table_header_c", parent=s["table_header"], alignment=TA_CENTER,
        )
        s["quote"] = ParagraphStyle(
            "quote", fontName=FONT_ITALIC, fontSize=8.45, leading=11.9,
            textColor=HexColor(INK), spaceAfter=4,
        )
        s["quote_attr"] = ParagraphStyle(
            "quote_attr", fontName=FONT_REGULAR, fontSize=6.8, leading=9.0,
            textColor=HexColor(MUTED),
        )
        s["callout_label"] = ParagraphStyle(
            "callout_label", fontName=FONT_BOLD, fontSize=6.6, leading=8.2,
            textColor=HexColor(TEAL), spaceAfter=1,
        )
        s["callout_text"] = ParagraphStyle(
            "callout_text", fontName=FONT_REGULAR, fontSize=8.35, leading=11.7,
            textColor=HexColor(INK), alignment=TA_JUSTIFY,
        )
        s["toc"] = ParagraphStyle(
            "toc", fontName=FONT_REGULAR, fontSize=7.8, leading=10.6,
            textColor=HexColor(INK),
        )
        s["toc_num"] = ParagraphStyle(
            "toc_num", fontName=FONT_BOLD, fontSize=7.8, leading=10.6,
            textColor=HexColor(GOLD),
        )
        return s

    def P(self, text: Any, style: str = "body") -> Paragraph:
        return Paragraph(esc(text).replace("\n", "<br/>"), self.s[style])

    def raw(self, text: str, style: str = "body") -> Paragraph:
        return Paragraph(text, self.s[style])

    # ------------------------------------------------------------------
    # Componentes
    # ------------------------------------------------------------------
    def section(self, number: int, title: str, key: str) -> list[Any]:
        return [
            Bookmark(key, f"{number}. {title}", 0),
            Spacer(1, 1.5),
            SectionBanner(number, title),
            Spacer(1, 7),
        ]

    def h2(self, text: str, width: float = CONTENT_W, key: str | None = None) -> list[Any]:
        out: list[Any] = []
        if key:
            out.append(Bookmark(key, text, 1))
        bar = Table(
            [["", self.P(text, "h2")]],
            colWidths=[0.10 * cm, width - 0.10 * cm],
        )
        bar.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), HexColor(GOLD)),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        out += [Spacer(1, 5), bar, Spacer(1, 3)]
        return out

    def h3(self, text: str) -> Paragraph:
        return self.P(text, "h3")

    def bullets(self, items: list[str], style: str = "bullet") -> list[Any]:
        return [Paragraph(esc(item), self.s[style], bulletText="•") for item in items]

    def callout(self, text: str, label: str = "Leitura", accent: str = TEAL,
                bg: str = LIGHT, width: float = CONTENT_W) -> Table:
        content = [
            self.raw(f'<font color="{accent}">{esc(label.upper())}</font>',
                     "callout_label"),
            self.P(text, "callout_text"),
        ]
        table = Table([[content]], colWidths=[width])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), HexColor(bg)),
            ("LINEBEFORE", (0, 0), (0, 0), 2.8, HexColor(accent)),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        return table

    def quote(self, excerpt: dict[str, Any]) -> Table:
        text = excerpt.get("texto", "")
        attr = (
            f"{excerpt.get('linha', '')} • {excerpt.get('municipio', '')} • "
            f"{excerpt.get('data', '')} • criticidade "
            f"{excerpt.get('criticidade', 0)}/100"
        )
        content = [
            Paragraph(f"“{esc(text)}”", self.s["quote"]),
            self.P(attr, "quote_attr"),
        ]
        table = Table([[content]], colWidths=[CONTENT_W])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), HexColor(ROSE_LIGHT)),
            ("LINEBEFORE", (0, 0), (0, 0), 2.4, HexColor(RED_DARK)),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        return table

    def chart(self, key: str, caption: str, reading_key: str | None = None,
              width_cm: float = 16.0, max_h_cm: float = 10.9) -> list[Any]:
        path = self.ctx.charts.get(key)
        if not path or not Path(path).exists():
            return []
        try:
            with PILImage.open(path) as image:
                px_w, px_h = image.size
            aspect = px_h / px_w if px_w else 0.6
            width = width_cm * cm
            height = width * aspect
            if height > max_h_cm * cm:
                height = max_h_cm * cm
                width = height / aspect if aspect else width
            image = RLImage(str(path), width=width, height=height)
            image.hAlign = "CENTER"
        except Exception:
            return []
        self.ctx.fig_count += 1
        n = self.ctx.fig_count
        parts: list[Any] = [
            Spacer(1, 5),
            image,
            self.raw(
                f"<b>Gráfico {n} –</b> {esc(caption)} "
                f"<font color='{MUTED}'>Fonte: SATU; elaboração SIRMO/STIM.</font>",
                "caption",
            ),
        ]
        reading = self.nar.get("leituras", {}).get(reading_key or "")
        if reading:
            parts += [self.callout(reading), Spacer(1, 5)]
        return parts

    # ------------------------------------------------------------------
    # Tabelas
    # ------------------------------------------------------------------
    def _cell(self, value: Any, align: str, size: str) -> Paragraph:
        style = {
            ("L", "normal"): "table_cell",
            ("R", "normal"): "table_cell_r",
            ("C", "normal"): "table_cell_c",
            ("L", "small"): "table_small",
            ("R", "small"): "table_small_r",
            ("C", "small"): "table_small_c",
            ("L", "tiny"): "table_tiny",
            ("R", "tiny"): "table_tiny",
            ("C", "tiny"): "table_tiny_c",
        }.get((align, size), "table_cell")
        if isinstance(value, Flowable):
            return value
        return self.P(value, style)

    def make_table(self, header: list[str], rows: list[list[Any]],
                   widths_cm: list[float], aligns: list[str] | None = None,
                   size: str = "small", total_row: bool = False,
                   repeat: bool = False, header_size: str = "normal",
                   width: float = CONTENT_W) -> Table:
        aligns = aligns or ["L"] * len(header)
        if len(aligns) != len(header):
            aligns = (aligns + ["L"] * len(header))[:len(header)]
        header_cells = [
            self.P(text, "table_header_c" if align == "C" else "table_header")
            for text, align in zip(header, aligns)
        ]
        body: list[list[Any]] = []
        for row in rows:
            body.append([
                self._cell(value, align, size)
                for value, align in zip(row, aligns)
            ])
        table_data = [header_cells] + body
        table_cls = LongTable if repeat else Table
        table = table_cls(table_data, colWidths=[w * cm for w in widths_cm],
                          repeatRows=1 if repeat else 0)
        commands: list[tuple] = [
            ("BACKGROUND", (0, 0), (-1, 0), HexColor(NAVY)),
            ("TEXTCOLOR", (0, 0), (-1, 0), HexColor(WHITE)),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3.2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
            ("LEFTPADDING", (0, 0), (-1, -1), 3.5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3.5),
            ("LINEBELOW", (0, 0), (-1, -1), 0.35, HexColor(GRID)),
            ("BOX", (0, 0), (-1, -1), 0.5, HexColor(GRID)),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [HexColor(WHITE), HexColor(LIGHT)]),
        ]
        if total_row and rows:
            commands += [
                ("BACKGROUND", (0, len(rows)), (-1, len(rows)), HexColor(GOLD_PALE)),
                ("LINEABOVE", (0, len(rows)), (-1, len(rows)), 1.0, HexColor(GOLD)),
                ("FONTNAME", (0, len(rows)), (-1, len(rows)), FONT_BOLD),
            ]
        table.setStyle(TableStyle(commands))
        table.hAlign = "LEFT"
        return table

    # ------------------------------------------------------------------
    # Story
    # ------------------------------------------------------------------
    def build(self) -> list[Any]:
        story: list[Any] = [NextPageTemplate("portrait"), PageBreak()]
        story += self.section_1()
        story += [PageBreak()]
        story += self.section_2()
        story += [PageBreak()]
        story += self.section_3()
        story += [PageBreak()]
        story += self.section_4()
        story += [PageBreak()]
        story += self.section_5()
        story += [CondPageBreak(9 * cm)]
        story += self.section_6()
        if self.ctx.options.get("modo", "completo") != "sucinto":
            if self.ctx.options.get("anexo", True):
                story += [NextPageTemplate("landscape"), PageBreak()]
            else:
                story += [PageBreak()]
            story += self.section_7()
        else:
            story += [Spacer(1, 8)]
            story += [self.P(
                "Versão sucinta. A versão completa inclui análise de conteúdo "
                "detalhada, perfil por consórcio e Anexo I com a relação "
                "completa das ocorrências.", "small",
            )]
        story += [Spacer(1, 8), self.P("Fim do relatório.", "small")]
        return story

    # ------------------------------------------------------------------
    # Seção 1
    # ------------------------------------------------------------------
    def section_1(self) -> list[Any]:
        total = self.stats["total"]
        crit = self.content["criticidade_resumo"]
        modo = self.ctx.options.get("modo", "completo")
        out = self.section(1, "Sumário Executivo", "sec1")
        out.append(MetricStrip([
        (f"{total}", count_label(total, "Manifestação", "Manifestações"), GRAPHITE),
        (f"{self.stats['media_dia']:.1f}".replace(".", ","), "Média por dia", RED),
        (f"{self.stats['qualidade']['n_linhas']}",
         count_label(self.stats['qualidade']['n_linhas'],
                     "Linha citada", "Linhas citadas"), GRAPHITE_LIGHT),
        (f"{self.stats['qualidade']['n_municipios']}",
         count_label(self.stats['qualidade']['n_municipios'],
                     "Município", "Municípios"), ROSE_DARK),
            (f"{crit['alta']}", "Alta criticidade", RED_DARK),
        ]))
        out.append(Spacer(1, 10))
        for i, paragraph in enumerate(self.nar["resumo"]):
            out.append(self.P(paragraph, "lead" if i == 0 else "body"))
        out.append(Spacer(1, 3))
        out += self.h2("Principais achados do período", key="sec1_achados")
        findings = self.nar["achados"][:6]
        box = Table([[self.bullets(findings, "bullet_small")]], colWidths=[CONTENT_W])
        box.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), HexColor(GOLD_PALE)),
            ("LINEBEFORE", (0, 0), (0, 0), 3.0, HexColor(GOLD)),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        out.append(box)
        out.append(Spacer(1, 10))
        out += self.h2("Neste relatório", key="sec1_toc")
        if modo == "sucinto":
            toc_rows = [
                ["1", "Sumário executivo", "2", "Escopo, fonte e método"],
                ["3", "Rankings e panorama", "4", "Análise de conteúdo resumida"],
                ["5", "Focos de fiscalização", "6", "Conclusões e recomendações"],
            ]
        else:
            toc_rows = [
                ["1", "Sumário executivo", "2", "Escopo, fonte e método"],
                ["3", "Panorama quantitativo", "4", "Análise de conteúdo"],
                ["5", "Correlações e focos de fiscalização", "6", "Conclusões e recomendações"],
                ["7", "Anexos e dicionário de temas", "", ""],
            ]
        toc_table = Table(
            [[self.P(a, "toc_num"), self.P(b, "toc"), self.P(c, "toc_num"), self.P(d, "toc")]
             for a, b, c, d in toc_rows],
            colWidths=[0.8 * cm, 7.4 * cm, 0.8 * cm, 8.0 * cm],
        )
        toc_table.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        out.append(toc_table)
        out.append(Spacer(1, 5))
        if modo == "sucinto":
            note = (
                "Documento de uso interno, elaborado como subsídio à "
                "fiscalização da STIM junto ao SINTRAM. Esta versão sucinta "
                "prioriza rankings e recomendações; a íntegra das manifestações "
                "consta na versão completa."
            )
        else:
            note = (
                "Documento de uso interno, elaborado como subsídio à "
                "fiscalização da STIM junto ao SINTRAM. A íntegra das "
                "manifestações consta no Anexo I."
            )
        out.append(self.P(note, "small"))
        return out

    # ------------------------------------------------------------------
    # Seção 2
    # ------------------------------------------------------------------
    def section_2(self) -> list[Any]:
        meta = self.meta
        modo = self.ctx.options.get("modo", "completo")
        out = self.section(2, "Escopo, fonte e método", "sec2")
        out += self.h2("2.1 Base de dados", key="sec2_base")
        out.append(self.P(self.nar["metodologia"][0], "body"))
        info_rows = [
            ["Arquivo de origem", Path(self.ctx.report.source_path).name],
            ["Período de referência", f"{fmt_date(meta['periodo_inicio'])} a {fmt_date(meta['periodo_fim'])}"],
            ["Data do relatório SATU", str(meta.get("data_relatorio", "—"))],
            ["Total de registros lidos", f"{meta['total']}"],
            ["Unidade responsável", "STIM – Superintendência de Transporte Coletivo Intermunicipal e Metropolitano"],
            ["Vinculação", "SUBMOB-SEINFRA – Secretaria de Estado de Infraestrutura e Mobilidade"],
            ["Geração do PDF", self.ctx.generated_at.strftime("%d/%m/%Y %H:%M")],
        ]
        out.append(self.make_table(
            ["Item", "Conteúdo"],
            [[a, b] for a, b in info_rows],
            [4.2, 12.7], ["L", "L"], size="small",
        ))
        out.append(Spacer(1, 4))

        out += self.h2("2.2 Tratamento e classificação", key="sec2_tratamento")
        out.append(self.P(self.nar["metodologia"][1], "body"))
        out.append(self.P(self.nar["metodologia"][2], "body"))

        out += self.h2("2.3 Índice de criticidade", key="sec2_criticidade")
        out.append(self.P(self.nar["metodologia"][3], "body"))
        out.append(self.make_table(
            ["Faixa", "Leitura"],
            [[label, desc] for label, desc in self.nar["criticidade_legenda"]],
            [4.2, 12.7], ["L", "L"], size="small",
        ))
        out.append(Spacer(1, 3))

        out += self.h2("2.4 Qualidade da base e limitações", key="sec2_qualidade")
        out.append(self.P(self.nar["metodologia"][5], "body"))
        if self.ctx.warnings:
            out.append(self.callout(
                " | ".join(self.ctx.warnings), label="Avisos de consistência",
                accent=ORANGE, bg="#F8EFE7",
            ))
            out.append(Spacer(1, 4))
        if modo == "sucinto":
            note = (
                "As limitações metodológicas completas estão na versão "
                "completa do relatório. Em síntese, a base é autodeclaratória, "
                "a classificação temática é lexical e os percentuais de tipo de "
                "demanda e de temas não são mutuamente exclusivos; a leitura "
                "deve ser complementada pela apuração individual dos casos "
                "prioritários."
            )
        else:
            note = (
                "As limitações metodológicas completas estão detalhadas no "
                "Anexo III. Em síntese, a base é autodeclaratória, a "
                "classificação temática é lexical e os percentuais de tipo de "
                "demanda e de temas não são mutuamente exclusivos; a leitura "
                "deve ser complementada pela apuração individual dos casos "
                "prioritários."
            )
        out.append(self.P(note, "small"))
        return out

    # ------------------------------------------------------------------
    # Seção 3
    # ------------------------------------------------------------------
    def section_3(self) -> list[Any]:
        modo = self.ctx.options.get("modo", "completo")
        periodicidade = self.meta.get("periodicidade", "Mensal")
        title = "Rankings e panorama" if modo == "sucinto" else "Panorama quantitativo"
        out = self.section(3, title, "sec3")
        out.append(self.P(
            "Esta seção organiza a base em dimensões de gestão: tipo de "
            "ocorrência, meio de entrada, família e tipo de demanda, "
            "consórcio/empresa, linha, município e veículo. Cada gráfico é "
            "acompanhado de uma leitura sintética e, quando aplicável, de "
            "tabela de apoio.",
            "body",
        ))

        out += self.h2("3.1 Tipo de ocorrência e meio de entrada", key="sec3_tipo")
        out += self.chart(
            "tipo_ocorrencia",
            "Distribuição das manifestações por tipo de ocorrência e meio de entrada.",
            "tipo_ocorrencia", width_cm=15.8, max_h_cm=8.4,
        )

        out += self.h2("3.2 Evolução temporal", key="sec3_tempo")
        if periodicidade == "Diário":
            out += self.chart(
                "horas", "Distribuição das manifestações pela hora de inclusão no SATU.",
                "horas", width_cm=16.2, max_h_cm=8.2,
            )
        elif periodicidade == "Anual":
            out += self.chart(
                "mensal", "Distribuição mensal das manifestações no período.",
                "mensal", width_cm=16.0, max_h_cm=8.4,
            )
            out += self.chart(
                "semana", "Distribuição das manifestações pelo dia da semana de inclusão.",
                "semana", width_cm=15.8, max_h_cm=8.0,
            )
            out += self.chart(
                "horas", "Distribuição das manifestações pela hora de inclusão no SATU.",
                "horas", width_cm=16.2, max_h_cm=8.2,
            )
        else:
            out += self.chart(
                "diario", "Evolução diária das manifestações no período de referência.",
                "diario", width_cm=16.4, max_h_cm=8.4,
            )
            out += self.chart(
                "semana", "Distribuição das manifestações pelo dia da semana de inclusão.",
                "semana", width_cm=15.8, max_h_cm=8.0,
            )
            out += self.chart(
                "horas", "Distribuição das manifestações pela hora de inclusão no SATU.",
                "horas", width_cm=16.2, max_h_cm=8.2,
            )

        out.append(CondPageBreak(11.0 * cm))
        out += self.h2("3.3 Famílias e tipos de demanda", key="sec3_demanda")
        out += self.chart(
            "familias", "Famílias de tipo de demanda mais frequentes.",
            "familias", width_cm=15.6, max_h_cm=10.4,
        )
        out += self.chart(
            "tipos_demanda", "Tipos de demanda mais frequentes, incluindo combinações.",
            "tipos_demanda", width_cm=15.6, max_h_cm=11.0,
        )

        out.append(CondPageBreak(11.0 * cm))
        out += self.h2("3.4 Consórcios e empresas", key="sec3_consorcios")
        out += self.chart(
            "consorcios", "Manifestações por consórcio/empresa.",
            "consorcios", width_cm=15.4, max_h_cm=9.0,
        )
        cons_rows = []
        for c in self.stats["consorcios"]:
            cons_rows.append([
                c["nome"], f"{c['count']}", f"{c['pct']:.1f}".replace(".", ",") + "%",
                f"{c['linhas']}", f"{c['municipios']}",
                c["top_familia"],
                f"{c['criticidade_media']:.1f}".replace(".", ",") if c["criticidade_media"] is not None else "—",
                f"{c['alta_pct']:.1f}".replace(".", ",") + "%",
            ])
        out.append(Spacer(1, 4))
        out.append(self.make_table(
            ["Consórcio / empresa", "N", "%", "Lin.", "Mun.", "Família principal", "Crit.", "% alta"],
            cons_rows, [4.5, 0.9, 1.0, 1.0, 0.9, 4.7, 1.1, 1.2],
            ["L", "R", "R", "C", "C", "L", "C", "C"], size="tiny",
        ))
        out.append(self.P(
            "Crit. = índice médio de criticidade (0 a 100); % alta = proporção "
            "de relatos na faixa alta.", "tiny",
        ))

        out.append(CondPageBreak(11.0 * cm))
        out += self.h2("3.5 Linhas com maior incidência", key="sec3_linhas")
        out += self.chart(
            "linhas", "Linhas com maior número de ocorrências no período.",
            "linhas", width_cm=15.8, max_h_cm=11.2,
        )
        line_rows = []
        for item in self.stats["linhas_top"][:15]:
            line_rows.append([
                item["linha"], f"{item['count']}",
                f"{item['pct']:.1f}".replace(".", ",") + "%",
                item["consorcio_curto"], item["municipio"],
                item["top_familia"],
                f"{item['criticidade_media']:.1f}".replace(".", ",") if item["criticidade_media"] is not None else "—",
            ])
        out.append(Spacer(1, 4))
        out.append(self.make_table(
            ["Linha", "N", "%", "Consórcio", "Município", "Família principal", "Crit."],
            line_rows, [4.9, 0.8, 0.9, 2.7, 2.4, 4.5, 1.0],
            ["L", "R", "R", "L", "L", "L", "C"], size="tiny",
        ))

        out.append(CondPageBreak(11.0 * cm))
        out += self.h2("3.6 Municípios da ocorrência", key="sec3_municipios")
        out += self.chart(
            "municipios", "Manifestações por município da ocorrência.",
            "municipios", width_cm=15.6, max_h_cm=10.6,
        )
        mun_rows = []
        for item in self.stats["municipios"][:12]:
            mun_rows.append([
                item["municipio"], f"{item['count']}",
                f"{item['pct']:.1f}".replace(".", ",") + "%",
                item["consorcio_curto"], item["top_familia"],
                f"{item['criticidade_media']:.1f}".replace(".", ",") if item["criticidade_media"] is not None else "—",
                f"{item['linhas']}",
            ])
        out.append(Spacer(1, 4))
        out.append(self.make_table(
            ["Município", "N", "%", "Consórcio principal", "Família principal", "Crit.", "Linhas"],
            mun_rows, [3.2, 0.8, 0.9, 3.4, 5.4, 1.0, 1.1],
            ["L", "R", "R", "L", "L", "C", "C"], size="tiny",
        ))

        out.append(CondPageBreak(11.0 * cm))
        out += self.h2("3.7 Veículos com maior recorrência", key="sec3_veiculos")
        out += self.chart(
            "veiculos", "Veículos com mais ocorrências identificadas por placa.",
            "veiculos", width_cm=15.6, max_h_cm=10.8,
        )
        veic_rows = []
        for item in self.stats.get("veiculos_top", [])[:15]:
            veic_rows.append([
                item["display"], f"{item['count']}",
                f"{item['pct']:.1f}".replace(".", ",") + "%",
                item["consorcio_curto"], item["linha"],
                item["municipio"], item["top_familia"],
                f"{item['criticidade_media']:.1f}".replace(".", ",") if item["criticidade_media"] is not None else "—",
            ])
        out.append(Spacer(1, 4))
        out.append(self.make_table(
            ["Placa / Nº", "N", "%", "Consórcio", "Linha", "Município", "Família principal", "Crit."],
            veic_rows, [2.6, 0.7, 0.8, 2.4, 4.2, 2.1, 3.2, 0.9],
            ["L", "R", "R", "L", "L", "L", "L", "C"], size="tiny",
        ))
        veic_pct = f"{self.stats.get('veiculos_pct_total', 0):.1f}".replace(".", ",")
        out.append(self.P(
            f"Placa/prefixo identificado em "
            f"{count_label(self.stats.get('veiculos_identificados', 0), 'registro', 'registros')} "
            f"({veic_pct}% do total). O ranking considera apenas os registros "
            f"com veículo identificado; a mesma placa pode aparecer em linhas "
            f"distintas.",
            "tiny",
        ))
        return out


    # ------------------------------------------------------------------
    # Seção 4
    # ------------------------------------------------------------------
    def section_4(self) -> list[Any]:
        modo = self.ctx.options.get("modo", "completo")
        if modo == "sucinto":
            out = self.section(4, "Análise de conteúdo resumida", "sec4")
            out.append(self.P(
                "A versão sucinta mantém a leitura temática essencial e a "
                "distribuição de criticidade. A íntegra dos temas, os trechos "
                "por categoria e o perfil por consórcio estão na versão completa.",
                "body",
            ))
            out += self.h2("4.1 Temas identificados", key="sec4_temas")
            out += self.chart(
                "temas", "Temas identificados nas informações complementares.",
                "temas", width_cm=15.7, max_h_cm=11.0,
            )
            out += self.h2("4.2 Índice de criticidade", key="sec4_criticidade")
            out += self.chart(
                "criticidade", "Distribuição do índice de criticidade dos relatos.",
                "criticidade", width_cm=14.4, max_h_cm=7.4,
            )
            out.append(self.make_table(
                ["Faixa", "Leitura"],
                [[label, desc] for label, desc in self.nar["criticidade_legenda"]],
                [4.2, 12.7], ["L", "L"], size="small",
            ))
            out.append(CondPageBreak(6.5 * cm))
            out += self.h2("4.3 Casos de maior criticidade", key="sec4_casos")
            case_rows = []
            for case in self.nar["casos_criticos"]:
                case_rows.append([
                    case["num"], case["data"], case["linha"], case["empresa"],
                    case["municipio"], f"{case['score']}",
                    " | ".join(case["temas"][:2]),
                ])
            out.append(self.make_table(
                ["Nº", "Data", "Linha", "Consórcio", "Município", "Crit.", "Temas"],
                case_rows, [1.7, 1.4, 4.3, 2.5, 2.3, 1.0, 3.9],
                ["L", "C", "L", "L", "L", "C", "L"], size="tiny",
            ))
            return out

        out = self.section(4, "Análise de conteúdo", "sec4")
        out.append(self.P(
            "A análise de conteúdo examina as descrições livres das "
            "informações complementares. O objetivo é identificar padrões "
            "temáticos, expressões recorrentes, grau de criticidade e "
            "evidências qualitativas que expliquem a experiência do usuário. "
            "Trata-se de uma leitura assistida por regras lexicais, e não de "
            "uma inferência automática de responsabilidade.",
            "body",
        ))
        out.append(CondPageBreak(7.0 * cm))
        out += self.h2("4.1 Temas identificados", key="sec4_temas")
        out += self.chart(
            "temas", "Temas identificados nas informações complementares.",
            "temas", width_cm=15.7, max_h_cm=11.0,
        )
        out.append(self.P(
            "Os temas são multivalorados: um mesmo relato pode abordar "
            "pontualidade, conservação e segurança, por exemplo. Os "
            "percentuais indicam a proporção de manifestações em que o tema "
            "foi identificado, não uma partição exclusiva da base.",
            "small",
        ))

        out.append(CondPageBreak(7.0 * cm))
        out += self.h2("4.2 Expressões recorrentes", key="sec4_palavras")
        out += self.chart(
            "keywords", "Expressões mais recorrentes nas descrições.",
            "keywords", width_cm=15.6, max_h_cm=11.0,
        )

        out.append(CondPageBreak(7.0 * cm))
        out += self.h2("4.3 Índice de criticidade", key="sec4_criticidade")
        out += self.chart(
            "criticidade", "Distribuição do índice de criticidade dos relatos.",
            "criticidade", width_cm=14.4, max_h_cm=7.4,
        )
        out.append(self.make_table(
            ["Faixa", "Leitura"],
            [[label, desc] for label, desc in self.nar["criticidade_legenda"]],
            [4.2, 12.7], ["L", "L"], size="small",
        ))

        out.append(CondPageBreak(7.0 * cm))
        out += self.h2("4.4 Matriz consórcio/empresa x tema", key="sec4_matriz")
        out += self.chart(
            "heatmap", "Cruzamento entre consórcios/empresas e temas de conteúdo.",
            None, width_cm=16.2, max_h_cm=9.8,
        )
        out.append(self.P(
            "A matriz permite localizar combinações específicas, como "
            "conservação em um determinado consórcio ou pontualidade "
            "concentrada em outro. As células indicam o número de relatos em "
            "que o tema foi identificado.", "small",
        ))

        out.append(CondPageBreak(6.5 * cm))
        out += self.h2("4.5 Síntese interpretativa por tema", key="sec4_sintese")
        for theme in self.content["temas"]:
            out.append(self.h3(theme["label"]))
            paragraph = self.nar["temas"].get(theme["key"], "")
            if paragraph:
                out.append(self.P(paragraph, "body"))
            for excerpt in theme.get("excerpts", [])[:2]:
                out.append(self.quote(excerpt))
                out.append(Spacer(1, 3))
            out.append(Spacer(1, 2))

        out.append(CondPageBreak(6.5 * cm))
        out += self.h2("4.6 Casos de maior criticidade", key="sec4_casos")
        out.append(self.P(
            "A tabela abaixo reúne manifestações com maior índice de "
            "criticidade, selecionadas como amostra para apuração prioritária. "
            "Os trechos estão anonimizados e a íntegra consta no Anexo I.",
            "small",
        ))
        case_rows = []
        for case in self.nar["casos_criticos"]:
            case_rows.append([
                case["num"], case["data"], case["linha"], case["empresa"],
                case["municipio"], f"{case['score']}", " | ".join(case["temas"][:2]),
            ])
        out.append(self.make_table(
            ["Nº", "Data", "Linha", "Consórcio", "Município", "Crit.", "Temas"],
            case_rows, [1.7, 1.4, 4.3, 2.5, 2.3, 1.0, 3.9],
            ["L", "C", "L", "L", "L", "C", "L"], size="tiny",
        ))

        out.append(CondPageBreak(6.5 * cm))
        out += self.h2("4.7 Perfil qualitativo por consórcio/empresa", key="sec4_empresas")
        for empresa in self.nar["empresas"]:
            out.append(self.h3(empresa["nome"]))
            out.append(self.P(empresa["texto"], "body"))
        return out

    # ------------------------------------------------------------------
    # Seção 5
    # ------------------------------------------------------------------
    def _comparison_block(self) -> list[Any]:
        out: list[Any] = []
        if self.ctx.comparison:
            for paragraph in self.nar["comparativo"]:
                out.append(self.P(paragraph, "body"))
            rows = []
            for item in sorted(self.ctx.comparison["familias"],
                               key=lambda x: -x["anterior"])[:8]:
                rows.append([
                    item["label"], f"{item['anterior']}", f"{item['atual']}",
                    ("+" if item["abs"] > 0 else "") + f"{item['abs']}",
                    ("+" if (item["pct"] or 0) > 0 else "") +
                    (f"{item['pct']:.1f}".replace(".", ",") + "%"
                     if item["pct"] is not None else "—"),
                ])
            out.append(self.make_table(
                ["Família de demanda", "Anterior", "Atual", "Variação", "%"],
                rows, [7.8, 2.1, 2.1, 2.3, 2.2],
                ["L", "R", "R", "R", "R"], size="small",
            ))
        else:
            out.append(self.callout(
                self.nar["comparativo"][0], label="Histórico do SIRMO",
                accent=BLUE, bg=LIGHT_2,
            ))
        return out

    def _focus_box(self) -> Table:
        top_linhas = self.stats["linhas"][:5]
        top_cons = self.stats["consorcios"][:3]
        top_veic = self.stats.get("veiculos", [])[:3]
        top_temas = self.content["temas"][:3]
        focus = [
            "Linhas: " + "; ".join(
                f"{item['linha']} ({item['count']})" for item in top_linhas
            ) + ".",
            "Consórcios/empresas: " + "; ".join(
                f"{item['nome']} ({item['count']})" for item in top_cons
            ) + ".",
            "Temas: " + "; ".join(
                f"{item['label']} ({item['count']})" for item in top_temas
            ) + ".",
        ]
        if top_veic:
            focus.insert(1, "Veículos: " + "; ".join(
                f"{item['placa']} ({item['count']})" for item in top_veic
            ) + ".")
        focus.append(
            "Criticidade: " + f"{self.content['criticidade_resumo']['alta']} "
            f"relatos na faixa alta ("
            f"{self.content['criticidade_resumo']['alta_pct']:.1f}".replace(".", ",")
            + "% do total)."
        )
        box = Table([[self.bullets(focus, "bullet_small")]],
                    colWidths=[CONTENT_W])
        box.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), HexColor(LIGHT_2)),
            ("LINEBEFORE", (0, 0), (0, 0), 3.0, HexColor(TEAL)),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        return box

    def section_5(self) -> list[Any]:
        modo = self.ctx.options.get("modo", "completo")
        if modo == "sucinto":
            out = self.section(5, "Focos de fiscalização", "sec5")
            out.append(self.P(
                "A versão sucinta concentra a priorização de linhas, "
                "consórcios, veículos e temas. As tabelas analíticas completas "
                "estão na versão completa do relatório.",
                "body",
            ))
            out += self.h2("5.1 Focos prioritários", key="sec5_focos")
            out.append(self._focus_box())
            out.append(CondPageBreak(6.5 * cm))
            out += self.h2("5.2 Comparativo com o período anterior",
                           key="sec5_comparativo")
            out += self._comparison_block()
            return out

        out = self.section(5, "Correlações e focos de fiscalização", "sec5")
        out.append(self.P(
            "Esta seção cruza volume, recorrência e criticidade para indicar "
            "onde a fiscalização tende a obter maior efeito. A priorização "
            "combina a quantidade de manifestações, a persistência no período e a "
            "gravidade dos relatos.", "body",
        ))

        out += self.h2("5.1 Linhas com maior recorrência e criticidade", key="sec5_linhas")
        crit_lines = [item for item in self.stats["linhas"] if item["count"] >= 5][:12]
        rows = []
        for item in crit_lines:
            rows.append([
                item["linha"], f"{item['count']}", f"{item['dias']}",
                item["consorcio_curto"], item["municipio"], item["top_familia"],
                f"{item['criticidade_media']:.1f}".replace(".", ",") if item["criticidade_media"] is not None else "—",
                f"{item['alta_pct']:.1f}".replace(".", ",") + "%",
            ])
        out.append(self.make_table(
            ["Linha", "N", "Dias", "Consórcio", "Município", "Família principal", "Crit.", "% alta"],
            rows, [4.6, 0.8, 0.8, 2.7, 2.4, 4.2, 1.0, 1.1],
            ["L", "R", "C", "L", "L", "L", "C", "C"], size="tiny",
        ))
        out.append(self.P(
            "Dias = número de dias distintos com registro de ocorrência para a "
            "linha. Linhas com cinco ou mais ocorrências foram priorizadas.",
            "tiny",
        ))

        out.append(CondPageBreak(6.5 * cm))
        out += self.h2("5.2 Perfil de criticidade por consórcio/empresa", key="sec5_empresas")
        rows = []
        for item in self.stats["consorcios"]:
            rows.append([
                item["nome"], f"{item['count']}",
                f"{item['criticidade_media']:.1f}".replace(".", ",") if item["criticidade_media"] is not None else "—",
                f"{item['alta_pct']:.1f}".replace(".", ",") + "%",
                item["top_tema"] or "—", item["top_familia"],
            ])
        out.append(self.make_table(
            ["Consórcio / empresa", "N", "Crit.", "% alta", "Tema principal", "Família principal"],
            rows, [4.5, 0.9, 1.0, 1.1, 4.7, 4.2],
            ["L", "R", "C", "C", "L", "L"], size="tiny",
        ))
        out.append(self.P(
            "O tema principal refere-se à análise de conteúdo; a família "
            "principal refere-se ao tipo de demanda estruturado no SATU.",
            "tiny",
        ))

        out.append(CondPageBreak(6.5 * cm))
        out += self.h2("5.3 Comparativo com o período anterior", key="sec5_comparativo")
        out += self._comparison_block()

        out.append(CondPageBreak(6.5 * cm))
        out += self.h2("5.4 Focos prioritários", key="sec5_focos")
        out.append(self._focus_box())
        return out

    # ------------------------------------------------------------------
    # Seção 6
    # ------------------------------------------------------------------
    def section_6(self) -> list[Any]:
        out = self.section(6, "Conclusões e recomendações", "sec6")
        out += self.h2("6.1 Conclusões", key="sec6_conclusoes")
        for paragraph in self.nar["conclusao"]:
            out.append(self.P(paragraph, "body"))

        out.append(CondPageBreak(6.5 * cm))
        out += self.h2("6.2 Recomendações ao SINTRAM", key="sec6_recomendacoes")
        for i, rec in enumerate(self.nar["recomendacoes"], start=1):
            out.append(self.P(f"{i:02d}. {rec['titulo']}", "rec_title"))
            out.append(self.P(rec["texto"], "body"))

        out.append(CondPageBreak(6.5 * cm))
        out += self.h2("6.3 Encaminhamento", key="sec6_encaminhamento")
        out.append(self.callout(
            "O presente relatório e seus anexos constituem subsídio técnico "
            "para a atuação da STIM junto ao SINTRAM. Recomenda-se que a "
            "notificação e a apuração observem a ordem de prioridade indicada "
            "na seção 5, com preservação da íntegra das manifestações e dos "
            "dados pessoais dos usuários.",
            label="Encaminhamento", accent=RED_DARK, bg=ROSE_LIGHT,
        ))
        out.append(Spacer(1, 22))
        sign = Table([
            [self.P("____________________________________", "small"),
             self.P("____________________________________", "small")],
            [self.P("Elaboração técnica\nSIRMO / STIM", "small"),
             self.P("Aprovação\nSuperintendência – STIM", "small")],
        ], colWidths=[8.3 * cm, 8.3 * cm])
        sign.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        out.append(sign)
        out.append(Spacer(1, 12))
        out.append(self.P(
            f"Relatório gerado em "
            f"{self.ctx.generated_at.strftime('%d/%m/%Y às %H:%M')} pelo SIRMO. "
            "Documento de uso interno.", "tiny",
        ))
        return out

    # ------------------------------------------------------------------
    # Seção 7
    # ------------------------------------------------------------------
    def section_7(self) -> list[Any]:
        if not self.ctx.options.get("anexo", True):
            out = self.section(7, "Anexos", "sec7")
            out += self.h2("Anexo I – Relação completa das ocorrências",
                           key="sec7_anexo1")
            out.append(self.P(
                "O Anexo I não foi incluído nesta geração, conforme opção "
                "selecionada. A base completa permanece disponível no arquivo "
                "de origem do SATU e pode ser incluída em uma nova geração.",
                "small",
            ))
            out.append(Spacer(1, 6))
            out.append(PageBreak())
            out += self.annex_ii()
            out.append(PageBreak())
            out += self.annex_iii()
            return out

        out: list[Any] = [
            Bookmark("sec7", "7. Anexos", 0),
            Spacer(1, 1.5),
            SectionBanner(7, "Anexos", width=LAND_CONTENT_W),
            Spacer(1, 7),
        ]
        out += self.h2("Anexo I – Relação completa das ocorrências",
                       width=LAND_CONTENT_W, key="sec7_anexo1")
        out.append(self.P(
            "O Anexo I reproduz a relação completa das manifestações do "
            "período, com os campos essenciais para conferência e "
            "individualização. A tabela é ordenada por consórcio/empresa, linha "
            "e data. A coluna Criticidade informa o índice (0 a 100) e a faixa "
            "correspondente; a coluna Tema traz o primeiro tema identificado na "
            "análise de conteúdo. Os dados pessoais dos solicitantes não são "
            "reproduzidos; as descrições integrais permanecem no arquivo de "
            "origem do SATU.",
            "small",
        ))
        out.append(Spacer(1, 3))
        out += self.annex_table()
        out.append(NextPageTemplate("portrait"))
        out.append(PageBreak())
        out += self.annex_ii()
        out += [PageBreak()]
        out += self.annex_iii()
        return out

    def annex_table(self) -> list[Any]:
        out: list[Any] = []
        out.append(self.P(
            "Criticidade: índice / faixa. Tema: primeiro tema identificado. "
            "Fonte: SATU; elaboração SIRMO/STIM.",
            "tiny",
        ))
        out.append(Spacer(1, 4))
        df = self.df.sort_values(
            by=["consorcio_curto", "linha", "data"], kind="stable"
        )
        rows: list[list[Any]] = []
        for _, row in df.iterrows():
            tema = row["temas_list"][0] if row["temas_list"] else "—"
            tema = TEMA_ABREV.get(tema, tema)
            rows.append([
                row["num"],
                row["data_fmt"],
                textwrap.shorten(row["linha"], width=74, placeholder="…"),
                row["consorcio_curto"],
                TIPO_ABREV.get(row["tipo_demanda_principal"],
                                textwrap.shorten(row["tipo_demanda_principal"],
                                                width=46, placeholder="…")),
                row["municipio"],
                "OGE" if "OGE" in row["meio"] else "Site",
                f"{int(row['criticidade'])} / {row['criticidade_faixa']}",
                tema,
            ])
        header = ["Nº", "Data", "Linha", "Consórcio", "Tipo de demanda",
                  "Município", "Meio", "Criticidade", "Tema"]
        table = self.make_table(
            header, rows,
            [1.7, 1.4, 6.4, 3.4, 4.0, 2.6, 1.2, 1.8, 4.4],
            ["L", "C", "L", "L", "L", "L", "C", "C", "L"],
            size="tiny", repeat=True, width=LAND_CONTENT_W,
        )
        out.append(table)
        return out

    def annex_ii(self) -> list[Any]:
        out: list[Any] = []
        out += self.h2("Anexo II – Dicionário de temas da análise de conteúdo",
                       key="sec7_anexo2")
        out.append(self.P(
            "Os temas foram construídos para capturar dimensões distintas da "
            "experiência do usuário. Um relato pode ser enquadrado em mais de "
            "um tema, o que explica percentuais cuja soma supera 100%.",
            "small",
        ))
        rows = []
        for theme in self.content["temas"]:
            rows.append([
                theme["label"], theme["description"],
                f"{theme['count']}", f"{theme['pct']:.1f}".replace(".", ",") + "%",
            ])
        out.append(self.make_table(
            ["Tema", "Descrição", "N", "%"],
            rows, [4.4, 9.4, 1.1, 1.2],
            ["L", "L", "R", "R"], size="tiny",
        ))
        out.append(Spacer(1, 6))
        out += self.h2("Glossário de indicadores", key="sec7_glossario")
        gloss = [
            ("Manifestação", "Registro individual de ocorrência no SATU."),
            ("Tipo de demanda", "Classificação estruturada do assunto; pode ser multivalorada."),
            ("Família de demanda", "Agrupamento gerencial de tipos de demanda afins."),
            ("Índice de criticidade", "Escala de 0 a 100 para triagem de gravidade dos relatos."),
            ("Frequência por documento", "Número de manifestações que contêm o termo, e não a contagem bruta de ocorrências."),
            ("OGE", "Ouvidoria-Geral do Estado de Minas Gerais."),
            ("SATU", "Sistema de Atendimento ao Usuário do Transporte Metropolitano."),
            ("SINTRAM", "Sindicato das Empresas de Transporte de Passageiros Metropolitano."),
            ("RMBH", "Região Metropolitana de Belo Horizonte."),
        ]
        out.append(self.make_table(
            ["Termo", "Definição"],
            [[a, b] for a, b in gloss],
            [4.2, 12.7], ["L", "L"], size="small",
        ))
        return out

    def annex_iii(self) -> list[Any]:
        out: list[Any] = []
        out += self.h2("Anexo III – Notas técnicas e limitações",
                       key="sec7_anexo3")
        out.append(self.P(
            "Este relatório foi produzido de forma automatizada pelo SIRMO a "
            "partir da planilha exportada pelo SATU. A qualidade do resultado "
            "depende da integridade e do preenchimento da base de origem. "
            "Recomenda-se conferir o total de registros e o período antes de "
            "cada geração.", "body",
        ))
        out += self.bullets(self.nar["limitacoes"], "bullet_small")
        out.append(Spacer(1, 4))
        out.append(self.callout(
            "A classificação temática, o índice de criticidade e os trechos "
            "reproduzidos são instrumentos de triagem e apoio à decisão. "
            "Não substituem a análise individual, o contraditório ou a "
            "apuração técnica de cada manifestação.",
            label="Nota metodológica", accent=ORANGE, bg="#F8EFE7",
        ))
        out.append(Spacer(1, 10))
        out.append(self.P(
            "SIRMO – Sistema de Inteligência para Relatórios Mensais de "
            "Ocorrências. STIM / SUBMOB-SEINFRA.", "small",
        ))
        out.append(self.P(
            "Documento de uso interno. Vedada a reprodução sem autorização.",
            "tiny",
        ))
        return out


# ---------------------------------------------------------------------------
# Capa e páginas
# ---------------------------------------------------------------------------

def _wrap_canvas(c: canvas.Canvas, text: str, font: str, size: float,
                 max_width: float) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        test = (current + " " + word).strip()
        if c.stringWidth(test, font, size) <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _draw_text_block(c: canvas.Canvas, text: str, x: float, y: float,
                     max_width: float, font: str, size: float, color: str,
                     leading: float, max_lines: int | None = None) -> float:
    lines = _wrap_canvas(c, text, font, size, max_width)
    if max_lines:
        lines = lines[:max_lines]
    c.setFillColor(HexColor(color))
    c.setFont(font, size)
    for line in lines:
        c.drawString(x, y, line)
        y -= leading
    return y


def _draw_logo(c: canvas.Canvas, path: str | Path, x: float, y: float,
               w: float, h: float) -> None:
    try:
        with PILImage.open(path) as image:
            iw, ih = image.size
        if not iw or not ih:
            return
        scale = min(w / iw, h / ih)
        tw, th = iw * scale, ih * scale
        c.drawImage(str(path), x + (w - tw) / 2, y + (h - th) / 2,
                    width=tw, height=th, mask="auto")
    except Exception:
        return


def draw_cover(c: canvas.Canvas, ctx: ReportContext) -> None:
    meta = ctx.report.meta
    stats = ctx.stats
    crit = ctx.content["criticidade_resumo"]
    total = stats["total"]

    c._sirmo_cover = True
    c._sirmo_page_width = PAGE_W
    c._sirmo_right_margin = RM
    c._sirmo_page_number_y = 1.02 * cm

    c.setFillColor(HexColor(LIGHT))
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    # faixa superior em grafite, com triângulo inspirado na marca SEINFRA
    band_bottom = 0.630 * PAGE_H
    c.setFillColor(HexColor(GRAPHITE))
    c.rect(0, band_bottom, PAGE_W, PAGE_H - band_bottom, fill=1, stroke=0)

    c.saveState()
    triangle_fill = mix_hex(GRAPHITE, RED, 0.13)
    triangle_line = mix_hex(GRAPHITE, ROSE, 0.62)
    top = (PAGE_W * 0.815, PAGE_H - 5.15 * cm)
    left = (PAGE_W * 0.585, band_bottom + 0.75 * cm)
    right = (PAGE_W * 0.985, band_bottom + 0.75 * cm)
    p = c.beginPath()
    p.moveTo(*top)
    p.lineTo(*left)
    p.lineTo(*right)
    p.close()
    c.setFillColor(HexColor(triangle_fill))
    c.setStrokeColor(HexColor(triangle_line))
    c.setLineWidth(0.9)
    c.drawPath(p, fill=1, stroke=1)
    inner = 0.16
    top_i = (top[0], top[1] - (top[1] - left[1]) * inner)
    left_i = (left[0] + (top[0] - left[0]) * inner,
              left[1] + (top[1] - left[1]) * inner)
    right_i = (right[0] - (right[0] - top[0]) * inner,
               right[1] + (top[1] - right[1]) * inner)
    p2 = c.beginPath()
    p2.moveTo(*top_i)
    p2.lineTo(*left_i)
    p2.lineTo(*right_i)
    p2.close()
    c.setStrokeColor(HexColor(mix_hex(GRAPHITE, RED, 0.50)))
    c.setLineWidth(0.6)
    c.drawPath(p2, fill=0, stroke=1)
    for x, y in (top, left, right):
        c.setFillColor(HexColor(ROSE))
        c.circle(x, y, 3.0, stroke=0, fill=1)
        c.setFillColor(HexColor(RED_DARK))
        c.circle(x, y, 1.2, stroke=0, fill=1)
    c.restoreState()

    # filete vermelho/rosa da faixa
    c.setFillColor(HexColor(RED))
    c.rect(0, band_bottom, PAGE_W, 0.10 * cm, fill=1, stroke=0)
    c.setFillColor(HexColor(ROSE))
    c.rect(0, band_bottom + 0.10 * cm, PAGE_W, 0.05 * cm, fill=1, stroke=0)

    # cartão branco com a logo oficial da SEINFRA
    card_x, card_y = 1.45 * cm, band_bottom + 2.95 * cm
    card_w, card_h = 4.05 * cm, 3.85 * cm
    c.setFillColor(HexColor("#2B2B2A"))
    c.roundRect(card_x + 0.05 * cm, card_y - 0.05 * cm, card_w, card_h, 4,
                fill=1, stroke=0)
    c.setFillColor(HexColor(WHITE))
    c.roundRect(card_x, card_y, card_w, card_h, 4, fill=1, stroke=0)
    if ctx.seinfra_logo and Path(ctx.seinfra_logo).exists():
        _draw_logo(c, ctx.seinfra_logo, card_x + 0.22 * cm,
                   card_y + 0.18 * cm, card_w - 0.44 * cm,
                   card_h - 0.36 * cm)

    x_text = 6.05 * cm
    c.setFillColor(HexColor(ROSE))
    c.setFont(FONT_BOLD, 7.4)
    c.drawString(x_text, PAGE_H - 2.00 * cm, "GOVERNO DO ESTADO DE MINAS GERAIS")
    c.setFillColor(HexColor(WHITE))
    c.setFont(FONT_REGULAR, 7.0)
    c.drawString(x_text, PAGE_H - 2.48 * cm,
                 "SECRETARIA DE ESTADO DE INFRAESTRUTURA E MOBILIDADE")
    c.drawString(x_text, PAGE_H - 2.86 * cm,
                 "SUBMOB – SUBSECRETARIA DE MOBILIDADE")
    c.setStrokeColor(HexColor(RED))
    c.setLineWidth(0.9)
    c.line(x_text, PAGE_H - 3.27 * cm, PAGE_W - 1.55 * cm,
           PAGE_H - 3.27 * cm)
    c.setFillColor(HexColor(WHITE))
    c.setFont(FONT_BOLD, 19)
    c.drawString(x_text, PAGE_H - 4.18 * cm, "STIM")
    c.setFont(FONT_REGULAR, 6.9)
    c.setFillColor(HexColor("#E8DCDD"))
    _draw_text_block(
        c,
        "Superintendência de Transporte Coletivo Intermunicipal e Metropolitano",
        x_text, PAGE_H - 4.66 * cm, 9.6 * cm, FONT_REGULAR, 6.9,
        "#E8DCDD", 8.9, max_lines=2,
    )

    # lockup SIRMO na área branca, ao lado do selo de período
    lock_x = 380
    lock_y = 0.305 * PAGE_H
    if Path(ctx.emblem).exists():
        c.drawImage(str(ctx.emblem), lock_x, lock_y, width=1.15 * cm,
                    height=1.15 * cm, mask="auto")
    c.setFillColor(HexColor(GRAPHITE))
    c.setFont(FONT_BOLD, 11.0)
    c.drawString(lock_x + 1.38 * cm, lock_y + 0.62 * cm, "SIRMO")
    c.setFillColor(HexColor(RED))
    c.setFont(FONT_BOLD, 6.0)
    c.drawString(lock_x + 1.38 * cm, lock_y + 0.38 * cm,
                 "STIM / SUBMOB-SEINFRA")

    # título
    c.setFillColor(HexColor(RED))
    c.setFont(FONT_BOLD, 8.0)
    c.drawString(1.55 * cm, 0.525 * PAGE_H,
                 "SUBSÍDIO À FISCALIZAÇÃO • SINTRAM")
    c.setFillColor(HexColor(GRAPHITE))
    c.setFont(FONT_BOLD, 25)
    c.drawString(1.55 * cm, 0.455 * PAGE_H,
                 meta.get("titulo_relatorio", "Relatório Mensal de Ocorrências"))
    c.setFillColor(HexColor(GRAY))
    c.setFont(FONT_REGULAR, 10.0)
    _draw_text_block(
        c,
        "Transporte coletivo metropolitano da Região Metropolitana de Belo Horizonte",
        1.55 * cm, 0.412 * PAGE_H, 17.0 * cm, FONT_REGULAR, 10.0,
        GRAY, 12.5, max_lines=2,
    )

    # selo de período
    badge_x, badge_y = 1.55 * cm, 0.335 * PAGE_H
    badge_w, badge_h = 10.4 * cm, 0.78 * cm
    c.setFillColor(HexColor(ROSE_LIGHT))
    c.roundRect(badge_x, badge_y, badge_w, badge_h, 3, fill=1, stroke=0)
    c.setFillColor(HexColor(RED_DARK))
    c.setFont(FONT_BOLD, 7.3)
    c.drawString(
        badge_x + 0.28 * cm, badge_y + 0.27 * cm,
        f"{meta['periodo_label'].upper()}  •  "
        f"{meta.get('periodicidade', 'Mensal').upper()}",
    )
    if ctx.options.get("modo", "completo") == "sucinto":
        c.setFillColor(HexColor(RED))
        c.setFont(FONT_BOLD, 6.4)
        c.drawString(badge_x + 0.28 * cm, badge_y - 0.38 * cm,
                     "VERSÃO SUCINTA • RANKINGS")

    # cards
    cards = [
        (f"{total}", count_label(total, "Manifestação", "Manifestações"), GRAPHITE),
        (f"{stats['media_dia']:.1f}".replace(".", ","), "Média por dia", RED),
        (f"{stats['qualidade']['n_linhas']}",
         count_label(stats['qualidade']['n_linhas'],
                     "Linha citada", "Linhas citadas"), GRAPHITE_LIGHT),
        (f"{stats['qualidade']['n_municipios']}",
         count_label(stats['qualidade']['n_municipios'],
                     "Município", "Municípios"), ROSE_DARK),
        (f"{crit['alta']}", "Alta criticidade", RED_DARK),
    ]
    card_gap = 0.20 * cm
    card_x0 = 1.55 * cm
    cards_w = PAGE_W - 2 * 1.55 * cm
    card_w = (cards_w - card_gap * (len(cards) - 1)) / len(cards)
    card_h = 2.0 * cm
    card_y = 0.205 * PAGE_H
    for i, (value, label, accent) in enumerate(cards):
        x = card_x0 + i * (card_w + card_gap)
        c.setFillColor(HexColor(GRID))
        c.roundRect(x + 0.04 * cm, card_y - 0.04 * cm, card_w, card_h, 3,
                    fill=1, stroke=0)
        c.setFillColor(HexColor(WHITE))
        c.roundRect(x, card_y, card_w, card_h, 3, fill=1, stroke=0)
        c.setFillColor(HexColor(accent))
        c.roundRect(x, card_y + card_h - 0.13 * cm, card_w, 0.13 * cm, 2,
                    fill=1, stroke=0)
        c.setFillColor(HexColor(GRAPHITE))
        c.setFont(FONT_BOLD, 18.5)
        c.drawString(x + 0.30 * cm, card_y + 0.88 * cm, value)
        c.setFillColor(HexColor(GRAY))
        c.setFont(FONT_BOLD, 5.8)
        lines = simpleSplit(label.upper(), FONT_BOLD, 5.8,
                            card_w - 0.55 * cm)[:2]
        label_y = card_y + 0.34 * cm
        for line in reversed(lines):
            c.drawString(x + 0.30 * cm, label_y, line)
            label_y += 0.22 * cm

    # destaques
    box_x, box_y = 1.55 * cm, 0.070 * PAGE_H
    box_w, box_h = PAGE_W - 3.10 * cm, 0.105 * PAGE_H
    c.setFillColor(HexColor(ROSE_LIGHT))
    c.roundRect(box_x, box_y, box_w, box_h, 3, fill=1, stroke=0)
    c.setFillColor(HexColor(RED))
    c.roundRect(box_x, box_y, 0.11 * cm, box_h, 2, fill=1, stroke=0)
    c.setFillColor(HexColor(RED))
    c.setFont(FONT_BOLD, 6.6)
    c.drawString(box_x + 0.35 * cm, box_y + box_h - 0.55 * cm,
                 "PRINCIPAIS ACHADOS DO PERÍODO")
    y = box_y + box_h - 0.94 * cm
    for bullet in ctx.narrative["achados"][:3]:
        c.setFillColor(HexColor(RED))
        c.setFont(FONT_BOLD, 8.0)
        c.drawString(box_x + 0.35 * cm, y, "•")
        c.setFillColor(HexColor(INK))
        c.setFont(FONT_REGULAR, 7.1)
        lines = _wrap_canvas(c, bullet, FONT_REGULAR, 7.1,
                             box_w - 0.9 * cm)[:2]
        for line in lines:
            c.drawString(box_x + 0.72 * cm, y, line)
            y -= 0.335 * cm
        y -= 0.08 * cm

    # rodapé
    c.setStrokeColor(HexColor(GRID))
    c.setLineWidth(0.6)
    c.line(1.55 * cm, 0.056 * PAGE_H, PAGE_W - 1.55 * cm, 0.056 * PAGE_H)
    c.setFillColor(HexColor(GRAPHITE))
    c.setFont(FONT_BOLD, 7.4)
    c.drawString(1.55 * cm, 0.041 * PAGE_H,
                 "SIRMO – Sistema de Inteligência para Relatórios Mensais de Ocorrências")
    c.setFillColor(HexColor(GRAY))
    c.setFont(FONT_REGULAR, 6.5)
    c.drawString(1.55 * cm, 0.027 * PAGE_H,
                 "STIM • SUBMOB-SEINFRA • Documento de uso interno • Subsídio à fiscalização junto ao SINTRAM")
    c.drawRightString(
        PAGE_W - 1.55 * cm, 0.027 * PAGE_H,
        f"Fonte: SATU • Emitido em {ctx.generated_at.strftime('%d/%m/%Y %H:%M')}",
    )


def draw_portrait_page(c: canvas.Canvas, doc) -> None:
    ctx: ReportContext = doc._sirmo
    c._sirmo_cover = False
    c._sirmo_page_width = PAGE_W
    c._sirmo_right_margin = RM
    c._sirmo_page_number_y = 1.02 * cm

    # cabeçalho
    header_icon = ctx.seinfra_icon or ctx.emblem
    if header_icon and Path(header_icon).exists():
        c.drawImage(str(header_icon), LM, PAGE_H - 1.19 * cm, width=0.50 * cm,
                    height=0.50 * cm, mask="auto")
    c.setFillColor(HexColor(NAVY))
    c.setFont(FONT_BOLD, 8.2)
    c.drawString(LM + 0.64 * cm, PAGE_H - 1.10 * cm, "SIRMO")
    c.setFillColor(HexColor(MUTED))
    c.setFont(FONT_REGULAR, 6.8)
    c.drawString(
        LM + 1.61 * cm, PAGE_H - 1.10 * cm,
        "|  STIM • " + ctx.report.meta.get(
            "titulo_relatorio", "Relatório Mensal de Ocorrências"
        ),
    )
    c.drawRightString(PAGE_W - RM, PAGE_H - 1.10 * cm,
                      f"{ctx.report.meta['periodo_curto']}  •  "
                      f"{ctx.generated_at.strftime('%d/%m/%Y')}")
    c.setStrokeColor(HexColor(RED))
    c.setLineWidth(0.8)
    c.line(LM, PAGE_H - 1.38 * cm, PAGE_W - RM, PAGE_H - 1.38 * cm)

    # rodapé
    c.setStrokeColor(HexColor(GRID))
    c.setLineWidth(0.5)
    c.line(LM, 1.30 * cm, PAGE_W - RM, 1.30 * cm)
    c.setFillColor(HexColor(MUTED))
    c.setFont(FONT_REGULAR, 6.3)
    c.drawString(LM, 1.02 * cm, "STIM • SUBMOB-SEINFRA")
    c.drawCentredString(PAGE_W / 2, 1.02 * cm,
                        "Documento de uso interno • Subsídio à fiscalização")
    if ctx.total_pages:
        c.setFont(FONT_REGULAR, 7.0)
        c.setFillColor(HexColor(MUTED))
        c.drawRightString(
            PAGE_W - RM, 1.02 * cm,
            f"Página {c.getPageNumber() - 1} de {ctx.total_pages - 1}",
        )


def draw_landscape_page(c: canvas.Canvas, doc) -> None:
    ctx: ReportContext = doc._sirmo
    c._sirmo_cover = False
    c._sirmo_page_width = LAND_W
    c._sirmo_right_margin = LAND_RM
    c._sirmo_page_number_y = 0.35 * cm

    header_icon = ctx.seinfra_icon or ctx.emblem
    if header_icon and Path(header_icon).exists():
        c.drawImage(str(header_icon), LAND_LM, LAND_H - 0.82 * cm,
                    width=0.38 * cm, height=0.38 * cm, mask="auto")
    c.setFillColor(HexColor(NAVY))
    c.setFont(FONT_BOLD, 7.8)
    c.drawString(LAND_LM + 0.48 * cm, LAND_H - 0.78 * cm, "SIRMO")
    c.setFillColor(HexColor(MUTED))
    c.setFont(FONT_REGULAR, 6.4)
    c.drawString(
        LAND_LM + 1.32 * cm, LAND_H - 0.78 * cm,
        "|  STIM • " + ctx.report.meta.get(
            "titulo_relatorio", "Relatório Mensal de Ocorrências"
        ) + "  •  Anexo I",
    )
    c.drawRightString(LAND_W - LAND_RM, LAND_H - 0.78 * cm,
                      f"{ctx.report.meta['periodo_curto']}  •  {ctx.generated_at.strftime('%d/%m/%Y')}")
    c.setStrokeColor(HexColor(RED))
    c.setLineWidth(0.7)
    c.line(LAND_LM, LAND_H - 1.00 * cm, LAND_W - LAND_RM, LAND_H - 1.00 * cm)

    c.setStrokeColor(HexColor(GRID))
    c.setLineWidth(0.5)
    c.line(LAND_LM, 0.52 * cm, LAND_W - LAND_RM, 0.52 * cm)
    c.setFillColor(HexColor(MUTED))
    c.setFont(FONT_REGULAR, 6.0)
    c.drawString(LAND_LM, 0.34 * cm, "STIM • SUBMOB-SEINFRA • Documento de uso interno")
    if ctx.total_pages:
        c.setFont(FONT_REGULAR, 6.6)
        c.setFillColor(HexColor(MUTED))
        c.drawRightString(
            LAND_W - LAND_RM, 0.34 * cm,
            f"Página {c.getPageNumber() - 1} de {ctx.total_pages - 1}",
        )


# ---------------------------------------------------------------------------
# API principal
# ---------------------------------------------------------------------------

def _make_doc(pdf_path: str, ctx: ReportContext) -> BaseDocTemplate:
    meta = ctx.report.meta
    doc = BaseDocTemplate(
        pdf_path, pagesize=A4,
        leftMargin=LM, rightMargin=RM, topMargin=TM, bottomMargin=BM,
        title=f"{meta.get('titulo_relatorio', 'Relatório Mensal de Ocorrências')} – "
              f"{meta.get('periodo_label', '')}",
        author="STIM / SUBMOB-SEINFRA",
        subject="Relatório de ocorrências do transporte metropolitano da RMBH",
        creator="SIRMO – Sistema de Inteligência para Relatórios Mensais de Ocorrências",
        keywords="STIM, SUBMOB, SEINFRA, RMBH, SATU, SINTRAM, transporte metropolitano",
    )
    doc._sirmo = ctx

    cover_frame = Frame(0, 0, PAGE_W, PAGE_H, id="cover",
                        leftPadding=0, rightPadding=0, topPadding=0,
                        bottomPadding=0)
    portrait_frame = Frame(
        LM, BM, CONTENT_W, PAGE_H - TM - BM, id="portrait",
        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
    )
    landscape_frame = Frame(
        LAND_LM, LAND_BM, LAND_CONTENT_W, LAND_H - LAND_TM - LAND_BM,
        id="landscape", leftPadding=0, rightPadding=0,
        topPadding=0, bottomPadding=0,
    )

    def cover_page(canv, document):
        draw_cover(canv, document._sirmo)

    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[cover_frame], onPage=cover_page,
                     pagesize=A4),
        PageTemplate(id="portrait", frames=[portrait_frame],
                     onPage=draw_portrait_page, pagesize=A4),
        PageTemplate(id="landscape", frames=[landscape_frame],
                     onPage=draw_landscape_page, pagesize=landscape(A4)),
    ])
    return doc


def _build_file(pdf_path: str, ctx: ReportContext) -> int:
    ctx.fig_count = 0
    doc = _make_doc(pdf_path, ctx)
    builder = ReportBuilder(ctx)
    doc.build(builder.build())
    return doc.page


def build_report(pdf_path: str | Path, ctx: ReportContext) -> int:
    register_report_fonts()
    _, seinfra_logo, seinfra_icon = ensure_brand_assets(ctx.base_dir)
    if not ctx.seinfra_logo:
        ctx.seinfra_logo = seinfra_logo
    if not ctx.seinfra_icon:
        ctx.seinfra_icon = seinfra_icon
    pdf_path = Path(pdf_path)
    meta = ctx.report.meta

    # 1ª passagem: conta as páginas para numerar "Página X de Y" e mantém
    # os marcadores do PDF corretos (o canvas numerado quebrava o sumário).
    tmp_path = pdf_path.with_name(pdf_path.stem + "__pages.pdf")
    ctx.total_pages = 0
    total = _build_file(str(tmp_path), ctx)
    try:
        tmp_path.unlink(missing_ok=True)
    except Exception:
        pass

    # 2ª passagem: versão final, com a numeração correta.
    ctx.total_pages = total
    final_tmp = pdf_path.with_name(pdf_path.stem + "__final.pdf")
    final_pages = _build_file(str(final_tmp), ctx)

    # O arquivo de destino pode estar aberto em um leitor de PDF. Nesse caso,
    # não se perde a geração: salva uma versão atualizada ao lado.
    chosen = pdf_path
    try:
        os.replace(final_tmp, pdf_path)
    except OSError:
        chosen = pdf_path.with_name(pdf_path.stem + "_atualizado.pdf")
        counter = 2
        while chosen.exists():
            chosen = pdf_path.with_name(
                f"{pdf_path.stem}_atualizado_{counter}.pdf"
            )
            counter += 1
        os.replace(final_tmp, chosen)
    ctx.output_path = chosen
    return final_pages
