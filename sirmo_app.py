# -*- coding: utf-8 -*-
"""
SIRMO - interface local em Tkinter.
"""
from __future__ import annotations

import ctypes
import os
import queue
import shutil
import sys
import threading
import traceback
from datetime import datetime
from pathlib import Path
from typing import Any

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from PIL import Image, ImageTk

import sirmo_charts as charts
import sirmo_content as content
import sirmo_core as core
import sirmo_narrative as narrative
import sirmo_pdf as pdf
import sirmo_theme as theme


UI_FONT = "Segoe UI"
MONO_FONT = "Consolas"

NAVY = theme.NAVY
NAVY_MID = theme.NAVY_MID
GOLD = theme.GOLD
GOLD_LIGHT = theme.GOLD_LIGHT
TEAL = theme.TEAL
INK = theme.INK
MUTED = theme.MUTED
LIGHT = theme.LIGHT
LIGHT_2 = theme.LIGHT_2
WHITE = theme.WHITE
BORDER = theme.GRID
GREEN = theme.GREEN
RED = theme.RED
RED_DARK = theme.RED_DARK
ROSE = theme.ROSE
GRAPHITE = theme.GRAPHITE
ORANGE = theme.ORANGE


def count_word(value: int, singular: str, plural: str) -> str:
    return singular if value == 1 else plural


