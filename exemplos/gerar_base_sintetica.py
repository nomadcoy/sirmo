# -*- coding: utf-8 -*-
"""
Gera uma planilha 100% SINTÉTICA no layout do relatório do SATU.

Não contém dados reais, nomes, telefones, documentos ou manifestações
verdadeiras. Serve apenas para testar o SIRMO sem risco à LGPD.

Uso:
    python exemplos/gerar_base_sintetica.py
"""
from __future__ import annotations

import random
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

BASE_DIR = Path(__file__).resolve().parent
OUTPUT = BASE_DIR / "base_sintetica.xlsx"

HEADER = [
    "Nº / Ano da Ocorrência",
    "Data da Inclusão",
    "Solicitante",
    "Nº - Nome da Linha",
    "",
    "Placa / Nº Carro",
    "Consórcio / Empresa",
    "Tipo de Demanda",
    "Informações Complementares",
    "Tipo de Ocorrência",
    "",
    "Município da Ocorrência",
    "",
    "Meio de Entrada",
    "Assunto",
]

CONSORCIOS = [
    "CONSORCIO EXEMPLO ALFA - TRANSPORTES FICTICIOS LTDA.",
    "CONSORCIO EXEMPLO BETA - MOBILIDADE DEMONSTRATIVA LTDA.",
    "CONSORCIO EXEMPLO GAMA - VIACAO ILUSTRATIVA LTDA.",
]

LINHAS = [
    "9001-LINHA EXEMPLO ALFA/CENTRO",
    "9002-LINHA EXEMPLO BETA/TERMINAL NORTE",
    "9003-LINHA EXEMPLO GAMA/TERMINAL SUL",
    "9010-LINHA DEMONSTRATIVA VIA HOSPITAIS",
    "9020-LINHA DEMONSTRATIVA VIA UNIVERSIDADE",
]

MUNICIPIOS = [
    "BELO HORIZONTE",
    "CONTAGEM",
    "BETIM",
    "RIBEIRAO DAS NEVES",
    "IBIRITE",
    "VESPASIANO",
]

CASOS = [
    (
        "Descumprimento de Quadro de Horário - RMBH",
        "Relato sintético: o veículo da linha {linha} não passou no horário "
        "das {hora}; a situação é recorrente e prejudica usuários que "
        "dependem do transporte para chegar ao trabalho.",
    ),
    (
        "Descumprimento de Ponto de Embarque/Desembarque",
        "Relato sintético: o motorista da linha {linha} passou direto pelo "
        "ponto de embarque, mesmo após sinalização dos passageiros.",
    ),
    (
        "Estado de Conservação do Veículo",
        "Relato sintético: o veículo da linha {linha} apresenta poltronas "
        "danificadas, sujeira e falta de manutenção preventiva, com risco "
        "mecânico e situação recorrente.",
    ),
    (
        "Superlotação",
        "Relato sintético: o veículo da linha {linha} circulava lotado no "
        "horário das {hora}, impossibilitando o embarque de passageiros, "
        "inclusive de idosos, de forma recorrente.",
    ),
    (
        "Ar Condicionado - Desligado/Defeito",
        "Relato sintético: o ar-condicionado do veículo da linha {linha} "
        "estava desligado, causando desconforto aos passageiros.",
    ),
    (
        "Recusa de Passageiro",
        "Relato sintético: o motorista da linha {linha} recusou o embarque "
        "de passageiro idoso no ponto, sem justificativa e de forma recorrente.",
    ),
    (
        "Excesso de Velocidade/Imprudência",
        "Relato sintético: o veículo da linha {linha} trafegava em velocidade "
        "acima do permitido, realizou ultrapassagem perigosa e colocou em "
        "risco à vida dos passageiros; a situação é recorrente.",
    ),
    (
        "Relacionamento Usuário/Operador",
        "Relato sintético: o motorista da linha {linha} tratou os passageiros "
        "com grosseria e desrespeito, inclusive um idoso, de forma recorrente.",
    ),
    (
        "Cobrança abusiva",
        "Relato sintético: houve cobrança indevida da tarifa na linha {linha}, "
        "sem emissão de comprovante.",
    ),
    (
        "Elevador Inoperante",
        "Relato sintético: o elevador de acessibilidade do veículo da linha "
        "{linha} estava inoperante, impedindo o embarque de cadeirante idoso, "
        "com risco à vida e situação recorrente.",
    ),
    (
        "Outros",
        "Relato sintético: o letreiro do veículo da linha {linha} informava "
        "destino diferente do itinerário, causando confusão aos usuários.",
    ),
]

MEIOS = ["OGE", "Internet  -  Site"]
TIPOS_OCORRENCIA = ["Denúncia / Reclamação", "Solicitação de Serviços"]


def build_rows(total: int = 42) -> list[list[str]]:
    rng = random.Random(42)
    rows: list[list[str]] = []
    for i in range(total):
        tipo, template = rng.choice(CASOS)
        linha = rng.choice(LINHAS)
        consorcio = rng.choice(CONSORCIOS)
        municipio = rng.choice(MUNICIPIOS)
        hora = rng.choice(["05:30", "06:15", "06:40", "07:10", "17:20", "18:05"])
        day = rng.randint(1, 28)
        month = 1
        year = 2026
        info = template.format(linha=linha.split("-")[0], hora=hora)
        rows.append([
            f"{20000 + i}/2026",
            f"{day:02d}/{month:02d}/{year} {rng.randint(6, 20):02d}:{rng.randint(0, 59):02d}",
            "ANÔNIMO" if i % 3 == 0 else f"MANIFESTAÇÃO: 00000000{i:04d}",
            linha,
            "",
            "" if i % 2 else f"ABC{i % 9 + 1}D{rng.randint(10, 99)} Nº {10000 + i}",
            consorcio,
            tipo,
            info,
            TIPOS_OCORRENCIA[0] if i % 7 else TIPOS_OCORRENCIA[1],
            "",
            municipio,
            "",
            rng.choice(MEIOS),
            "TRANSPORTE RMBH",
        ])
    return rows


def main() -> None:
    rows = build_rows()
    wb = Workbook()
    ws = wb.active
    ws.title = "Page 1"

    ws["E1"] = "RELATÓRIO DE OCORRÊNCIAS POR LINHA E INFORMAÇÕES COMPLEMENTARES"
    ws["E2"] = "TRANSPORTE DA RMBH"
    ws["E3"] = "Período: 01/01/2026 à 31/01/2026"
    ws["K1"] = "DATA RELATÓRIO"
    ws["M1"] = "31/01/2026 18:00"
    ws["K2"] = "TOTAL DE OCORRÊNCIAS:"
    ws["M2"] = len(rows)

    header_fill = PatternFill("solid", fgColor="3C3C3B")
    header_font = Font(color="FFFFFF", bold=True, size=9)
    for col, value in enumerate(HEADER, start=1):
        cell = ws.cell(row=4, column=col, value=value)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(wrap_text=True, vertical="center")

    for r, row in enumerate(rows, start=5):
        for c, value in enumerate(row, start=1):
            ws.cell(row=r, column=c, value=value)

    widths = {
        "A": 16, "B": 18, "C": 26, "D": 46, "E": 3, "F": 22, "G": 44,
        "H": 38, "I": 70, "J": 24, "K": 3, "L": 22, "M": 3, "N": 18, "O": 18,
    }
    for col, width in widths.items():
        ws.column_dimensions[col].width = width

    wb.save(OUTPUT)
    print(f"Base sintética gerada em: {OUTPUT}")


if __name__ == "__main__":
    main()
