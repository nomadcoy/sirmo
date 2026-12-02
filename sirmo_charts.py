# -*- coding: utf-8 -*-
"""
SIRMO - gráficos do relatório (matplotlib, backend Agg).
"""
from __future__ import annotations

import textwrap
from datetime import date
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from sirmo_theme import (
    BLUE, GOLD, GOLD_LIGHT, GOLD_PALE, GRAPHITE, GRAPHITE_LIGHT, GRAY, GREEN,
    GRID, INK, LIGHT, LIGHT_2, MUTED, NAVY, NAVY_DARK, NAVY_MID, ORANGE, RED,
    RED_DARK, ROSE, ROSE_LIGHT, TEAL, TEAL_DARK, WHITE, hex_to_rgb, mix_hex,
)

SERIES = [RED, GRAPHITE, RED_DARK, ROSE, GRAPHITE_LIGHT, GRAY, "#BDBDBB",
          ORANGE, "#8C8C89", ROSE_LIGHT, NAVY_MID, "#A8A8A5"]


def _text_on(color: str) -> str:
    r, g, b = hex_to_rgb(color)
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    return GRAPHITE if luminance > 0.62 else WHITE

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.edgecolor": GRID,
    "axes.labelcolor": INK,
    "axes.titlecolor": NAVY,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "text.color": INK,
    "figure.facecolor": WHITE,
    "axes.facecolor": WHITE,
    "savefig.facecolor": WHITE,
})


def _fmt_pct(value: float, decimals: int = 1) -> str:
    return f"{value:.{decimals}f}".replace(".", ",") + "%"


def _wrap(label: str, width: int) -> str:
    return "\n".join(textwrap.wrap(str(label), width=width)) if label else ""


def _style(ax, grid_axis: str = "x") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.7, alpha=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", length=0)