def enable_dpi_awareness() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class SirmoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        frozen = bool(getattr(sys, "frozen", False))
        self.base_dir = (
            Path(sys.executable).resolve().parent if frozen
            else Path(__file__).resolve().parent
        )
        self.bundle_dir = Path(getattr(sys, "_MEIPASS", self.base_dir))
        self.assets_dir = self.base_dir / "assets"
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        self._prepare_bundled_assets()
        self.history_dir = self.base_dir / "historico"
        self.history_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir = self.base_dir / "relatorios"
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.emblem = theme.ensure_emblem(self.base_dir)

        self.title("SIRMO • STIM — Relatórios Mensais de Ocorrências")
        self.geometry("1040x860")
        self.minsize(960, 760)
        self.configure(bg=LIGHT)
        self._set_icon()

        self.input_var = tk.StringVar()
        self.output_var = tk.StringVar(value=str(self.reports_dir))
        self.out_name_var = tk.StringVar(value="Relatorio_Ocorrencias_RMBH.pdf")
        self.periodicidade_var = tk.StringVar(value="Mensal")
        self.recorte_var = tk.StringVar(value="")
        self.modo_var = tk.StringVar(value="Completo")
        self.anexo_var = tk.BooleanVar(value=True)
        self.anon_var = tk.BooleanVar(value=True)
        self.open_var = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="Pronto para gerar.")
        self.period_var = tk.StringVar(value="—")
        self.total_var = tk.StringVar(value="—")
        self.file_var = tk.StringVar(value="Nenhum arquivo selecionado")
        self.full_out_var = tk.StringVar(value="")

        self.current_pdf: Path | None = None
        self._preview_report = None
        self._segments_by_label: dict[str, dict] = {}
        self.running = False
        self.queue: queue.Queue = queue.Queue()
        self._logo_photo: ImageTk.PhotoImage | None = None
        self._icon_photo: ImageTk.PhotoImage | None = None

        self._setup_style()
        self._build_ui()
        self._bind_shortcuts()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._refresh_history()
        self._clean_cache()
        self._select_default_input()
        self._update_output_preview()
        self.input_var.trace_add("write", lambda *_: self._update_output_preview())
        self.output_var.trace_add("write", lambda *_: self._update_output_preview())
        self.out_name_var.trace_add("write", lambda *_: self._update_output_preview())
        self.after(150, self._poll_queue)

    # ------------------------------------------------------------------
    # Aparência
    # ------------------------------------------------------------------
    def _prepare_bundled_assets(self):
        source = self.bundle_dir / "assets"
        if not source.exists() or source.resolve() == self.assets_dir.resolve():
            return
        for name in (
            "logo_seinfra_original.png",
            "1652841478743.png",
            "logo_seinfra.png",
            "logo_seinfra_icon.png",
            "emblema_sirmo.png",
        ):
            src = source / name
            dst = self.assets_dir / name
            if src.exists() and not dst.exists():
                try:
                    shutil.copy2(src, dst)
                except Exception:
                    pass

    def _set_icon(self):
        try:
            image = Image.open(self.emblem).resize((64, 64), Image.LANCZOS)
            self._icon_photo = ImageTk.PhotoImage(image)
            self.iconphoto(True, self._icon_photo)
        except Exception:
            pass

    def _setup_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "TEntry", fieldbackground=WHITE, foreground=INK, padding=6,
            bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
            insertcolor=INK,
        )
        style.map("TEntry", bordercolor=[("focus", TEAL)])
        style.configure(
            "TCheckbutton", background=WHITE, foreground=INK,
            font=(UI_FONT, 9), focuscolor=WHITE,
        )
        style.map(
            "TCheckbutton",
            background=[("active", WHITE)],
            foreground=[("active", NAVY)],
        )
        style.configure(
            "Horizontal.TProgressbar", troughcolor=LIGHT_2,
            background=TEAL, bordercolor=LIGHT_2, lightcolor=TEAL,
            darkcolor=TEAL,
        )

    # ------------------------------------------------------------------
    # Construção da interface
    # ------------------------------------------------------------------
    def _build_ui(self):
        header = tk.Frame(self, bg=NAVY, height=112)
        header.pack(fill="x")
        header.pack_propagate(False)

        left = tk.Frame(header, bg=NAVY)
        left.pack(side="left", padx=20, pady=12)
        try:
            image = Image.open(self.emblem).resize((60, 60), Image.LANCZOS)
            self._logo_photo = ImageTk.PhotoImage(image)
            tk.Label(left, image=self._logo_photo, bg=NAVY).pack(side="left",
                                                                padx=(0, 12))
        except Exception:
            pass
        titles = tk.Frame(left, bg=NAVY)
        titles.pack(side="left")
        tk.Label(
            titles, text="SIRMO", bg=NAVY, fg=WHITE,
            font=(UI_FONT, 22, "bold"),
        ).pack(anchor="w")
        tk.Label(
            titles,
            text="Sistema de Inteligência para Relatórios Mensais de Ocorrências",
            bg=NAVY, fg="#EDE6E7", font=(UI_FONT, 9),
        ).pack(anchor="w")
        tk.Label(
            titles,
            text="Transporte coletivo metropolitano da RMBH",
            bg=NAVY, fg=ROSE, font=(UI_FONT, 9, "bold"),
        ).pack(anchor="w", pady=(3, 0))

        right = tk.Frame(header, bg=NAVY)
        right.pack(side="right", padx=20, pady=14)
        tk.Label(
            right, text="STIM • SUBMOB-SEINFRA", bg=NAVY, fg=ROSE,
            font=(UI_FONT, 8, "bold"),
        ).pack(anchor="e")
        tk.Label(
            right, text="Relatórios de ocorrências", bg=NAVY, fg=WHITE,
            font=(UI_FONT, 9),
        ).pack(anchor="e", pady=(2, 0))
        tk.Label(
            right, text="Uso interno • fiscalização junto ao SINTRAM",
            bg=NAVY, fg="#CFC6C6", font=(UI_FONT, 7),
        ).pack(anchor="e", pady=(5, 0))

        tk.Frame(self, bg=GOLD, height=3).pack(fill="x")

        body = tk.Frame(self, bg=LIGHT)
        body.pack(fill="both", expand=True, padx=18, pady=12)
        body.grid_columnconfigure(0, weight=3, minsize=570)
        body.grid_columnconfigure(1, weight=2, minsize=320)
        body.grid_rowconfigure(0, weight=1)

        left_col = tk.Frame(body, bg=LIGHT)
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        right_col = tk.Frame(body, bg=LIGHT)
        right_col.grid(row=0, column=1, sticky="nsew")

        self._build_input_card(left_col)
        self._build_output_card(left_col)
        self._build_options_card(left_col)
        self._build_action_area(left_col)
        self._build_info_card(right_col)
        self._build_history_card(right_col)
        self._build_log_card(right_col)

    def _card(self, parent, kicker: str, title: str,
              subtitle: str | None = None,
              wrap: int = 540) -> tuple[tk.Frame, tk.Frame]:
        card = tk.Frame(parent, bg=WHITE, highlightbackground=BORDER,
                        highlightthickness=1, bd=0)
        card.pack(fill="x", pady=(0, 12))
        inner = tk.Frame(card, bg=WHITE)
        inner.pack(fill="x", padx=16, pady=9)
        tk.Label(
            inner, text=kicker.upper(), bg=WHITE, fg=GOLD,
            font=(UI_FONT, 7, "bold"),
        ).pack(anchor="w")
        tk.Label(
            inner, text=title, bg=WHITE, fg=NAVY,
            font=(UI_FONT, 12, "bold"),
        ).pack(anchor="w", pady=(1, 2))
        if subtitle:
            tk.Label(
                inner, text=subtitle, bg=WHITE, fg=MUTED,
                font=(UI_FONT, 8), wraplength=wrap, justify="left",
            ).pack(anchor="w", pady=(0, 6))
        return card, inner

    def _small_button(self, parent, text: str, command) -> tk.Button:
        return tk.Button(
            parent, text=text, command=command, bg=LIGHT_2, fg=NAVY,
            activebackground="#E6E6E3", activeforeground=NAVY,
            relief="flat", bd=0, font=(UI_FONT, 8, "bold"),
            cursor="hand2", padx=11, pady=6,
        )

    def _build_input_card(self, parent):
        _, inner = self._card(
            parent, "Passo 1", "Planilha de ocorrências do SATU",
            "Selecione o arquivo exportado em Relatórios → Relatório de "
            "Ocorrências por Linha e Informações Complementares.",
        )
        row = tk.Frame(inner, bg=WHITE)
        row.pack(fill="x")
        entry = ttk.Entry(row, textvariable=self.input_var, font=(UI_FONT, 9))
        entry.pack(side="left", fill="x", expand=True)
        self._small_button(row, "Selecionar…", self._choose_input).pack(
            side="left", padx=(8, 0)
        )

        info = tk.Frame(inner, bg=WHITE)
        info.pack(fill="x", pady=(9, 0))
        self._kv(info, "Arquivo", self.file_var, row=0)
        self._kv(info, "Período", self.period_var, row=1)
        self._kv(info, "Registros", self.total_var, row=2)

        tk.Frame(inner, bg=BORDER, height=1).pack(fill="x", pady=(9, 8))
        opts = tk.Frame(inner, bg=WHITE)
        opts.pack(fill="x")
        tk.Label(
            opts, text="Periodicidade", bg=WHITE, fg=MUTED,
            font=(UI_FONT, 8),
        ).pack(side="left")
        self.periodicidade_combo = ttk.Combobox(
            opts, textvariable=self.periodicidade_var,
            values=core.PERIODICIDADES, state="readonly", width=10,
            font=(UI_FONT, 8),
        )
        self.periodicidade_combo.pack(side="left", padx=(5, 12))
        self.periodicidade_combo.bind(
            "<<ComboboxSelected>>", lambda _e: self._refresh_period_options()
        )
        tk.Label(
            opts, text="Recorte", bg=WHITE, fg=MUTED,
            font=(UI_FONT, 8),
        ).pack(side="left")
        self.recorte_combo = ttk.Combobox(
            opts, textvariable=self.recorte_var, state="readonly",
            width=30, font=(UI_FONT, 8),
        )
        self.recorte_combo.pack(side="left", padx=(5, 0), fill="x", expand=True)
        self.recorte_combo.bind(
            "<<ComboboxSelected>>", lambda _e: self._update_period_preview()
        )

    def _kv(self, parent, label: str, var: tk.StringVar, row: int):
        tk.Label(
            parent, text=label, bg=WHITE, fg=MUTED, width=9, anchor="w",
            font=(UI_FONT, 8),
        ).grid(row=row, column=0, sticky="w", pady=1)
        tk.Label(
            parent, textvariable=var, bg=WHITE, fg=INK, anchor="w",
            font=(UI_FONT, 8, "bold"), wraplength=430, justify="left",
        ).grid(row=row, column=1, sticky="w", pady=1)

    def _build_output_card(self, parent):
        _, inner = self._card(
            parent, "Passo 2", "Destino do relatório",
            "O PDF será salvo na pasta escolhida. O histórico local é mantido "
            "na pasta do sistema.",
        )
        row = tk.Frame(inner, bg=WHITE)
        row.pack(fill="x")
        entry = ttk.Entry(row, textvariable=self.output_var, font=(UI_FONT, 9))
        entry.pack(side="left", fill="x", expand=True)
        self._small_button(row, "Pasta…", self._choose_output).pack(
            side="left", padx=(8, 0)
        )
        row2 = tk.Frame(inner, bg=WHITE)
        row2.pack(fill="x", pady=(8, 0))
        tk.Label(
            row2, text="Arquivo", bg=WHITE, fg=MUTED, width=9, anchor="w",
            font=(UI_FONT, 8),
        ).pack(side="left")
        tk.Label(
            row2, textvariable=self.out_name_var, bg=WHITE, fg=INK,
            anchor="w", font=(UI_FONT, 8, "bold"),
        ).pack(side="left")
        tk.Label(
            inner, textvariable=self.full_out_var, bg=WHITE, fg=MUTED,
            anchor="w", font=(UI_FONT, 7), wraplength=530, justify="left",
        ).pack(anchor="w", pady=(3, 0))

    def _build_options_card(self, parent):
        _, inner = self._card(parent, "Passo 3", "Opções do relatório")
        mode_row = tk.Frame(inner, bg=WHITE)
        mode_row.pack(fill="x", pady=(0, 4))
        tk.Label(
            mode_row, text="Modelo", bg=WHITE, fg=MUTED,
            font=(UI_FONT, 8), width=9, anchor="w",
        ).pack(side="left")
        self.modo_combo = ttk.Combobox(
            mode_row, textvariable=self.modo_var, state="readonly",
            values=["Completo", "Sucinto (rankings)"], width=28,
            font=(UI_FONT, 8),
        )
        self.modo_combo.pack(side="left", padx=(5, 0))
        self.modo_combo.bind(
            "<<ComboboxSelected>>", lambda _e: self._on_mode_change()
        )
        self.chk_anexo = ttk.Checkbutton(
            inner, text="Incluir Anexo I — relação completa das ocorrências",
            variable=self.anexo_var,
        )
        self.chk_anexo.pack(anchor="w", pady=1)
        ttk.Checkbutton(
            inner, text="Anonimizar nomes e dados pessoais nos trechos citados",
            variable=self.anon_var,
        ).pack(anchor="w", pady=1)
        ttk.Checkbutton(
            inner, text="Abrir o PDF automaticamente ao concluir",
            variable=self.open_var,
        ).pack(anchor="w", pady=1)

    def _build_action_area(self, parent):
        wrapper = tk.Frame(parent, bg=LIGHT)
        wrapper.pack(fill="x")
        self.btn_generate = tk.Button(
            wrapper, text="GERAR RELATÓRIO PDF", command=self._start_generation,
            bg=RED, fg=WHITE, activebackground=RED_DARK,
            activeforeground=WHITE, relief="flat", bd=0,
            font=(UI_FONT, 11, "bold"), cursor="hand2", pady=9,
            highlightbackground=RED_DARK, highlightthickness=1,
        )
        self.btn_generate.pack(fill="x")
        self.progress = ttk.Progressbar(
            wrapper, mode="determinate", value=0,
            style="Horizontal.TProgressbar",
        )
        self.progress.pack(fill="x", pady=(6, 2))
        status = tk.Frame(wrapper, bg=LIGHT)
        status.pack(fill="x")
        tk.Label(
            status, textvariable=self.status_var, bg=LIGHT, fg=NAVY,
            font=(UI_FONT, 8, "bold"), anchor="w",
        ).pack(side="left")
        self.btn_open = tk.Button(
            status, text="Abrir PDF", command=self._open_pdf, bg=LIGHT,
            fg=TEAL, activeforeground=TEAL, activebackground=LIGHT,
            relief="flat", bd=0, font=(UI_FONT, 8, "bold"),
            cursor="hand2", state="disabled",
        )
        self.btn_open.pack(side="right")
        self.btn_folder = tk.Button(
            status, text="Abrir pasta", command=self._open_reports_folder,
            bg=LIGHT, fg=MUTED, activeforeground=NAVY, activebackground=LIGHT,
            relief="flat", bd=0, font=(UI_FONT, 8), cursor="hand2",
        )
        self.btn_folder.pack(side="right", padx=(0, 8))

    def _build_info_card(self, parent):
        _, inner = self._card(
            parent, "Conteúdo", "O que será gerado",
            "Um relatório institucional completo, em PDF, pronto para "
            "impressão e encaminhamento.",
            wrap=290,
        )
        items = [
            "Capa institucional, ficha técnica e sumário executivo",
            "Recortes diário, semanal, quinzenal, mensal e anual",
            "Rankings por tipo, meio, empresa, linha, município e veículo",
            "Análise de conteúdo: temas, criticidade e trechos",
            "Focos de fiscalização e recomendações ao SINTRAM",
            "Modelo completo (com anexos) ou sucinto (rankings)",
        ]
        for item in items:
            row = tk.Frame(inner, bg=WHITE)
            row.pack(fill="x", pady=1)
            tk.Label(row, text="•", bg=WHITE, fg=GOLD,
                     font=(UI_FONT, 9, "bold")).pack(side="left", anchor="n")
            tk.Label(
                row, text=item, bg=WHITE, fg=INK, font=(UI_FONT, 8),
                wraplength=280, justify="left", anchor="w",
            ).pack(side="left", fill="x", expand=True, padx=(5, 0))
        tk.Label(
            inner,
            text="O histórico local permite comparar automaticamente com o "
                 "ciclo anterior.",
            bg=WHITE, fg=MUTED, font=(UI_FONT, 7), wraplength=280,
            justify="left",
        ).pack(anchor="w", pady=(7, 0))

    def _build_history_card(self, parent):
        _, inner = self._card(parent, "Memória", "Histórico do SIRMO", wrap=290)
        self.history_lbl = tk.Label(
            inner, text="Carregando…", bg=WHITE, fg=INK,
            font=(UI_FONT, 8), wraplength=280, justify="left", anchor="w",
        )
        self.history_lbl.pack(anchor="w", fill="x")
        row = tk.Frame(inner, bg=WHITE)
        row.pack(fill="x", pady=(9, 0))
        self._small_button(
            row, "Abrir relatórios", self._open_reports_folder
        ).pack(side="left")
        self._small_button(row, "Sobre o SIRMO", self._show_about).pack(
            side="left", padx=(7, 0)
        )
        tk.Label(
            inner,
            text="Processamento 100% local, sem envio de dados à internet.",
            bg=WHITE, fg=GREEN, font=(UI_FONT, 7),
        ).pack(anchor="w", pady=(9, 0))

    def _build_log_card(self, parent):
        card = tk.Frame(parent, bg=WHITE, highlightbackground=BORDER,
                        highlightthickness=1, bd=0)
        card.pack(fill="both", expand=True, pady=(0, 12))
        inner = tk.Frame(card, bg=WHITE)
        inner.pack(fill="both", expand=True, padx=12, pady=10)
        head = tk.Frame(inner, bg=WHITE)
        head.pack(fill="x")
        tk.Label(
            head, text="REGISTRO DE EXECUÇÃO", bg=WHITE, fg=MUTED,
            font=(UI_FONT, 7, "bold"),
        ).pack(side="left")
        tk.Button(
            head, text="limpar", command=self._clear_log, bg=WHITE, fg=TEAL,
            activebackground=WHITE, activeforeground=TEAL, relief="flat",
            bd=0, font=(UI_FONT, 7), cursor="hand2",
        ).pack(side="right")
        self.log_text = ScrolledText(
            inner, height=6, bg="#2B2B2A", fg="#F0E9E9",
            insertbackground="#F0E9E9", relief="flat", bd=0,
            font=(MONO_FONT, 8), padx=8, pady=6, wrap="word",
        )
        self.log_text.pack(fill="both", expand=True, pady=(5, 0))
        self.log_text.tag_configure("info", foreground="#F0E9E9")
        self.log_text.tag_configure("ok", foreground="#A8C39A")
        self.log_text.tag_configure("warn", foreground="#E8C07A")
        self.log_text.tag_configure("error", foreground="#FF9AA2")
        self.log_text.configure(state="disabled")

    def _bind_shortcuts(self):
        self.bind("<Control-o>", lambda _e: self._choose_input())
        self.bind("<Control-g>", lambda _e: self._start_generation())
        self.bind("<F1>", lambda _e: self._show_about())

    # ------------------------------------------------------------------
    # Seleção de arquivos
    # ------------------------------------------------------------------
    def _select_default_input(self):
        candidates = [
            self.base_dir / "CDU54_OCR_LINHA_INF_COMP_XLS.xls",
            *sorted(self.base_dir.glob("*.xls")),
            *sorted(self.base_dir.glob("*.xlsx")),
            *sorted((self.base_dir.parent / "sis_oc_satu").glob("*.xls*")),
        ]
        for candidate in candidates:
            if candidate.exists():
                self.input_var.set(str(candidate))
                self._preview_input()
                return

    def _choose_input(self):
        path = filedialog.askopenfilename(
            title="Selecione a planilha de ocorrências do SATU",
            initialdir=str(self.base_dir),
            filetypes=[
                ("Planilhas Excel", "*.xls *.xlsx *.xlsm"),
                ("Todos os arquivos", "*.*"),
            ],
        )
        if path:
            self.input_var.set(path)
            self._preview_input()

    def _choose_output(self):
        path = filedialog.askdirectory(
            title="Selecione a pasta de destino",
            initialdir=self.output_var.get() or str(self.reports_dir),
        )
        if path:
            self.output_var.set(path)

    def _preview_input(self):
        path = self.input_var.get().strip()
        if not path:
            return
        try:
            report = core.load_report(path)
        except Exception as exc:
            self._preview_report = None
            self._segments_by_label = {}
            self.file_var.set(Path(path).name)
            self.period_var.set("Não foi possível ler o período")
            self.total_var.set("—")
            self._append_log(f"Falha ao ler a planilha: {exc}", "error")
            return
        self._preview_report = report
        self.file_var.set(Path(path).name)
        self._refresh_period_options(log=True)

    def _refresh_period_options(self, log: bool = False):
        if not self._preview_report:
            return
        periodicidade = self.periodicidade_var.get() or "Mensal"
        segments = core.period_segments(
            self._preview_report.df, periodicidade, self._preview_report.meta
        )
        self._segments_by_label = {item["label"]: item for item in segments}
        labels = [item["label"] for item in segments]
        self.recorte_combo.configure(values=labels)
        if labels:
            self.recorte_var.set(labels[0])
        else:
            self.recorte_var.set("")
        self._update_period_preview()
        if log:
            count = len(segments)
            recorte_word = (
                "recorte disponível" if count == 1 else "recortes disponíveis"
            )
            self._append_log(
                f"Planilha selecionada: {Path(self.input_var.get()).name} • "
                f"{periodicidade} • {count} {recorte_word}",
                "info",
            )

    def _selected_segment(self) -> dict[str, Any] | None:
        return self._segments_by_label.get(self.recorte_var.get())

    def _update_period_preview(self):
        if not self._preview_report:
            return
        segment = self._selected_segment()
        if not segment:
            self.period_var.set("—")
            self.total_var.set("—")
            return
        self.period_var.set(
            f"{segment['label']} ({segment['periodicidade']})"
        )
        self.total_var.set(f"{segment['count']}")
        self._suggest_output_name(self._preview_report.meta)

    def _on_mode_change(self):
        sucinto = self.modo_var.get().startswith("Sucinto")
        if sucinto:
            self.anexo_var.set(False)
            self.chk_anexo.configure(state="disabled")
        else:
            self.anexo_var.set(True)
            self.chk_anexo.configure(state="normal")
        self._update_period_preview()

    def _suggest_output_name(self, meta: dict[str, Any]):
        segment = self._selected_segment()
        if not segment:
            self.out_name_var.set("Relatorio_Ocorrencias_RMBH.pdf")
            return
        key = segment["key"]
        periodicidade = segment["periodicidade_key"]
        suffix = "" if periodicidade == "mensal" else f"_{periodicidade}"
        if self.modo_var.get().startswith("Sucinto"):
            suffix += "_sucinto"
        self.out_name_var.set(
            f"Relatorio_Ocorrencias_RMBH_{key}{suffix}.pdf"
        )

    def _update_output_preview(self):
        try:
            folder = Path(self.output_var.get().strip() or str(self.reports_dir))
            name = self.out_name_var.get().strip() or "Relatorio_Ocorrencias_RMBH.pdf"
            self.full_out_var.set(str(folder / name))
        except Exception:
            self.full_out_var.set("")

    def _output_path(self) -> Path:
        folder = Path(self.output_var.get().strip() or str(self.reports_dir))
        name = self.out_name_var.get().strip() or "Relatorio_Ocorrencias_RMBH.pdf"
        if not name.lower().endswith(".pdf"):
            name += ".pdf"
        return folder / name

    # ------------------------------------------------------------------
    # Geração
    # ------------------------------------------------------------------
    def _start_generation(self):
        if self.running:
            return
        source = Path(self.input_var.get().strip())
        if not source.exists():
            messagebox.showwarning(
                "Planilha não encontrada",
                "Selecione um arquivo .xls ou .xlsx exportado pelo SATU.",
            )
            return
        if source.suffix.lower() not in (".xls", ".xlsx", ".xlsm"):
            messagebox.showwarning(
                "Formato inválido",
                "O arquivo deve ser uma planilha .xls ou .xlsx do SATU.",
            )
            return
        segment = self._selected_segment()
        if not segment:
            messagebox.showwarning(
                "Recorte não selecionado",
                "Selecione a periodicidade e o recorte antes de gerar.",
            )
            return
        out_path = self._output_path()
        try:
            out_path.parent.mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            messagebox.showerror("Pasta inválida", str(exc))
            return
        if out_path.exists():
            if not messagebox.askyesno(
                "Substituir arquivo?",
                f"O arquivo abaixo já existe:\n\n{out_path}\n\nDeseja substituí-lo?",
            ):
                return

        self.running = True
        self.btn_generate.configure(state="disabled", text="GERANDO RELATÓRIO…")
        self.btn_open.configure(state="disabled")
        self.status_var.set("Gerando relatório…")
        self.progress.configure(mode="indeterminate")
        self.progress.start(12)
        self._clear_log()
        modo = "sucinto" if self.modo_var.get().startswith("Sucinto") else "completo"
        self._append_log(
            f"Iniciando geração do relatório ({modo}, "
            f"{segment['periodicidade'].lower()}).", "info"
        )

        options = {
            "anexo": bool(self.anexo_var.get()) and modo == "completo",
            "anonimizar": bool(self.anon_var.get()),
            "open_after": bool(self.open_var.get()),
            "periodicidade": segment["periodicidade"],
            "segmento": segment,
            "modo": modo,
        }
        thread = threading.Thread(
            target=self._worker, args=(source, out_path, options), daemon=True
        )
        thread.start()

    def _worker(self, source: Path, out_path: Path, options: dict[str, Any]):
        def log(message: str, tag: str = "info"):
            self.queue.put(("log", message, tag))

        try:
            log("Lendo a planilha do SATU…")
            report = core.load_report(source)
            log(
                f"Arquivo: {report.total} {count_word(report.total, 'registro', 'registros')} • período original "
                f"{core.format_date(report.meta['periodo_inicio'])} a "
                f"{core.format_date(report.meta['periodo_fim'])}"
            )
            segment = options.get("segmento")
            if segment:
                core.filter_report_period(
                    report, segment, options.get("periodicidade", "Mensal")
                )
            log(
                f"Recorte: {report.meta.get('periodo_label', '')} • "
                f"{report.total} {count_word(report.total, 'registro', 'registros')} • "
                f"{report.meta.get('periodicidade', 'Mensal')} • "
                f"modelo {options.get('modo', 'completo')}"
            )
            for warning in report.warnings:
                log(f"Aviso: {warning}", "warn")

            log("Aplicando limpeza, classificação e análise de conteúdo…")
            enriched, analysis = content.analyze_content(
                report.df, anonymized=options["anonimizar"]
            )
            report.df = enriched
            report.meta["temas_resumo"] = [
                {"label": item["label"], "count": item["count"],
                 "pct": item["pct"]}
                for item in analysis["temas"]
            ]
            report.meta["criticidade_resumo"] = analysis["criticidade_resumo"]
            log(
                f"Análise concluída: {len(analysis['temas'])} "
f"{count_word(len(analysis['temas']), 'tema', 'temas')} • "
                f"criticidade média "
                f"{analysis['criticidade_resumo']['media']:.1f}".replace(".", ",")
                + f" • {analysis['criticidade_resumo']['alta']} relatos de alta criticidade"
            )

            log("Calculando indicadores quantitativos…")
            stats = core.build_stats(report.df, report.meta)
            previous = core.load_previous(
                self.history_dir, report.meta["periodo_inicio"],
                report.meta.get("periodicidade", "Mensal"),
            )
            comparison = core.compare_with_previous(stats, previous)
            if comparison:
                log(
                    f"Comparação com {comparison.get('previous_periodo', 'período anterior')} "
                    f"carregada."
                )
            else:
                log("Sem histórico anterior para esta periodicidade: o comparativo será habilitado no próximo ciclo.")

            log("Gerando textos e sínteses…")
            nar = narrative.build_narrative(report, stats, analysis, comparison)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            work_dir = self.assets_dir / "cache" / f"run_{timestamp}"
            work_dir.mkdir(parents=True, exist_ok=True)
            log("Gerando gráficos…")
            factory = charts.ChartFactory(work_dir / "charts")
            chart_paths = charts.build_all_charts(
                factory, report.df, stats, analysis
            )
            emblem = theme.ensure_emblem(self.base_dir)

            ctx = pdf.ReportContext(
                report=report,
                stats=stats,
                content=analysis,
                narrative=nar,
                charts=chart_paths,
                comparison=comparison,
                options=options,
                base_dir=self.base_dir,
                emblem=emblem,
                generated_at=datetime.now(),
                warnings=report.warnings,
            )
            log("Montando o PDF institucional…")
            pages = pdf.build_report(out_path, ctx)
            chosen = Path(ctx.output_path or out_path)
            size_mb = chosen.stat().st_size / (1024 * 1024)
            if chosen != out_path:
                log(
                    f"O arquivo de destino estava em uso. O PDF foi salvo "
                    f"como {chosen.name}.",
                    "warn",
                )
            log(
                f"PDF gerado com {pages} páginas • "
                f"{size_mb:.1f} MB".replace(".", ","),
                "ok",
            )
            try:
                core.save_history(
                    self.history_dir, stats, report.meta, str(chosen)
                )
                log("Histórico local atualizado.", "ok")
            except Exception as exc:
                log(f"Não foi possível atualizar o histórico: {exc}", "warn")

            self.queue.put(("done", str(chosen), pages, size_mb,
                            options.get("open_after", True)))
        except Exception:
            self.queue.put(("error", traceback.format_exc()))

    # ------------------------------------------------------------------
    # Fila / finalização
    # ------------------------------------------------------------------
    def _poll_queue(self):
        try:
            while True:
                message = self.queue.get_nowait()
                kind = message[0]
                if kind == "log":
                    self._append_log(message[1], message[2])
                elif kind == "done":
                    self._finish_success(
                        Path(message[1]), int(message[2]), float(message[3]),
                        bool(message[4]),
                    )
                elif kind == "error":
                    self._finish_error(message[1])
        except queue.Empty:
            pass
        self.after(120, self._poll_queue)

    def _finish_success(self, pdf_path: Path, pages: int, size_mb: float,
                        open_after: bool):
        self.running = False
        self.current_pdf = pdf_path
        self.progress.stop()
        self.progress.configure(mode="determinate", value=0)
        self.btn_generate.configure(state="normal", text="GERAR RELATÓRIO PDF")
        self.btn_open.configure(state="normal")
        self.status_var.set(
            f"Concluído: {pages} páginas • {size_mb:.1f} MB".replace(".", ",")
        )
        self._refresh_history()
        if open_after:
            self._open_pdf()
        messagebox.showinfo(
            "Relatório gerado",
            f"PDF gerado com sucesso.\n\n{pdf_path}\n\n"
            f"{pages} páginas • " + f"{size_mb:.1f}".replace(".", ",") + " MB",
        )

    def _finish_error(self, trace: str):
        self.running = False
        self.progress.stop()
        self.progress.configure(mode="determinate", value=0)
        self.btn_generate.configure(state="normal", text="GERAR RELATÓRIO PDF")
        self.status_var.set("Falha na geração. Consulte o registro.")
        self._append_log("Falha na geração do relatório:", "error")
        for line in trace.strip().splitlines()[-12:]:
            self._append_log(line, "error")
        if "Permission" in trace or "permission" in trace:
            messagebox.showerror(
                "PDF em uso",
                "O arquivo de destino está aberto em um leitor de PDF. "
                "Feche o arquivo e gere novamente.",
            )
        else:
            messagebox.showerror(
                "Erro na geração",
                "Não foi possível gerar o relatório. Consulte o registro de "
                "execução para mais detalhes.",
            )

    # ------------------------------------------------------------------
    # Utilidades de UI
    # ------------------------------------------------------------------
    def _append_log(self, message: str, tag: str = "info"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"[{timestamp}] {message}\n", tag)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def _refresh_history(self):
        files = sorted(self.history_dir.glob("sirmo_*.json"))
        if not files:
            self.history_lbl.configure(
                text="Nenhum relatório anterior. O primeiro ciclo será a base "
                     "para as comparações dos próximos meses."
            )
            return
        # tenta ler o último resumo
        for file in reversed(files):
            try:
                import json
                payload = json.loads(file.read_text(encoding="utf-8"))
                period = payload.get("periodo_label", "Período anterior")
                total = payload.get("total", "—")
                ciclo_word = count_word(
                    len(files), "ciclo registrado", "ciclos registrados"
                )
                total_word = count_word(
                    int(total) if str(total).isdigit() else 0,
                    "manifestação", "manifestações",
                )
                self.history_lbl.configure(
                    text=f"{len(files)} {ciclo_word}.\n"
                         f"Último: {period} • {total} {total_word}.\n"
                         f"Arquivo: {file.name}"
                )
                return
            except Exception:
                continue
        ciclo_word = count_word(
            len(files), "ciclo registrado", "ciclos registrados"
        )
        self.history_lbl.configure(text=f"{len(files)} {ciclo_word}.")

    def _clean_cache(self):
        cache = self.assets_dir / "cache"
        if not cache.exists():
            return
        runs = sorted(
            (p for p in cache.iterdir() if p.is_dir()),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for old in runs[6:]:
            try:
                for child in sorted(old.rglob("*"), reverse=True):
                    if child.is_file():
                        child.unlink(missing_ok=True)
                    elif child.is_dir():
                        child.rmdir()
                old.rmdir()
            except Exception:
                continue

    def _open_pdf(self):
        if self.current_pdf and self.current_pdf.exists():
            try:
                os.startfile(str(self.current_pdf))
            except Exception as exc:
                messagebox.showerror("Não foi possível abrir", str(exc))
        else:
            messagebox.showinfo(
                "Nenhum PDF disponível",
                "Gere um relatório primeiro.",
            )

    def _open_reports_folder(self):
        folder = Path(self.output_var.get().strip() or str(self.reports_dir))
        try:
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(str(folder))
        except Exception as exc:
            messagebox.showerror("Não foi possível abrir a pasta", str(exc))

    def _show_about(self):
        messagebox.showinfo(
            "Sobre o SIRMO",
            "SIRMO\n"
            "Sistema de Inteligência para Relatórios Mensais de Ocorrências\n\n"
            "Unidade: STIM — Superintendência de Transporte Coletivo "
            "Intermunicipal e Metropolitano\n"
            "Vinculação: SUBMOB-SEINFRA\n\n"
            "O SIRMO lê a planilha do SATU, gera recortes diários, semanais, "
            "quinzenais, mensais e anuais, organiza rankings por empresa, "
            "linha e veículo, realiza análise de conteúdo e produz relatórios "
            "completos ou sucintos para subsidiar a fiscalização junto ao "
            "SINTRAM.\n\n"
            "• Processamento 100% local, sem envio de dados à internet.\n"
            "• O histórico local permite comparação automática entre ciclos.\n"
            "• A classificação temática é lexical e o índice de criticidade é "
            "uma triagem; não substituem a apuração individual.\n\n"
            "Versão 1.1 • uso interno.",
        )

    def _on_close(self):
        if self.running:
            if not messagebox.askyesno(
                "Geração em andamento",
                "Há um relatório sendo gerado. Deseja encerrar mesmo assim?",
            ):
                return
        self.destroy()


def main():
    enable_dpi_awareness()
    app = SirmoApp()
    app.mainloop()


if __name__ == "__main__":
    main()
