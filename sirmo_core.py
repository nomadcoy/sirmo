# -*- coding: utf-8 -*-
"""
SIRMO - núcleo de leitura, limpeza e estatística dos dados do SATU.
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

APP_NAME = "SIRMO"
APP_LONG = "Sistema de Inteligência para Relatórios Mensais de Ocorrências"
UNIT = "STIM"
UNIT_LONG = "Superintendência de Transporte Coletivo Intermunicipal e Metropolitano"
PARENT = "SUBMOB-SEINFRA"

MONTHS_PT = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril", 5: "Maio", 6: "Junho",
    7: "Julho", 8: "Agosto", 9: "Setembro", 10: "Outubro", 11: "Novembro",
    12: "Dezembro",
}
WEEKDAYS_PT = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira",
               "Sexta-feira", "Sábado", "Domingo"]
WEEKDAYS_SHORT = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]

CONSORCIO_DISPLAY = {
    "CONSORCIO LINHA VERDE-S&M TRANSPORTES SA":
        "Consórcio Linha Verde – S&M Transportes S.A.",
    "CONSORCIO VIA AMAZONAS-TURILESSA LTDA.":
        "Consórcio Via Amazonas – Turilessa Ltda.",
    "CONSORCIO METROPOLITANO DE TRANSPORTE-VIACAO NOVO RETIRO LTDA":
        "Consórcio Metropolitano de Transporte – Viação Novo Retiro Ltda.",
    "CONSORCIO ESMERALDAS NEVES-VIACAO NOVO RETIRO LTDA":
        "Consórcio Esmeraldas Neves – Viação Novo Retiro Ltda.",
    "CONSORCIO CIDADE INDUSTRIAL - CONCIDI-TRANSVIA LTDA.":
        "Consórcio Cidade Industrial (CONCIDI) – Transvia Ltda.",
    "CONSORCIO UNIMINAS-LAGUNA AUTO ONIBUS LTDA. (EMITUR)":
        "Consórcio Uniminas – Laguna Auto Ônibus Ltda. (Emitur)",
    "CONSORCIO ESTRADA REAL-TERRITORIAL TRANSPORTES E EMPREENDIMENTOS LTDA.":
        "Consórcio Estrada Real – Territorial Transportes e Empreendimentos Ltda.",
}

CONSORCIO_SHORT = {
    "CONSORCIO LINHA VERDE-S&M TRANSPORTES SA": "Linha Verde",
    "CONSORCIO VIA AMAZONAS-TURILESSA LTDA.": "Via Amazonas",
    "CONSORCIO METROPOLITANO DE TRANSPORTE-VIACAO NOVO RETIRO LTDA": "Metropolitano",
    "CONSORCIO ESMERALDAS NEVES-VIACAO NOVO RETIRO LTDA": "Esmeraldas Neves",
    "CONSORCIO CIDADE INDUSTRIAL - CONCIDI-TRANSVIA LTDA.": "Cidade Industrial",
    "CONSORCIO UNIMINAS-LAGUNA AUTO ONIBUS LTDA. (EMITUR)": "Uniminas",
    "CONSORCIO ESTRADA REAL-TERRITORIAL TRANSPORTES E EMPREENDIMENTOS LTDA.": "Estrada Real",
}

MEIO_DISPLAY = {
    "OGE": "Ouvidoria-Geral do Estado (OGE)",
    "INTERNET SITE": "Internet – Site",
}

TIPO_OCORRENCIA_DISPLAY = {
    "DENUNCIA RECLAMACAO": "Denúncia / Reclamação",
    "SOLICITACAO DE SERVICOS": "Solicitação de Serviços",
}

# ---------------------------------------------------------------------------
# Texto
# ---------------------------------------------------------------------------

def strip_accents(text: Any) -> str:
    if text is None:
        return ""
    s = unicodedata.normalize("NFKD", str(text))
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def norm_key(text: Any) -> str:
    s = strip_accents(text).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def clean_cell(value: Any) -> str:
    if value is None:
        return ""
    s = str(value).replace("\xa0", " ").replace("\r", "\n")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def clean_text_block(value: Any) -> str:
    s = clean_cell(value)
    s = re.sub(r"^\s*M?ANIFESTA[CÇ][AÃ]O\s*:?\s*\d{10,}\s*", "", s, flags=re.I)
    s = re.sub(r"^\s*MANIFESTANTE\s*:?\s*\d{10,}\s*", "", s, flags=re.I)
    s = re.sub(r"^[\s:;,.]+", "", s)
    return s.strip()


CONNECTORS = {
    "de", "da", "do", "das", "dos", "e", "em", "a", "o", "as", "os",
    "para", "por", "com", "via", "ao", "aos", "na", "no", "nas", "nos",
}
KEEP_UPPER = {
    "BH", "RMBH", "PED", "PCD", "UPA", "CEASA", "BR", "MG", "SEINFRA",
    "STIM", "SUBMOB", "SINTRAM", "OGE", "SA", "LTDA", "EPP", "ME", "AV",
    "R", "TV", "PC", "S/A", "DER", "DER-MG", "CONCIDI", "EMITUR",
}


def _cap_segment(seg: str) -> str:
    if not seg:
        return seg
    up = seg.upper()
    if up in KEEP_UPPER:
        return up
    if re.fullmatch(r"(?i)(?:[a-z]\.)+", seg):
        return seg.upper()
    return seg[:1].upper() + seg[1:]


def smart_title(text: Any) -> str:
    s = clean_cell(text)
    if not s:
        return ""
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"(\d+ª)([A-Za-zÀ-ÿ])", r"\1 \2", s)
    tokens = s.lower().split(" ")
    out: list[str] = []
    for i, token in enumerate(tokens):
        pieces = re.split(r"([/\-])", token)
        rebuilt = []
        for piece in pieces:
            if piece in ("/", "-"):
                rebuilt.append(piece)
                continue
            if piece == "":
                continue
            if piece in CONNECTORS and i > 0:
                rebuilt.append(piece)
            elif piece in {"i", "ii", "iii", "iv", "v", "vi"}:
                rebuilt.append(piece.upper())
            else:
                rebuilt.append(_cap_segment(piece))
        out.append("".join(rebuilt))
    result = " ".join(out)
    result = re.sub(r"\bBr-(\d{3})\b", r"BR-\1", result)
    result = re.sub(r"\bMg-(\d{3})\b", r"MG-\1", result)
    return result


def display_company(raw: str) -> str:
    raw = clean_cell(raw)
    if raw in CONSORCIO_DISPLAY:
        return CONSORCIO_DISPLAY[raw]
    upper = strip_accents(raw).upper()
    for key, value in CONSORCIO_DISPLAY.items():
        if strip_accents(key).upper() == upper:
            return value
    short = re.sub(r"(?i)^cons[oó]rcio\s+", "", raw)
    short = re.sub(r"(?i)\s*[-–].*$", "", short).strip()
    return smart_title(short or raw)


def short_company(raw: str) -> str:
    raw = clean_cell(raw)
    if raw in CONSORCIO_SHORT:
        return CONSORCIO_SHORT[raw]
    upper = strip_accents(raw).upper()
    for key, value in CONSORCIO_SHORT.items():
        if strip_accents(key).upper() == upper:
            return value
    label = display_company(raw)
    return label[:26]


def display_meio(raw: str) -> str:
    raw = clean_cell(raw)
    key = norm_key(raw).upper()
    for k, v in MEIO_DISPLAY.items():
        if norm_key(k).upper() == key:
            return v
    return smart_title(raw)


def display_tipo_ocorrencia(raw: str) -> str:
    raw = clean_cell(raw)
    key = norm_key(raw).upper()
    for k, v in TIPO_OCORRENCIA_DISPLAY.items():
        if norm_key(k).upper() == key:
            return v
    return raw


def display_municipio(raw: str) -> str:
    raw = clean_cell(raw)
    if not raw:
        return "Não informado"
    return smart_title(raw)


def parse_vehicle(raw: str) -> tuple[str, str, str]:
    """Separa a placa e o prefixo/número do veículo."""
    raw = clean_cell(raw)
    if not raw:
        return "", "", ""
    match = re.match(
        r"^\s*([A-Za-z0-9]{5,10})\s*(?:N[º°o]?\.?\s*([A-Za-z0-9-]+))?",
        raw, re.I,
    )
    if match:
        placa = match.group(1).upper()
        numero = (match.group(2) or "").upper()
        display = f"{placa} – Nº {numero}" if numero else placa
        return placa, numero, display
    return raw.upper(), "", raw


def parse_line(raw: str) -> tuple[str, str, str]:
    raw = clean_cell(raw)
    match = re.match(r"^\s*([0-9]{3,4}[A-Za-z]?)\s*[-–—]\s*(.+?)\s*$", raw)
    if match:
        numero = match.group(1).upper()
        nome = smart_title(match.group(2))
        return numero, nome, f"{numero} – {nome}"
    nome = smart_title(raw)
    return "", nome, nome


def period_label(start: date | None, end: date | None) -> str:
    if not start or not end:
        return "Período não identificado"
    if start.month == end.month and start.year == end.year:
        return f"{MONTHS_PT[start.month]} de {start.year}"
    return f"{start.strftime('%d/%m/%Y')} a {end.strftime('%d/%m/%Y')}"


def period_short(start: date | None, end: date | None) -> str:
    if not start or not end:
        return "SEM PERÍODO"
    if start.month == end.month and start.year == end.year:
        return f"{MONTHS_PT[start.month][:3].upper()}/{start.year}"
    return f"{start.strftime('%m/%Y')} a {end.strftime('%m/%Y')}"


def format_date(value: Any) -> str:
    if isinstance(value, (datetime, pd.Timestamp)):
        return value.strftime("%d/%m/%Y")
    if isinstance(value, date):
        return value.strftime("%d/%m/%Y")
    return str(value)


# ---------------------------------------------------------------------------
# Classificação do tipo de demanda
# ---------------------------------------------------------------------------

CANON_QUADRO = "Descumprimento de quadro de horário"
CANON_ALTERACAO_QUADRO = "Alteração do quadro de horários"
CANON_FERIAS = "Quadro de horários – férias/dias atípicos"
CANON_NOVOS_HORARIOS = "Criação de novos horários"
CANON_SOLIC_QUADRO = "Solicitação de quadro de horário"
CANON_PONTO = "Descumprimento de ponto de embarque/desembarque"
CANON_ALT_PONTO = "Alteração de ponto de embarque/desembarque"
CANON_RECUSA = "Recusa de passageiro"
CANON_NAO_EMBARQUE = "Não aguardando embarque"
CANON_NAO_DESEMBARQUE = "Não aguardando desembarque"
CANON_CONSERVACAO = "Estado de conservação do veículo"
CANON_AR = "Ar-condicionado – desligado/defeito"
CANON_ELEVADOR = "Elevador inoperante"
CANON_RELACIONAMENTO = "Relacionamento usuário/operador"
CANON_VELOCIDADE = "Excesso de velocidade/imprudência"
CANON_SEGURANCA = "Segurança"
CANON_CELULAR = "Motorista utilizando telefone celular"
CANON_PORTA = "Circulando com porta aberta"
CANON_ROLETA = "Manipulação de roleta"
CANON_AMBULANTE = "Permitir entrada de vendedor ambulante"
CANON_ITINERARIO = "Descumprimento de itinerário"
CANON_ALT_ITINERARIO = "Alteração de itinerário"
CANON_ITINERARIO_INFO = "Itinerário de linhas (informação)"
CANON_SEM_IDENT = "Ônibus sem identificação"
CANON_COBRANCA = "Cobrança abusiva"
CANON_CARTAO = "Cartão Ótimo"
CANON_SUPERLOTACAO = "Superlotação"
CANON_SEM_COBRADOR = "Veículo sem cobrador"
CANON_DADOS = "Dados: linhas/veículos/empresa"
CANON_AUTO = "Cópia de auto de infração"
CANON_PED = "Solicitação de pontos de parada (PED)"
CANON_RETARDO = "Retardando a viagem"
CANON_ACIDENTE = "Acidente"
CANON_OUTROS = "Outros"

FAMILY_PONTUALIDADE = "Pontualidade e oferta de viagens"
FAMILY_PONTO = "Atendimento no ponto e recusa"
FAMILY_CONSERVACAO = "Conservação e conforto"
FAMILY_CONDUTA = "Conduta e relacionamento"
FAMILY_SEGURANCA = "Segurança e conduta"
FAMILY_ITINERARIO = "Itinerário e informação"
FAMILY_COBRANCA = "Cobrança e bilhetagem"
FAMILY_GESTAO = "Gestão e dados"
FAMILY_OUTROS = "Outros"

FAMILY_OF = {
    CANON_QUADRO: FAMILY_PONTUALIDADE,
    CANON_ALTERACAO_QUADRO: FAMILY_PONTUALIDADE,
    CANON_FERIAS: FAMILY_PONTUALIDADE,
    CANON_NOVOS_HORARIOS: FAMILY_PONTUALIDADE,
    CANON_SOLIC_QUADRO: FAMILY_PONTUALIDADE,
    CANON_RETARDO: FAMILY_PONTUALIDADE,
    CANON_PONTO: FAMILY_PONTO,
    CANON_ALT_PONTO: FAMILY_PONTO,
    CANON_RECUSA: FAMILY_PONTO,
    CANON_NAO_EMBARQUE: FAMILY_PONTO,
    CANON_NAO_DESEMBARQUE: FAMILY_PONTO,
    CANON_CONSERVACAO: FAMILY_CONSERVACAO,
    CANON_AR: FAMILY_CONSERVACAO,
    CANON_ELEVADOR: FAMILY_CONSERVACAO,
    CANON_SUPERLOTACAO: FAMILY_CONSERVACAO,
    CANON_RELACIONAMENTO: FAMILY_CONDUTA,
    CANON_SEM_COBRADOR: FAMILY_CONDUTA,
    CANON_VELOCIDADE: FAMILY_SEGURANCA,
    CANON_SEGURANCA: FAMILY_SEGURANCA,
    CANON_CELULAR: FAMILY_SEGURANCA,
    CANON_PORTA: FAMILY_SEGURANCA,
    CANON_ROLETA: FAMILY_SEGURANCA,
    CANON_AMBULANTE: FAMILY_SEGURANCA,
    CANON_ACIDENTE: FAMILY_SEGURANCA,
    CANON_ITINERARIO: FAMILY_ITINERARIO,
    CANON_ALT_ITINERARIO: FAMILY_ITINERARIO,
    CANON_ITINERARIO_INFO: FAMILY_ITINERARIO,
    CANON_SEM_IDENT: FAMILY_ITINERARIO,
    CANON_COBRANCA: FAMILY_COBRANCA,
    CANON_CARTAO: FAMILY_COBRANCA,
    CANON_DADOS: FAMILY_GESTAO,
    CANON_AUTO: FAMILY_GESTAO,
    CANON_PED: FAMILY_GESTAO,
    CANON_OUTROS: FAMILY_OUTROS,
}

FAMILY_ORDER = [
    FAMILY_PONTUALIDADE, FAMILY_PONTO, FAMILY_CONSERVACAO, FAMILY_CONDUTA,
    FAMILY_SEGURANCA, FAMILY_ITINERARIO, FAMILY_COBRANCA, FAMILY_GESTAO,
    FAMILY_OUTROS,
]


def _is_truncated(token: str) -> bool:
    t = strip_accents(token).lower().strip(" -|/")
    if not t:
        return True
    if len(t) < 9:
        return True
    last = re.split(r"\s+", t)[-1]
    return last in {"de", "da", "do", "das", "dos", "e", "em", "com", "por", "a", "o"}


def canonicalize_tipo(token: str) -> str | None:
    raw = clean_cell(token).strip(" |")
    if not raw:
        return None
    n = norm_key(raw)
    if not n:
        return None

    if "quadro de horario" in n or "quadro de horarios" in n:
        if "alter" in n or "reclam" in n:
            return CANON_ALTERACAO_QUADRO
        if "ferias" in n or "atipic" in n:
            return CANON_FERIAS
        if "criacao" in n:
            return CANON_NOVOS_HORARIOS
        if "solicitacao" in n:
            return CANON_SOLIC_QUADRO
        return CANON_QUADRO
    if "criacao de novos horarios" in n:
        return CANON_NOVOS_HORARIOS
    if "solicitacao de quadro" in n:
        return CANON_SOLIC_QUADRO
    if "ponto de embarque" in n or "ponto de parada" in n:
        if "alteracao" in n:
            return CANON_ALT_PONTO
        if "solicitacao" in n:
            return CANON_PED
        return CANON_PONTO
    if "itinerario de linhas" in n:
        return CANON_ITINERARIO_INFO
    if "alteracao de itinerario" in n:
        return CANON_ALT_ITINERARIO
    if "descumprimento de itinerario" in n:
        return CANON_ITINERARIO
    if "estado de conservacao" in n or "conservacao do veiculo" in n:
        return CANON_CONSERVACAO
    if "ar condicionado" in n:
        return CANON_AR
    if "elevador inoperante" in n:
        return CANON_ELEVADOR
    if "recusa de passageiro" in n:
        return CANON_RECUSA
    if "relacionamento usuario" in n or n.startswith("relacionamento"):
        return CANON_RELACIONAMENTO
    if "superlotacao" in n:
        return CANON_SUPERLOTACAO
    if "veiculo sem cobrador" in n or "sem cobrador" in n:
        return CANON_SEM_COBRADOR
    if "excesso de velocidade" in n or "imprudencia" in n:
        return CANON_VELOCIDADE
    if "cobranca abusiva" in n:
        return CANON_COBRANCA
    if "onibus sem identificacao" in n or "sem identificacao" in n:
        return CANON_SEM_IDENT
    if n == "acidente" or n.startswith("acidente"):
        return CANON_ACIDENTE
    if n == "seguranca" or n.startswith("seguranca"):
        return CANON_SEGURANCA
    if "telefone" in n:
        return CANON_CELULAR
    if "nao aguardando desembarque" in n:
        return CANON_NAO_DESEMBARQUE
    if "nao aguardando embarque" in n:
        return CANON_NAO_EMBARQUE
    if "retardando a viagem" in n:
        return CANON_RETARDO
    if "manipulacao de roleta" in n:
        return CANON_ROLETA
    if "cartao otimo" in n:
        return CANON_CARTAO
    if "porta aberta" in n:
        return CANON_PORTA
    if "vendedor ambulante" in n:
        return CANON_AMBULANTE
    if "solicitacao de pontos de parada" in n:
        return CANON_PED
    if "dados linhas" in n or n.startswith("dados"):
        return CANON_DADOS
    if "copia de auto de infracao" in n:
        return CANON_AUTO
    if n.startswith("outros") or n == "outro":
        return CANON_OUTROS
    if _is_truncated(raw):
        return None
    return smart_title(raw)


def split_tipos(raw: str) -> tuple[list[str], list[str]]:
    tokens = [t.strip() for t in re.split(r"\|", clean_cell(raw)) if t.strip()]
    tipos: list[str] = []
    for token in tokens:
        canon = canonicalize_tipo(token)
        if canon and canon not in tipos:
            tipos.append(canon)
    families: list[str] = []
    for tipo in tipos:
        fam = FAMILY_OF.get(tipo, FAMILY_OUTROS)
        if fam not in families:
            families.append(fam)
    if not tipos:
        tipos = [CANON_OUTROS]
        families = [FAMILY_OUTROS]
    return tipos, families


# ---------------------------------------------------------------------------
# Leitura da planilha
# ---------------------------------------------------------------------------

@dataclass
class ReportData:
    source_path: str
    df: pd.DataFrame
    meta: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    @property
    def total(self) -> int:
        return int(len(self.df))


COLUMN_SPECS = {
    "num": (("ano da ocorrencia",),),
    "data_raw": (("data da inclusao",),),
    "solicitante": (("solicitante",),),
    "linha_raw": (("nome da linha",),),
    "placa": (("placa",),),
    "consorcio_raw": (("consorcio", "empresa"),),
    "tipo_demanda_raw": (("tipo de demanda",),),
    "info": (("informacoes complementares",),),
    "tipo_ocorrencia_raw": (("tipo de ocorrencia",),),
    "municipio_raw": (("municipio da ocorrencia",),),
    "meio_raw": (("meio de entrada",),),
    "assunto": (("assunto",),),
}


def _find_header_row(raw: pd.DataFrame) -> int:
    limit = min(len(raw), 40)
    for idx in range(limit):
        joined = " ".join(norm_key(v) for v in raw.iloc[idx].tolist())
        if "informacoes complementares" in joined and "tipo de ocorrencia" in joined:
            return idx
    return 3


def _map_columns(raw: pd.DataFrame, header_row: int) -> dict[str, int]:
    headers = [norm_key(v) for v in raw.iloc[header_row].tolist()]
    mapping: dict[str, int] = {}
    for key, alternatives in COLUMN_SPECS.items():
        found = None
        for alt in alternatives:
            for idx, header in enumerate(headers):
                if all(part in header for part in alt):
                    found = idx
                    break
            if found is not None:
                break
        if found is not None:
            mapping[key] = found
    if "num" not in mapping and len(headers) > 0:
        mapping["num"] = 0
    missing = [key for key in COLUMN_SPECS if key not in mapping]
    if missing:
        raise ValueError("Não foi possível localizar as colunas: " + ", ".join(missing))
    return mapping


def _meta_above(raw: pd.DataFrame, header_row: int) -> dict[str, Any]:
    meta: dict[str, Any] = {}
    period_re = re.compile(
        r"Per[ií]odo:\s*(\d{2}/\d{2}/\d{4})\s*[^\d]{1,10}\s*(\d{2}/\d{2}/\d{4})",
        re.I,
    )
    for idx in range(header_row):
        cells = [clean_cell(v) for v in raw.iloc[idx].tolist()]
        joined = " | ".join(c for c in cells if c)
        if not joined:
            continue
        if "periodo_inicio" not in meta:
            match = period_re.search(joined)
            if match:
                meta["periodo_inicio"] = datetime.strptime(match.group(1), "%d/%m/%Y").date()
                meta["periodo_fim"] = datetime.strptime(match.group(2), "%d/%m/%Y").date()
        for i, cell in enumerate(cells):
            nc = norm_key(cell)
            if nc == "data relatorio" and "data_relatorio" not in meta:
                for nxt in cells[i + 1:]:
                    if nxt:
                        meta["data_relatorio"] = nxt
                        break
            if "total de ocorrencias" in nc and "total_declarado" not in meta:
                for nxt in cells[i + 1:]:
                    if re.fullmatch(r"\d{1,6}", nxt.strip()):
                        meta["total_declarado"] = int(nxt.strip())
                        break
                if "total_declarado" not in meta:
                    match = re.search(r"(\d{1,6})", cell)
                    if match:
                        meta["total_declarado"] = int(match.group(1))
    return meta


def read_metadata(path: str | Path) -> dict[str, Any]:
    path = str(path)
    raw = pd.read_excel(path, header=None, dtype=str, keep_default_na=False)
    header_row = _find_header_row(raw)
    meta = _meta_above(raw, header_row)
    meta["header_row"] = header_row
    meta["source_path"] = path
    meta["total_linhas"] = max(0, len(raw) - header_row - 1)
    if meta.get("periodo_inicio") and meta.get("periodo_fim"):
        meta["periodo_label"] = period_label(
            meta["periodo_inicio"], meta["periodo_fim"]
        )
        meta["periodo_curto"] = period_short(
            meta["periodo_inicio"], meta["periodo_fim"]
        )
        meta["periodo_chave"] = meta["periodo_inicio"].strftime("%Y-%m")
    return meta


def load_report(path: str | Path) -> ReportData:
    path = str(path)
    if not Path(path).exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {path}")
    suffix = Path(path).suffix.lower()
    if suffix not in (".xls", ".xlsx", ".xlsm"):
        raise ValueError("Selecione um arquivo .xls ou .xlsx gerado pelo SATU.")

    raw = pd.read_excel(path, header=None, dtype=str, keep_default_na=False)
    header_row = _find_header_row(raw)
    mapping = _map_columns(raw, header_row)
    meta = _meta_above(raw, header_row)

    body = raw.iloc[header_row + 1:].reset_index(drop=True)
    frame = pd.DataFrame()
    for key, idx in mapping.items():
        frame[key] = body.iloc[:, idx].map(clean_cell)

    frame = frame[
        (frame["num"].str.strip() != "") | (frame["linha_raw"].str.strip() != "")
    ].copy()
    frame = frame[frame["num"].str.strip() != ""].copy()
    frame = frame.reset_index(drop=True)

    if frame.empty:
        raise ValueError("A planilha não contém registros de ocorrência.")

    for key in ("solicitante", "placa", "consorcio_raw", "tipo_demanda_raw",
                "tipo_ocorrencia_raw", "municipio_raw", "meio_raw", "assunto",
                "linha_raw", "num"):
        frame[key] = frame[key].fillna("").astype(str).str.strip()
    frame["info"] = frame["info"].fillna("").astype(str)

    frame["info_limpa"] = frame["info"].map(clean_text_block)
    frame["linha_num"], frame["linha_nome"], frame["linha"] = zip(
        *frame["linha_raw"].map(parse_line)
    )
    frame["placa_id"], frame["veiculo_num"], frame["placa_display"] = zip(
        *frame["placa"].map(parse_vehicle)
    )
    frame["consorcio"] = frame["consorcio_raw"].map(display_company)
    frame["consorcio_curto"] = frame["consorcio_raw"].map(short_company)
    frame["municipio"] = frame["municipio_raw"].map(display_municipio)
    frame["meio"] = frame["meio_raw"].map(display_meio)
    frame["tipo_ocorrencia"] = frame["tipo_ocorrencia_raw"].map(display_tipo_ocorrencia)
    frame["assunto"] = frame["assunto"].map(smart_title)

    parsed = frame["tipo_demanda_raw"].map(split_tipos)
    frame["tipo_demanda"] = [item[0] for item in parsed]
    frame["tipo_demanda_familias"] = [item[1] for item in parsed]
    frame["tipo_demanda_principal"] = [
        (item[0][0] if item[0] else CANON_OUTROS) for item in parsed
    ]
    frame["familia_principal"] = [
        (item[1][0] if item[1] else FAMILY_OUTROS) for item in parsed
    ]

    parsed_dt = pd.to_datetime(frame["data_raw"], format="%d/%m/%Y %H:%M", errors="coerce")
    fallback = pd.to_datetime(frame["data_raw"], dayfirst=True, errors="coerce")
    frame["data"] = parsed_dt.fillna(fallback)
    bad_dates = int(frame["data"].isna().sum())
    if bad_dates:
        frame.loc[frame["data"].isna(), "data"] = pd.Timestamp(
            meta.get("periodo_inicio") or date.today()
        )
    frame["dia"] = frame["data"].dt.date
    frame["ano_mes"] = frame["data"].dt.strftime("%Y-%m")
    frame["hora_registro"] = frame["data"].dt.hour
    frame["dia_semana"] = frame["data"].dt.weekday
    frame["data_fmt"] = frame["data"].dt.strftime("%d/%m/%Y")
    frame["hora_fmt"] = frame["data"].dt.strftime("%H:%M")

    start = meta.get("periodo_inicio")
    end = meta.get("periodo_fim")
    if not start:
        start = frame["data"].min().date()
    if not end:
        end = frame["data"].max().date()
    meta["periodo_inicio"] = start
    meta["periodo_fim"] = end
    meta["periodo_label"] = period_label(start, end)
    meta["periodo_curto"] = period_short(start, end)
    meta["periodo_chave"] = start.strftime("%Y-%m")
    meta["periodo_dias"] = (end - start).days + 1
    meta["periodicidade"] = meta.get("periodicidade", "Mensal")
    meta["periodicidade_key"] = meta.get(
        "periodicidade_key", norm_key(meta["periodicidade"])
    )
    meta["recorte_key"] = meta.get("recorte_key", meta["periodo_chave"])
    meta["recorte_label"] = meta.get("recorte_label", meta["periodo_label"])
    meta["titulo_relatorio"] = meta.get(
        "titulo_relatorio", "Relatório Mensal de Ocorrências"
    )
    if "data_relatorio" not in meta:
        meta["data_relatorio"] = datetime.now().strftime("%d/%m/%Y %H:%M")
    meta["total"] = len(frame)
    meta["total_declarado"] = meta.get("total_declarado", len(frame))

    def relato_key(text: str) -> str:
        return norm_key(text)[:260]

    keys = frame["info_limpa"].map(relato_key)
    duplicate_mask = keys.duplicated(keep=False) & (keys.str.len() > 40)
    df_dup = frame[duplicate_mask]
    grupos = df_dup.groupby(keys[duplicate_mask]).ngroups if not df_dup.empty else 0
    meta["relatos_duplicados_grupos"] = int(grupos)
    meta["relatos_duplicados_extras"] = int(len(df_dup) - grupos) if grupos else 0
    frame["relato_duplicado"] = duplicate_mask

    warnings: list[str] = []
    if bad_dates:
        warnings.append(f"{bad_dates} registro(s) com data inválida.")
    if meta.get("total_declarado") and meta["total_declarado"] != len(frame):
        warnings.append(
            f"Total declarado no cabeçalho ({meta['total_declarado']}) difere "
            f"do total de linhas lidas ({len(frame)})."
        )
    empty_info = int(frame["info_limpa"].str.len().eq(0).sum())
    if empty_info:
        warnings.append(f"{empty_info} registro(s) sem informações complementares.")

    return ReportData(source_path=path, df=frame, meta=meta, warnings=warnings)


# ---------------------------------------------------------------------------
# Estatística
# ---------------------------------------------------------------------------

def _pct(part: float, whole: float) -> float:
    return (part / whole * 100.0) if whole else 0.0


def _mode(series: pd.Series) -> str:
    values = series.dropna().astype(str)
    values = values[values.str.strip() != ""]
    if values.empty:
        return ""
    return str(values.value_counts().index[0])


def _counter_items(counter: Counter, total: int, top: int | None = None,
                   label_fn=None) -> list[dict[str, Any]]:
    items = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))
    if top is not None and len(items) > top:
        head = items[:top]
        rest = sum(v for _, v in items[top:])
        result = [
            {"label": (label_fn(k) if label_fn else k), "count": int(v),
             "pct": _pct(v, total)}
            for k, v in head
        ]
        if rest:
            result.append({"label": "Demais", "count": int(rest),
                           "pct": _pct(rest, total)})
        return result
    return [
        {"label": (label_fn(k) if label_fn else k), "count": int(v),
         "pct": _pct(v, total)}
        for k, v in items
    ]


def _severity_mean(grp: pd.DataFrame) -> float | None:
    if "criticidade" not in grp:
        return None
    value = grp["criticidade"].mean()
    return float(value) if pd.notna(value) else None


def _high_pct(grp: pd.DataFrame) -> float:
    if "criticidade_faixa" not in grp or grp.empty:
        return 0.0
    return _pct((grp["criticidade_faixa"] == "Alta").sum(), len(grp))


def build_stats(df: pd.DataFrame, meta: dict[str, Any] | None = None) -> dict[str, Any]:
    total = len(df)
    stats: dict[str, Any] = {"total": total}
    meta = meta or {}

    stats["tipos_ocorrencia"] = _counter_items(Counter(df["tipo_ocorrencia"]), total)
    stats["meios"] = _counter_items(Counter(df["meio"]), total)

    fam_counter: Counter = Counter()
    tipo_counter: Counter = Counter()
    for fams in df["tipo_demanda_familias"]:
        for fam in fams:
            fam_counter[fam] += 1
    for tipos in df["tipo_demanda"]:
        for tipo in tipos:
            tipo_counter[tipo] += 1
    fam_order = {name: i for i, name in enumerate(FAMILY_ORDER)}
    fam_items = _counter_items(fam_counter, total)
    fam_items.sort(key=lambda item: (-item["count"], fam_order.get(item["label"], 99)))
    stats["familias"] = fam_items
    stats["tipos_demanda"] = _counter_items(tipo_counter, total)
    stats["tipos_demanda_multi"] = len(tipo_counter)

    consorcios = []
    for raw, grp in df.groupby("consorcio_raw", sort=False):
        short = short_company(raw)
        full = display_company(raw)
        fams = Counter(x for lst in grp["tipo_demanda_familias"] for x in lst)
        tipos = Counter(x for lst in grp["tipo_demanda"] for x in lst)
        top_fam = fams.most_common(1)[0][0] if fams else FAMILY_OUTROS
        top_tipo = tipos.most_common(1)[0][0] if tipos else CANON_OUTROS
        top_line = _mode(grp["linha"])
        if "temas_list" in grp.columns:
            temas = Counter(x for lst in grp["temas_list"] for x in lst)
        else:
            temas = Counter()
        consorcios.append({
            "raw": raw,
            "nome": full,
            "curto": short,
            "count": int(len(grp)),
            "pct": _pct(len(grp), total),
            "linhas": int(grp["linha"].nunique()),
            "municipios": int(grp["municipio"].nunique()),
            "top_familia": top_fam,
            "top_familia_n": int(fams.most_common(1)[0][1]) if fams else 0,
            "top_tipo": top_tipo,
            "top_tipo_n": int(tipos.most_common(1)[0][1]) if tipos else 0,
            "top_linha": top_line,
            "top_linha_n": int((grp["linha"] == top_line).sum()) if top_line else 0,
            "top_tema": temas.most_common(1)[0][0] if temas else "",
            "top_tema_n": int(temas.most_common(1)[0][1]) if temas else 0,
            "criticidade_media": _severity_mean(grp),
            "alta_pct": _high_pct(grp),
            "municipio_principal": _mode(grp["municipio"]),
        })
    consorcios.sort(key=lambda item: (-item["count"], item["nome"]))
    stats["consorcios"] = consorcios

    linhas = []
    for line, grp in df.groupby("linha", sort=False):
        fcount = Counter(x for lst in grp["tipo_demanda_familias"] for x in lst)
        linhas.append({
            "linha": line,
            "numero": _mode(grp["linha_num"]),
            "nome": _mode(grp["linha_nome"]),
            "count": int(len(grp)),
            "pct": _pct(len(grp), total),
            "consorcio": _mode(grp["consorcio"]),
            "consorcio_curto": _mode(grp["consorcio_curto"]),
            "municipio": _mode(grp["municipio"]),
            "top_familia": fcount.most_common(1)[0][0] if fcount else FAMILY_OUTROS,
            "criticidade_media": _severity_mean(grp),
            "alta_pct": _high_pct(grp),
            "dias": int(grp["dia"].nunique()),
        })
    linhas.sort(key=lambda item: (-item["count"], item["linha"]))
    stats["linhas"] = linhas
    stats["linhas_top"] = linhas[:15]
    stats["linhas_criticas"] = [item for item in linhas if item["count"] >= 5][:15]
    stats["n_linhas"] = len(linhas)

    veiculos = []
    identified = df[df["placa_id"].astype(str).str.strip() != ""]
    identified_total = len(identified)
    for placa, grp in identified.groupby("placa_id", sort=False):
        fcount = Counter(x for lst in grp["tipo_demanda_familias"] for x in lst)
        if "temas_list" in grp.columns:
            temas = Counter(x for lst in grp["temas_list"] for x in lst)
        else:
            temas = Counter()
        top_line = _mode(grp["linha"])
        veiculos.append({
            "placa": placa,
            "numero": _mode(grp["veiculo_num"]) or "—",
            "display": _mode(grp["placa_display"]) or placa,
            "count": int(len(grp)),
            "pct": _pct(len(grp), total),
            "pct_identificados": _pct(len(grp), identified_total),
            "consorcio": _mode(grp["consorcio"]),
            "consorcio_curto": _mode(grp["consorcio_curto"]),
            "linha": top_line,
            "linha_n": int((grp["linha"] == top_line).sum()) if top_line else 0,
            "linhas": int(grp["linha"].nunique()),
            "municipio": _mode(grp["municipio"]),
            "top_familia": fcount.most_common(1)[0][0] if fcount else FAMILY_OUTROS,
            "top_tema": temas.most_common(1)[0][0] if temas else "",
            "criticidade_media": _severity_mean(grp),
            "alta_pct": _high_pct(grp),
            "dias": int(grp["dia"].nunique()),
        })
    veiculos.sort(key=lambda item: (-item["count"], item["placa"]))
    stats["veiculos"] = veiculos
    stats["veiculos_top"] = veiculos[:15]
    stats["n_veiculos"] = len(veiculos)
    stats["veiculos_identificados"] = int(identified_total)
    stats["veiculos_pct_total"] = _pct(identified_total, total)
    stats["veiculos_recorrentes"] = [
        item for item in veiculos if item["count"] >= 3
    ]

    municipios = []
    for city, grp in df.groupby("municipio", sort=False):
        fcount = Counter(x for lst in grp["tipo_demanda_familias"] for x in lst)
        municipios.append({
            "municipio": city,
            "count": int(len(grp)),
            "pct": _pct(len(grp), total),
            "consorcio": _mode(grp["consorcio"]),
            "consorcio_curto": _mode(grp["consorcio_curto"]),
            "top_familia": fcount.most_common(1)[0][0] if fcount else FAMILY_OUTROS,
            "criticidade_media": _severity_mean(grp),
            "linhas": int(grp["linha"].nunique()),
        })
    municipios.sort(key=lambda item: (-item["count"], item["municipio"]))
    stats["municipios"] = municipios

    period_start = meta.get("periodo_inicio") or df["data"].min().date()
    period_end = meta.get("periodo_fim") or df["data"].max().date()
    all_days = pd.date_range(period_start, period_end, freq="D")
    daily_counter = Counter(df["dia"])
    stats["diario"] = [
        {"data": d.date(), "count": int(daily_counter.get(d.date(), 0))}
        for d in all_days
    ]
    stats["periodo_inicio"] = period_start
    stats["periodo_fim"] = period_end
    stats["periodo_label"] = meta.get("periodo_label", "")
    stats["periodo_curto"] = meta.get("periodo_curto", "")
    stats["periodo_dias"] = (period_end - period_start).days + 1
    stats["dias_com_registro"] = len(daily_counter)
    stats["media_dia"] = total / max(1, len(all_days))
    if daily_counter:
        peak_day, peak_count = daily_counter.most_common(1)[0]
        stats["pico_dia"] = {"data": peak_day, "count": int(peak_count)}
    else:
        stats["pico_dia"] = None

    weekday_counter = Counter(df["dia_semana"])
    stats["semana"] = [
        {"label": WEEKDAYS_SHORT[i], "nome": WEEKDAYS_PT[i],
         "count": int(weekday_counter.get(i, 0)),
         "pct": _pct(weekday_counter.get(i, 0), total)}
        for i in range(7)
    ]
    stats["pico_semana"] = max(stats["semana"], key=lambda item: item["count"])

    hour_counter = Counter(df["hora_registro"].dropna().astype(int))
    stats["horas"] = [
        {"hora": h, "count": int(hour_counter.get(h, 0)),
         "pct": _pct(hour_counter.get(h, 0), total)}
        for h in range(24)
    ]
    stats["pico_hora"] = max(stats["horas"], key=lambda item: item["count"])

    month_counter = Counter(df["ano_mes"])
    years = sorted({str(key)[:4] for key in month_counter})
    stats["mensal"] = []
    for key in sorted(month_counter):
        year = str(key)[:4]
        month = int(str(key)[5:7])
        label = MONTHS_PT[month][:3]
        if len(years) > 1:
            label = f"{label}/{year[-2:]}"
        stats["mensal"].append({
            "label": label,
            "key": str(key),
            "count": int(month_counter[key]),
            "pct": _pct(month_counter[key], total),
        })
    stats["pico_mes"] = (
        max(stats["mensal"], key=lambda item: item["count"])
        if stats["mensal"] else None
    )

    top5 = sum(item["count"] for item in linhas[:5])
    top10 = sum(item["count"] for item in linhas[:10])
    top3c = sum(item["count"] for item in consorcios[:3])
    stats["concentracao"] = {
        "top5_linhas": top5,
        "top5_linhas_pct": _pct(top5, total),
        "top10_linhas": top10,
        "top10_linhas_pct": _pct(top10, total),
        "top3_consorcios": top3c,
        "top3_consorcios_pct": _pct(top3c, total),
        "hhi_consorcios": sum((c["pct"] / 100.0) ** 2 for c in consorcios),
    }

    dup_mask = df.get("relato_duplicado", pd.Series(False, index=df.index)).astype(bool)
    dup_df = df[dup_mask]
    dup_groups = (
        dup_df.groupby(dup_df["info_limpa"].map(lambda s: norm_key(s)[:260])).ngroups
        if not dup_df.empty else 0
    )
    stats["qualidade"] = {
        "com_veiculo": int((df["placa"].str.strip() != "").sum()),
        "sem_veiculo": int((df["placa"].str.strip() == "").sum()),
        "sem_info": int((df["info_limpa"].str.strip() == "").sum()),
        "n_municipios": int(df["municipio"].nunique()),
        "n_consorcios": int(df["consorcio"].nunique()),
        "n_linhas": int(df["linha"].nunique()),
        "n_veiculos": int(df.loc[df["placa_id"].str.strip() != "", "placa_id"].nunique()),
        "n_solicitacoes": int(df["tipo_ocorrencia"].str.contains("Solicita", case=False).sum()),
        "n_denuncias": int(df["tipo_ocorrencia"].str.contains("Den", case=False).sum()),
        "n_duplicados_grupos": int(dup_groups),
        "n_duplicados_extras": int(len(dup_df) - dup_groups) if dup_groups else 0,
    }
    stats["diario_total"] = sum(d["count"] for d in stats["diario"])
    return stats


def compare_with_previous(stats: dict[str, Any], previous: dict[str, Any] | None
                          ) -> dict[str, Any] | None:
    if not previous:
        return None

    def delta(cur, prev):
        if prev in (None, 0):
            return {"abs": cur, "pct": None}
        return {"abs": cur - prev, "pct": (cur - prev) / prev * 100.0}

    out: dict[str, Any] = {
        "total": delta(stats["total"], previous.get("total", 0)),
        "previous_total": previous.get("total", 0),
        "previous_periodo": previous.get("periodo_label", ""),
        "familias": [],
        "consorcios": [],
    }
    prev_fam = {item["label"]: item["count"] for item in previous.get("familias", [])}
    for item in stats["familias"]:
        prev = prev_fam.get(item["label"], 0)
        out["familias"].append({
            "label": item["label"], "atual": item["count"], "anterior": prev,
            **delta(item["count"], prev),
        })
    prev_cons = {item["nome"]: item["count"] for item in previous.get("consorcios", [])}
    for item in stats["consorcios"]:
        prev = prev_cons.get(item["nome"], 0)
        out["consorcios"].append({
            "label": item["nome"], "atual": item["count"], "anterior": prev,
            **delta(item["count"], prev),
        })
    return out


# ---------------------------------------------------------------------------
# Periodicidade e recortes
# ---------------------------------------------------------------------------

PERIODICIDADES = ["Mensal", "Diário", "Semanal", "Quinzenal", "Anual"]


def periodicidade_title(periodicidade: str) -> str:
    p = periodicidade if periodicidade in PERIODICIDADES else "Mensal"
    return f"Relatório {p} de Ocorrências"


def _short_range(start: date, end: date) -> str:
    if start == end:
        return start.strftime("%d/%m/%Y")
    if start.year == end.year and start.month == end.month:
        return f"{start.strftime('%d')}–{end.strftime('%d/%m/%Y')}"
    if start.year == end.year:
        return f"{start.strftime('%d/%m')} a {end.strftime('%d/%m/%Y')}"
    return f"{start.strftime('%d/%m/%Y')} a {end.strftime('%d/%m/%Y')}"


def _segment_meta(start: date, end: date, periodicidade: str,
                  key: str, label: str) -> dict[str, Any]:
    return {
        "start": start,
        "end": end,
        "key": key,
        "label": label,
        "count": 0,
        "periodicidade": periodicidade,
        "periodicidade_key": norm_key(periodicidade),
        "titulo_relatorio": periodicidade_title(periodicidade),
        "periodo_label": label,
        "periodo_curto": _short_range(start, end),
    }


def period_segments(df: pd.DataFrame, periodicidade: str,
                    meta: dict[str, Any]) -> list[dict[str, Any]]:
    """Lista os recortes disponíveis para a periodicidade escolhida."""
    if periodicidade not in PERIODICIDADES:
        periodicidade = "Mensal"
    start = meta.get("periodo_inicio") or df["data"].min().date()
    end = meta.get("periodo_fim") or df["data"].max().date()
    day_counts = Counter(df["dia"])
    segments: list[dict[str, Any]] = []

    def add(seg_start: date, seg_end: date, key: str, label: str) -> None:
        count = sum(
            value for day, value in day_counts.items()
            if seg_start <= day <= seg_end
        )
        if count <= 0:
            return
        item = _segment_meta(seg_start, seg_end, periodicidade, key, label)
        item["count"] = int(count)
        segments.append(item)

    if periodicidade == "Diário":
        for day in sorted(day_counts, reverse=True):
            add(day, day, day.isoformat(), format_date(day))

    elif periodicidade == "Semanal":
        cursor = start - timedelta(days=start.weekday())
        while cursor <= end:
            seg_start = max(start, cursor)
            seg_end = min(end, cursor + timedelta(days=6))
            label = f"{format_date(seg_start)} a {format_date(seg_end)}"
            key = f"{seg_start.isoformat()}_{seg_end.isoformat()}"
            add(seg_start, seg_end, key, label)
            cursor += timedelta(days=7)

    elif periodicidade == "Quinzenal":
        cursor = start
        while cursor <= end:
            seg_start = cursor
            seg_end = min(end, cursor + timedelta(days=14))
            label = f"{format_date(seg_start)} a {format_date(seg_end)}"
            key = f"{seg_start.isoformat()}_{seg_end.isoformat()}"
            add(seg_start, seg_end, key, label)
            cursor = seg_end + timedelta(days=1)

    elif periodicidade == "Anual":
        for year in range(start.year, end.year + 1):
            seg_start = max(start, date(year, 1, 1))
            seg_end = min(end, date(year, 12, 31))
            add(seg_start, seg_end, str(year), str(year))

    else:  # Mensal
        cursor = date(start.year, start.month, 1)
        while cursor <= end:
            if cursor.month == 12:
                next_month = date(cursor.year + 1, 1, 1)
            else:
                next_month = date(cursor.year, cursor.month + 1, 1)
            seg_start = max(start, cursor)
            seg_end = min(end, next_month - timedelta(days=1))
            label = f"{MONTHS_PT[seg_start.month]} de {seg_start.year}"
            key = seg_start.strftime("%Y-%m")
            add(seg_start, seg_end, key, label)
            cursor = next_month

    segments.sort(key=lambda item: item["start"], reverse=True)
    return segments


def filter_report_period(report: ReportData, segment: dict[str, Any],
                         periodicidade: str) -> ReportData:
    """Aplica um recorte temporal ao relatório já lido."""
    start = segment["start"]
    end = segment["end"]
    mask = (report.df["data"].dt.date >= start) & (
        report.df["data"].dt.date <= end
    )
    filtered = report.df[mask].copy().reset_index(drop=True)
    if filtered.empty:
        raise ValueError(
            f"Não há registros no recorte selecionado "
            f"({format_date(start)} a {format_date(end)})."
        )
    report.df = filtered
    meta = report.meta
    meta["periodo_inicio"] = start
    meta["periodo_fim"] = end
    meta["periodo_label"] = segment["label"]
    meta["periodo_curto"] = segment["periodo_curto"]
    meta["periodo_chave"] = segment["key"]
    meta["periodo_dias"] = (end - start).days + 1
    meta["periodicidade"] = segment["periodicidade"]
    meta["periodicidade_key"] = segment["periodicidade_key"]
    meta["recorte_key"] = segment["key"]
    meta["recorte_label"] = segment["label"]
    meta["titulo_relatorio"] = segment["titulo_relatorio"]
    meta["total"] = len(filtered)
    meta["total_declarado"] = len(filtered)
    return report


# ---------------------------------------------------------------------------
# Histórico
# ---------------------------------------------------------------------------

def history_path(history_dir: str | Path, meta: dict[str, Any]) -> Path:
    directory = Path(history_dir)
    directory.mkdir(parents=True, exist_ok=True)
    key = meta.get("recorte_key") or meta.get("periodo_chave") \
        or datetime.now().strftime("%Y-%m")
    periodicidade = meta.get("periodicidade_key", "mensal")
    if periodicidade == "mensal":
        return directory / f"sirmo_{key}.json"
    return directory / f"sirmo_{periodicidade}_{key}.json"


def save_history(history_dir: str | Path, stats: dict[str, Any],
                 meta: dict[str, Any], pdf_path: str | None) -> Path:
    path = history_path(history_dir, meta)
    payload = {
        "periodo_inicio": meta["periodo_inicio"].isoformat(),
        "periodo_fim": meta["periodo_fim"].isoformat(),
        "periodo_label": meta.get("periodo_label", ""),
        "periodicidade": meta.get("periodicidade", "Mensal"),
        "periodicidade_key": meta.get("periodicidade_key", "mensal"),
        "recorte_key": meta.get("recorte_key", meta.get("periodo_chave", "")),
        "recorte_label": meta.get("recorte_label", meta.get("periodo_label", "")),
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "origem": Path(meta.get("source_path", "")).name,
        "pdf": pdf_path or "",
        "total": stats["total"],
        "familias": stats["familias"],
        "consorcios": [
            {"nome": item["nome"], "count": item["count"]}
            for item in stats["consorcios"]
        ],
        "municipios": [
            {"municipio": item["municipio"], "count": item["count"]}
            for item in stats["municipios"]
        ],
        "temas": meta.get("temas_resumo", []),
        "criticidade": meta.get("criticidade_resumo", {}),
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_previous(history_dir: str | Path, current_start: date,
                  periodicidade: str = "Mensal"
                  ) -> dict[str, Any] | None:
    directory = Path(history_dir)
    if not directory.exists():
        return None
    target = norm_key(periodicidade)
    candidates: list[tuple[date, dict[str, Any]]] = []
    for file in directory.glob("sirmo_*.json"):
        try:
            payload = json.loads(file.read_text(encoding="utf-8"))
            payload_periodicidade = norm_key(
                payload.get("periodicidade", "Mensal")
            )
            if payload_periodicidade != target:
                continue
            end = date.fromisoformat(payload["periodo_fim"])
            if end < current_start:
                candidates.append((end, payload))
        except Exception:
            continue
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0])
    return candidates[-1][1]