class ChartFactory:
    def __init__(self, out_dir: str | Path):
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self._cache: dict[str, Path] = {}

    def _path(self, key: str) -> Path:
        path = self.out_dir / f"{key}.png"
        return path

    def _save(self, fig, key: str) -> Path:
        path = self._path(key)
        fig.savefig(path, dpi=200, bbox_inches="tight", pad_inches=0.06,
                    facecolor=WHITE)
        plt.close(fig)
        self._cache[key] = path
        return path

    # ------------------------------------------------------------------
    # Barras horizontais
    # ------------------------------------------------------------------
    def horizontal_bar(self, key: str, items: list[dict[str, Any]], title: str,
                       limit: int = 12, label_width: int = 38,
                       height_per_item: float = 0.36) -> Path:
        if key in self._cache:
            return self._cache[key]
        items = items[:limit]
        if not items:
            fig, ax = plt.subplots(figsize=(7.2, 2.0))
            ax.text(0.5, 0.5, "Sem dados no período", ha="center", va="center",
                    color=MUTED)
            ax.axis("off")
            return self._save(fig, key)

        labels = [_wrap(item["label"], label_width) for item in items]
        values = [item["count"] for item in items]
        pcts = [item.get("pct", 0) for item in items]
        n = len(items)
        height = max(2.2, height_per_item * n + 1.1)
        fig, ax = plt.subplots(figsize=(7.2, height))
        positions = np.arange(n)
        colors = [mix_hex(RED, "#CFCFCC", i / max(1, n - 1)) for i in range(n)]
        bars = ax.barh(positions, values, color=colors, height=0.62,
                       edgecolor="none")
        ax.set_yticks(positions)
        ax.set_yticklabels(labels, fontsize=8)
        ax.invert_yaxis()
        _style(ax, "x")
        max_value = max(values) if values else 1
        ax.set_xlim(0, max_value * 1.26)
        for bar, value, pct in zip(bars, values, pcts):
            ax.text(
                bar.get_width() + max_value * 0.015,
                bar.get_y() + bar.get_height() / 2,
                f"{value:,}".replace(",", ".") + f"  ({_fmt_pct(pct)})",
                va="center", ha="left", fontsize=7.6, color=INK,
            )
        ax.set_xlabel("Nº de manifestações", fontsize=8, color=MUTED)
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(5, integer=True))
        ax.set_title(title, loc="left", fontsize=11, fontweight="bold",
                     color=NAVY, pad=10)
        fig.tight_layout()
        return self._save(fig, key)

    # ------------------------------------------------------------------
    # Donut duplo (tipo de ocorrência + meio de entrada)
    # ------------------------------------------------------------------
    def _donut_ax(self, ax, items: list[dict[str, Any]], title: str) -> None:
        items = [item for item in items if item["count"] > 0]
        if not items:
            ax.axis("off")
            return
        values = [item["count"] for item in items]
        colors = SERIES[:len(items)]
        wedges, _ = ax.pie(
            values, colors=colors, startangle=90, counterclock=False,
            wedgeprops=dict(width=0.36, edgecolor=WHITE, linewidth=1.4),
        )
        total = sum(values)
        for wedge, item in zip(wedges, items):
            pct = item["count"] / total * 100 if total else 0
            if pct >= 7:
                angle = (wedge.theta2 + wedge.theta1) / 2
                x = 0.80 * np.cos(np.deg2rad(angle))
                y = 0.80 * np.sin(np.deg2rad(angle))
                ax.text(x, y, _fmt_pct(pct, 0), ha="center", va="center",
                        fontsize=8, color=WHITE, fontweight="bold")
        ax.text(0, 0.08, f"{total:,}".replace(",", "."), ha="center",
                va="center", fontsize=16, color=NAVY, fontweight="bold")
        ax.text(0, -0.15, "registros", ha="center", va="center",
                fontsize=7, color=MUTED)
        ax.set_title(title, fontsize=10, fontweight="bold", color=NAVY, pad=8)
        labels = [
            f"{item['label']} — {item['count']} ({_fmt_pct(item['pct'])})"
            for item in items
        ]
        ax.legend(wedges, labels, loc="upper center", bbox_to_anchor=(0.5, -0.02),
                  frameon=False, fontsize=7.2, handlelength=1.0, ncol=1)

    def donut_pair(self, key: str, items_a: list[dict[str, Any]], title_a: str,
                   items_b: list[dict[str, Any]], title_b: str) -> Path:
        if key in self._cache:
            return self._cache[key]
        fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.3))
        self._donut_ax(axes[0], items_a, title_a)
        self._donut_ax(axes[1], items_b, title_b)
        fig.subplots_adjust(wspace=0.35, bottom=0.18)
        return self._save(fig, key)

    # ------------------------------------------------------------------
    # Série diária
    # ------------------------------------------------------------------
    def daily_line(self, key: str, daily: list[dict[str, Any]], average: float,
                   title: str) -> Path:
        if key in self._cache:
            return self._cache[key]
        if not daily:
            fig, ax = plt.subplots(figsize=(7.2, 2.8))
            ax.axis("off")
            return self._save(fig, key)
        dates = [d["data"] for d in daily]
        values = [d["count"] for d in daily]
        fig, ax = plt.subplots(figsize=(7.2, 2.9))
        ax.plot(dates, values, color=GRAPHITE, linewidth=1.6, zorder=3)
        ax.fill_between(dates, values, color=RED, alpha=0.13, zorder=2)
        ax.axhline(average, color=RED_DARK, linewidth=1.0, linestyle=(0, (4, 3)),
                   zorder=2, label=f"Média diária: {average:.1f}".replace(".", ","))
        peak_idx = int(np.argmax(values))
        ax.scatter([dates[peak_idx]], [values[peak_idx]], s=28, color=RED,
                   edgecolor=WHITE, linewidth=1.0, zorder=4)
        ax.annotate(
            f"{values[peak_idx]}",
            (dates[peak_idx], values[peak_idx]),
            textcoords="offset points", xytext=(0, 8), ha="center",
            fontsize=7.5, color=NAVY, fontweight="bold",
        )
        _style(ax, "y")
        ax.set_ylabel("Manifestações", fontsize=8, color=MUTED)
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, len(dates) // 9)))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d"))
        ax.set_xlim(dates[0], dates[-1])
        ax.set_ylim(0, max(values) * 1.22 if values else 1)
        ax.legend(loc="upper right", frameon=False, fontsize=7.5)
        ax.set_title(title, loc="left", fontsize=11, fontweight="bold",
                     color=NAVY, pad=10)
        fig.tight_layout()
        return self._save(fig, key)

    # ------------------------------------------------------------------
    # Barras verticais (dia da semana / hora)
    # ------------------------------------------------------------------
    def weekday_bar(self, key: str, items: list[dict[str, Any]], title: str) -> Path:
        if key in self._cache:
            return self._cache[key]
        labels = [item["label"] for item in items]
        values = [item["count"] for item in items]
        peak = int(np.argmax(values)) if values else 0
        colors = [RED if i == peak else mix_hex(GRAPHITE, ROSE, i / 6)
                  for i in range(len(items))]
        fig, ax = plt.subplots(figsize=(7.2, 2.8))
        bars = ax.bar(labels, values, color=colors, width=0.62, edgecolor="none")
        _style(ax, "y")
        ax.set_ylabel("Manifestações", fontsize=8, color=MUTED)
        ax.set_ylim(0, max(values) * 1.18 if values else 1)
        for bar, value in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(values) * 0.02,
                    f"{value}", ha="center", va="bottom", fontsize=7.5, color=INK)
        ax.set_title(title, loc="left", fontsize=11, fontweight="bold",
                     color=NAVY, pad=10)
        fig.tight_layout()
        return self._save(fig, key)

    def hour_bar(self, key: str, items: list[dict[str, Any]], title: str) -> Path:
        if key in self._cache:
            return self._cache[key]
        labels = [f"{item['hora']:02d}" for item in items]
        values = [item["count"] for item in items]
        peak = int(np.argmax(values)) if values else 0
        colors = []
        for i, item in enumerate(items):
            hour = item["hora"]
            if i == peak:
                colors.append(RED_DARK)
            elif 5 <= hour <= 9:
                colors.append(RED)
            elif 17 <= hour <= 20:
                colors.append(GRAPHITE_LIGHT)
            else:
                colors.append(mix_hex(LIGHT_2, GRAPHITE, 0.38))
        fig, ax = plt.subplots(figsize=(7.2, 2.9))
        bars = ax.bar(labels, values, color=colors, width=0.72, edgecolor="none")
        _style(ax, "y")
        ax.set_ylabel("Manifestações", fontsize=8, color=MUTED)
        ax.set_xlabel("Hora de inclusão no SATU", fontsize=8, color=MUTED)
        ax.set_ylim(0, max(values) * 1.18 if values else 1)
        for i in sorted(range(len(values)), key=lambda j: values[j], reverse=True)[:5]:
            ax.text(bars[i].get_x() + bars[i].get_width() / 2,
                    values[i] + max(values) * 0.02, f"{values[i]}",
                    ha="center", va="bottom", fontsize=7.2, color=INK)
        ax.set_title(title, loc="left", fontsize=11, fontweight="bold",
                     color=NAVY, pad=10)
        fig.tight_layout()
        return self._save(fig, key)

    # ------------------------------------------------------------------
    # Criticidade
    # ------------------------------------------------------------------
    def severity_donut(self, key: str, faixas: list[dict[str, Any]],
                       media: float, title: str) -> Path:
        if key in self._cache:
            return self._cache[key]
        order = {"Alta": 0, "Média": 1, "Baixa": 2}
        items = sorted(faixas, key=lambda item: order.get(item["label"], 9))
        color_map = {"Alta": RED_DARK, "Média": ROSE, "Baixa": "#BDBDBB"}
        values = [item["count"] for item in items]
        colors = [color_map.get(item["label"], MUTED) for item in items]
        fig, ax = plt.subplots(figsize=(7.2, 3.0))
        wedges, _ = ax.pie(
            values, colors=colors, startangle=90, counterclock=False,
            wedgeprops=dict(width=0.37, edgecolor=WHITE, linewidth=1.4),
        )
        total = sum(values)
        for wedge, item, color in zip(wedges, items, colors):
            pct = item["count"] / total * 100 if total else 0
            if pct >= 5:
                angle = (wedge.theta2 + wedge.theta1) / 2
                x = 0.81 * np.cos(np.deg2rad(angle))
                y = 0.81 * np.sin(np.deg2rad(angle))
                ax.text(x, y, _fmt_pct(pct, 0), ha="center", va="center",
                        fontsize=8, color=_text_on(color), fontweight="bold")
        ax.text(0, 0.08, f"{media:.1f}".replace(".", ","), ha="center",
                va="center", fontsize=17, color=NAVY, fontweight="bold")
        ax.text(0, -0.16, "índice médio", ha="center", va="center",
                fontsize=7, color=MUTED)
        ax.set_title(title, fontsize=10.5, fontweight="bold", color=NAVY, pad=8)
        labels = [
            f"{item['label']} — {item['count']} ({_fmt_pct(item['pct'])})"
            for item in items
        ]
        ax.legend(wedges, labels, loc="center left", bbox_to_anchor=(1.0, 0.5),
                  frameon=False, fontsize=8)
        fig.tight_layout()
        return self._save(fig, key)

    # ------------------------------------------------------------------
    # Matriz empresa x tema
    # ------------------------------------------------------------------
    def heatmap(self, key: str, rows: list[str], cols: list[str],
                matrix: list[list[int]], title: str) -> Path:
        if key in self._cache:
            return self._cache[key]
        if not rows or not cols:
            fig, ax = plt.subplots(figsize=(7.2, 2.4))
            ax.axis("off")
            return self._save(fig, key)
        data = np.array(matrix, dtype=float)
        vmax = data.max() if data.size else 1
        cmap = LinearSegmentedColormap.from_list(
            "sirmo", [LIGHT, ROSE_LIGHT, ROSE, RED, RED_DARK]
        )
        fig_width = 7.4
        fig_height = max(2.7, 0.42 * len(rows) + 1.45)
        fig, ax = plt.subplots(figsize=(fig_width, fig_height))
        im = ax.imshow(data, cmap=cmap, aspect="auto", vmin=0, vmax=max(1, vmax))
        ax.set_xticks(np.arange(len(cols)))
        ax.set_xticklabels([_wrap(c, 20) for c in cols], fontsize=7.2,
                           rotation=28, ha="right")
        ax.set_yticks(np.arange(len(rows)))
        ax.set_yticklabels(rows, fontsize=8)
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for i in range(len(rows)):
            for j in range(len(cols)):
                value = int(data[i, j])
                color = WHITE if value > vmax * 0.55 else INK
                ax.text(j, i, str(value), ha="center", va="center",
                        fontsize=7.4, color=color,
                        fontweight="bold" if value >= vmax * 0.55 else "normal")
        ax.set_title(title, loc="left", fontsize=11, fontweight="bold",
                     color=NAVY, pad=10)
        cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
        cbar.ax.tick_params(labelsize=6.5, length=0, colors=MUTED)
        cbar.outline.set_visible(False)
        fig.tight_layout()
        return self._save(fig, key)

    # ------------------------------------------------------------------
    # Comparativo
    # ------------------------------------------------------------------
    def comparison_bar(self, key: str, items: list[dict[str, Any]], title: str,
                       limit: int = 8, label_width: int = 30) -> Path:
        if key in self._cache:
            return self._cache[key]
        items = items[:limit]
        if not items:
            fig, ax = plt.subplots(figsize=(7.2, 2.0))
            ax.axis("off")
            return self._save(fig, key)
        labels = [_wrap(item["label"], label_width) for item in items]
        current = [item["atual"] for item in items]
        previous = [item["anterior"] for item in items]
        y = np.arange(len(items))
        h = 0.36
        fig, ax = plt.subplots(figsize=(7.4, max(2.4, 0.46 * len(items) + 1.2)))
        ax.barh(y - h / 2, previous, height=h, color="#D3D3D0",
                label="Período anterior", edgecolor="none")
        ax.barh(y + h / 2, current, height=h, color=RED,
                label="Período atual", edgecolor="none")
        ax.set_yticks(y)
        ax.set_yticklabels(labels, fontsize=8)
        ax.invert_yaxis()
        _style(ax, "x")
        max_value = max(max(current, default=1), max(previous, default=1))
        ax.set_xlim(0, max_value * 1.18)
        for yi, cur, prev in zip(y, current, previous):
            ax.text(cur + max_value * 0.012, yi + h / 2, str(cur),
                    va="center", fontsize=7, color=INK)
            ax.text(prev + max_value * 0.012, yi - h / 2, str(prev),
                    va="center", fontsize=7, color=MUTED)
        ax.legend(loc="lower right", frameon=False, fontsize=7.5)
        ax.set_title(title, loc="left", fontsize=11, fontweight="bold",
                     color=NAVY, pad=10)
        fig.tight_layout()
        return self._save(fig, key)


def build_all_charts(factory: ChartFactory, df, stats: dict[str, Any],
                     content: dict[str, Any]) -> dict[str, Path]:
    charts: dict[str, Path] = {}

    charts["tipo_ocorrencia"] = factory.donut_pair(
        "tipo_ocorrencia_meio",
        stats["tipos_ocorrencia"], "Tipo de ocorrência",
        stats["meios"], "Meio de entrada",
    )

    charts["familias"] = factory.horizontal_bar(
        "familias", stats["familias"], "Famílias de tipo de demanda",
        limit=10, label_width=36,
    )
    charts["tipos_demanda"] = factory.horizontal_bar(
        "tipos_demanda", stats["tipos_demanda"],
        "Tipos de demanda mais frequentes", limit=12, label_width=40,
    )
    charts["consorcios"] = factory.horizontal_bar(
        "consorcios",
        [{"label": c["curto"], "count": c["count"], "pct": c["pct"]}
         for c in stats["consorcios"]],
        "Manifestações por consórcio/empresa", limit=10, label_width=28,
    )
    charts["linhas"] = factory.horizontal_bar(
        "linhas",
        [{"label": item["linha"], "count": item["count"], "pct": item["pct"]}
         for item in stats["linhas_top"]],
        "Linhas com maior número de ocorrências", limit=12, label_width=42,
    )
    charts["municipios"] = factory.horizontal_bar(
        "municipios",
        [{"label": item["municipio"], "count": item["count"], "pct": item["pct"]}
         for item in stats["municipios"]],
        "Manifestações por município da ocorrência", limit=12, label_width=24,
    )
    charts["veiculos"] = factory.horizontal_bar(
        "veiculos",
        [{"label": (f"{item['placa']} • Nº {item['numero']}"
                    if item["numero"] != "—" else item["placa"]),
          "count": item["count"], "pct": item["pct"]}
         for item in stats.get("veiculos_top", [])],
        "Veículos com mais ocorrências (placa)", limit=12, label_width=26,
    )
    if stats.get("mensal"):
        charts["mensal"] = factory.weekday_bar(
            "mensal", stats["mensal"], "Distribuição mensal das manifestações",
        )
    if stats.get("dias_com_registro", 0) >= 2:
        charts["diario"] = factory.daily_line(
            "diario", stats["diario"], stats["media_dia"],
            "Evolução diária das manifestações",
        )
    charts["semana"] = factory.weekday_bar(
        "semana", stats["semana"], "Distribuição por dia da semana (inclusão)",
    )
    charts["horas"] = factory.hour_bar(
        "horas", stats["horas"], "Distribuição por hora de inclusão no SATU",
    )
    charts["temas"] = factory.horizontal_bar(
        "temas",
        [{"label": t["label"], "count": t["count"], "pct": t["pct"]}
         for t in content["temas"]],
        "Temas identificados na análise de conteúdo", limit=12, label_width=40,
    )
    charts["criticidade"] = factory.severity_donut(
        "criticidade", content["faixas"], content["criticidade_resumo"]["media"],
        "Distribuição do índice de criticidade",
    )
    charts["keywords"] = factory.horizontal_bar(
        "keywords",
        [{"label": x["label"], "count": x["count"],
          "pct": x["count"] / stats["total"] * 100}
         for x in content["bigrams"][:14]],
        "Expressões mais recorrentes na descrição das ocorrências",
        limit=14, label_width=34,
    )

    # matriz consórcio x tema
    top_cons = [c["curto"] for c in stats["consorcios"][:7]]
    top_temas = [t["label"] for t in content["temas"][:6]]
    matrix: list[list[int]] = []
    for company in top_cons:
        row = []
        subset = df[df["consorcio_curto"] == company]
        for theme in top_temas:
            row.append(int(subset["temas_list"].map(lambda items: theme in items).sum()))
        matrix.append(row)
    charts["heatmap"] = factory.heatmap(
        "heatmap", top_cons, top_temas, matrix,
        "Matriz consórcio/empresa x tema (nº de relatos)",
    )

    return charts
