# -*- coding: utf-8 -*-
"""
SIRMO - geração de textos sintéticos e explicativos do relatório.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Any, Iterable

from sirmo_core import (
    MONTHS_PT,
    ReportData,
    format_date,
    period_label,
)


# ---------------------------------------------------------------------------
# Formatação
# ---------------------------------------------------------------------------

def fmt_int(value: float | int) -> str:
    return f"{int(value):,}".replace(",", ".")


def fmt_pct(value: float, decimals: int = 1) -> str:
    return f"{value:.{decimals}f}".replace(".", ",") + "%"


def fmt_score(value: float) -> str:
    return f"{value:.1f}".replace(".", ",")


def join_pt(items: Iterable[str], last: str = " e ") -> str:
    items = [item for item in items if item]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]}{last}{items[1]}"
    return ", ".join(items[:-1]) + last + items[-1]


def qtd(value: int, singular: str, plural: str | None = None) -> str:
    word = singular if value == 1 else (plural or singular + "s")
    return f"{fmt_int(value)} {word}"


def line_code(line: str) -> str:
    if not line:
        return ""
    for sep in (" – ", " - ", " — "):
        if sep in line:
            return line.split(sep, 1)[0].strip()
    return line.strip()


def delta_text(delta: dict[str, Any] | None) -> str:
    if not delta:
        return "sem base comparável"
    absolute = int(delta.get("abs", 0))
    pct = delta.get("pct")
    sign = "+" if absolute > 0 else ("-" if absolute < 0 else "0")
    if pct is None:
        return f"{sign}{fmt_int(abs(absolute))} (sem base anterior)"
    return f"{sign}{fmt_int(abs(absolute))} ({sign}{fmt_pct(abs(pct))})"


def _pct(part: float, whole: float) -> float:
    return part / whole * 100.0 if whole else 0.0


def _company_list(items: list[tuple[str, int]], limit: int = 3) -> str:
    return join_pt([f"{name} ({fmt_int(count)})" for name, count in items[:limit]])


def _line_list(items: list[tuple[str, int]], limit: int = 3) -> str:
    return join_pt([f"{line_code(name)} ({fmt_int(count)})" for name, count in items[:limit]])


def _time_phrase(times: list[tuple[str, int]]) -> str:
    if not times:
        return ""
    top = [time for time, _ in times[:4]]
    morning = sum(count for time, count in times if 5 <= int(time[:2]) <= 8)
    evening = sum(count for time, count in times if 16 <= int(time[:2]) <= 20)
    if morning >= max(1, evening) * 1.4:
        period = "com concentração no pico da manhã"
    elif evening >= max(1, morning) * 1.4:
        period = "com concentração no fim da tarde e início da noite"
    else:
        period = "distribuídos ao longo do dia"
    return (
        f"Os horários mais citados foram {join_pt(top)}, {period}."
    )


# ---------------------------------------------------------------------------
# Textos
# ---------------------------------------------------------------------------

SINGULAR = {
    "relatos": "relato", "ocorrências": "ocorrência",
    "manifestações": "manifestação", "linhas": "linha",
    "municípios": "município", "registros": "registro",
    "veículos": "veículo", "meses": "mês", "dias": "dia",
    "temas": "tema", "casos": "caso",
}


def _fix_singular(text: str) -> str:
    def repl(match: re.Match) -> str:
        plural = match.group(1).lower()
        return f"1 {SINGULAR.get(plural, plural)}"
    return re.sub(
        r"\b1 (relatos|ocorrências|manifestações|linhas|municípios|"
        r"registros|veículos|meses|dias|temas|casos)\b",
        repl, text, flags=re.IGNORECASE,
    )


def build_narrative(report: ReportData, stats: dict[str, Any],
                    content: dict[str, Any],
                    comparison: dict[str, Any] | None = None) -> dict[str, Any]:
    meta = report.meta
    total = stats["total"]
    quality = stats["qualidade"]
    start = meta["periodo_inicio"]
    end = meta["periodo_fim"]
    period = period_label(start, end)
    periodicidade = meta.get("periodicidade", "Mensal")
    date_range = f"{format_date(start)} a {format_date(end)}"

    tipos_oc = stats["tipos_ocorrencia"]
    den = next((x for x in tipos_oc if "Den" in x["label"]), None)
    sol = next((x for x in tipos_oc if "Solicita" in x["label"]), None)
    meios = stats["meios"]
    oge = next((x for x in meios if "OGE" in x["label"]), meios[0] if meios else None)
    site = next((x for x in meios if "Site" in x["label"]), None)

    familias = stats["familias"]
    fam1 = familias[0] if familias else None
    fam2 = familias[1] if len(familias) > 1 else None
    fam3 = familias[2] if len(familias) > 2 else None

    tipos = stats["tipos_demanda"]
    tipo1 = tipos[0] if tipos else None
    tipo2 = tipos[1] if len(tipos) > 1 else None

    cons = stats["consorcios"]
    cons1 = cons[0] if cons else None
    top3_cons = cons[:3]
    conc = stats["concentracao"]
    lines = stats["linhas"]
    line1 = lines[0] if lines else None
    top5 = lines[:5]
    crit_lines = [line for line in lines if line["count"] >= 5]
    veiculos = stats.get("veiculos", [])
    veic1 = veiculos[0] if veiculos else None
    mun = stats["municipios"]
    mun1 = mun[0] if mun else None
    mun2 = mun[1] if len(mun) > 1 else None
    mun3 = mun[2] if len(mun) > 2 else None

    peak_day = stats.get("pico_dia")
    peak_weekday = stats.get("pico_semana")
    peak_hour = stats.get("pico_hora")
    morning_count = sum(x["count"] for x in stats["horas"] if 5 <= x["hora"] <= 9)
    morning_pct = _pct(morning_count, total)

    temas = content["temas"]
    tema1 = temas[0] if temas else None
    tema2 = temas[1] if len(temas) > 1 else None
    tema3 = temas[2] if len(temas) > 2 else None
    crit = content["criticidade_resumo"]
    bigrams = content["bigrams"][:8]
    casos = content["casos_criticos"]

    top3_cons_text = join_pt([c["curto"] for c in top3_cons])

    # ------------------------------------------------------------------
    # Resumo executivo
    # ------------------------------------------------------------------
    resumo = []
    p1 = (
        f"No período de {date_range} ({period}), o Sistema de Atendimento ao "
        f"Usuário do Transporte Metropolitano (SATU-DER/MG) registrou "
        f"{qtd(total, 'manifestação', 'manifestações')}, o que corresponde a uma "
        f"média de {fmt_score(stats['media_dia'])} registros por dia. "
    )
    if den:
        p1 += (
            f"Do total, {fmt_int(den['count'])} ({fmt_pct(den['pct'])}) são "
            f"denúncias ou reclamações e "
        )
    if sol:
        p1 += (
            f"{fmt_int(sol['count'])} ({fmt_pct(sol['pct'])}) são solicitações "
            f"de serviços. "
        )
    if oge:
        p1 += (
            f"O canal Ouvidoria-Geral do Estado (OGE) concentrou "
            f"{fmt_pct(oge['pct'])} dos ingressos"
            + (f", enquanto o site respondeu por {fmt_pct(site['pct'])}." if site else ".")
        )
    resumo.append(p1)

    if fam1:
        p2 = (
            f"Na tipologia de demanda, {fam1['label']} lidera com "
            f"{fmt_int(fam1['count'])} relatos ({fmt_pct(fam1['pct'])}), seguida de "
            f"{fam2['label']} ({fmt_int(fam2['count'])}; {fmt_pct(fam2['pct'])})"
            if fam2 else
            f"Na tipologia de demanda, {fam1['label']} lidera com "
            f"{fmt_int(fam1['count'])} relatos ({fmt_pct(fam1['pct'])})"
        )
        if fam3:
            p2 += (
                f" e de {fam3['label']} ({fmt_int(fam3['count'])}; "
                f"{fmt_pct(fam3['pct'])}). "
            )
        else:
            p2 += ". "
        if tipo1:
            p2 += (
                f"No detalhamento, o tipo mais frequente é "
                f"“{tipo1['label']}” ({fmt_int(tipo1['count'])}; "
                f"{fmt_pct(tipo1['pct'])})"
            )
            if tipo2:
                p2 += (
                    f", seguido de “{tipo2['label']}” ({fmt_int(tipo2['count'])}; "
                    f"{fmt_pct(tipo2['pct'])})."
                )
            else:
                p2 += "."
        p2 += (
            " A soma dos percentuais por tipo pode ultrapassar 100%, pois um "
            "mesmo relato admite mais de uma classificação."
        )
        resumo.append(p2)

    if cons1 and line1:
        p3 = (
            f"A operação apresenta concentração relevante: {top3_cons_text} "
            f"respondem por {fmt_pct(conc['top3_consorcios_pct'])} das "
            f"manifestações. O consórcio {cons1['curto']} lidera com "
            f"{fmt_int(cons1['count'])} registros ({fmt_pct(cons1['pct'])}). "
            f"A linha {line1['linha']} é a mais citada, com "
            f"{fmt_int(line1['count'])} ocorrências ({fmt_pct(line1['pct'])}), e "
            f"as cinco linhas mais recorrentes somam "
            f"{fmt_pct(conc['top5_linhas_pct'])} do total."
        )
        if veic1 and veic1["count"] >= 2:
            p3 += (
                f" Entre os veículos identificados, a placa {veic1['placa']} "
                f"aparece em {fmt_int(veic1['count'])} relatos, associada "
                f"principalmente à linha {veic1['linha']}."
            )
        resumo.append(p3)

    if tema1:
        p4 = (
            f"A análise de conteúdo das informações complementares identificou "
            f"{tema1['label']} em {fmt_int(tema1['count'])} relatos "
            f"({fmt_pct(tema1['pct'])}), seguido de {tema2['label']} "
            f"({fmt_int(tema2['count'])}; {fmt_pct(tema2['pct'])})"
            if tema2 else
            f"A análise de conteúdo identificou {tema1['label']} em "
            f"{fmt_int(tema1['count'])} relatos ({fmt_pct(tema1['pct'])})"
        )
        if tema3:
            p4 += (
                f" e de {tema3['label']} ({fmt_int(tema3['count'])}; "
                f"{fmt_pct(tema3['pct'])})."
            )
        else:
            p4 += "."
        p4 += (
            f" O índice de criticidade médio ficou em {fmt_score(crit['media'])}/100, "
            f"com {fmt_int(crit['alta'])} relatos "
            f"({fmt_pct(crit['alta_pct'])}) na faixa alta."
        )
        resumo.append(p4)

    p5 = (
        "Em síntese, o período é marcado pela prevalência de falhas de "
        "pontualidade e oferta de viagens, combinadas com problemas de "
        "conservação, superlotação e episódios pontuais de segurança. "
        "A concentração em poucos consórcios e linhas permite direcionar a "
        "fiscalização para alvos objetivos, com base em evidências "
        "quantitativas e qualitativas."
    )
    resumo.append(p5)

    # ------------------------------------------------------------------
    # Principais achados
    # ------------------------------------------------------------------
    achados = []
    if line1:
        achados.append(
            f"A linha {line1['linha']} concentra {fmt_int(line1['count'])} "
            f"ocorrências ({fmt_pct(line1['pct'])}), o maior volume individual "
            f"do período."
        )
    if cons1:
        achados.append(
            f"O consórcio {cons1['curto']} responde por "
            f"{fmt_pct(cons1['pct'])} das manifestações; os três maiores "
            f"consórcios somam {fmt_pct(conc['top3_consorcios_pct'])}."
        )
    if veic1 and veic1["count"] >= 2:
        achados.append(
            f"O veículo de placa {veic1['placa']} aparece em "
            f"{fmt_int(veic1['count'])} relatos, associado à linha "
            f"{veic1['linha']}."
        )
    if fam1:
        achados.append(
            f"{fam1['label']} é a principal família de demanda, com "
            f"{fmt_int(fam1['count'])} relatos ({fmt_pct(fam1['pct'])})."
        )
    if tema1:
        achados.append(
            f"Na análise de conteúdo, {tema1['label']} aparece em "
            f"{fmt_pct(tema1['pct'])} dos relatos, com criticidade média de "
            f"{fmt_score(tema1['criticidade_media'])}/100."
        )
    achados.append(
        f"{fmt_int(crit['alta'])} manifestações ({fmt_pct(crit['alta_pct'])}) "
        f"foram classificadas como de alta criticidade, envolvendo "
        f"segurança, público prioritário, agressão ou risco à vida."
    )
    if peak_day:
        achados.append(
            f"O pico de registros ocorreu em {format_date(peak_day['data'])}, "
            f"com {fmt_int(peak_day['count'])} manifestações; a "
            f"{peak_weekday['nome'].lower()} foi o dia da semana mais "
            f"frequente ({fmt_pct(peak_weekday['pct'])})."
        )
    if mun1:
        achados.append(
            f"Belo Horizonte" if mun1["municipio"] == "Belo Horizonte" else mun1["municipio"]
        )
        achados[-1] += (
            f" lidera entre os {quality['n_municipios']} municípios, com "
            f"{fmt_int(mun1['count'])} ocorrências ({fmt_pct(mun1['pct'])})."
        )
    if tema2 and len(achados) < 7:
        achados.append(
            f"Em segundo lugar na análise qualitativa, {tema2['label']} "
            f"aparece em {fmt_pct(tema2['pct'])} dos relatos."
        )
    achados = achados[:7]

    # ------------------------------------------------------------------
    # Leituras dos gráficos
    # ------------------------------------------------------------------
    leituras: dict[str, str] = {}
    if den and sol:
        leituras["tipo_ocorrencia"] = (
            f"O relatório é predominantemente reativo: {fmt_pct(den['pct'])} "
            f"dos registros são denúncias ou reclamações, contra "
            f"{fmt_pct(sol['pct'])} de solicitações de serviços. Isso indica "
            f"que a base é adequada para a leitura de problemas percebidos, "
            f"mas não esgota a demanda por melhorias de oferta."
        )
    if oge and site:
        leituras["meio"] = (
            f"A OGE é a porta de entrada quase exclusiva ({fmt_pct(oge['pct'])}), "
            f"enquanto o site responde por {fmt_pct(site['pct'])}. A "
            f"concentração em um único canal reforça a importância de "
            f"qualificar a triagem na origem e de manter o site como canal "
            f"complementar de monitoramento."
        )
    if fam1 and fam2:
        leituras["familias"] = (
            f"{fam1['label']} responde por {fmt_pct(fam1['pct'])} das "
            f"manifestações e {fam2['label']} por {fmt_pct(fam2['pct'])}. "
            f"Como um relato pode receber mais de um tipo de demanda, os "
            f"percentuais não são mutuamente exclusivos e devem ser lidos como "
            f"intensidade temática."
        )
    if tipo1:
        leituras["tipos_demanda"] = (
            f"O detalhamento confirma a centralidade de “{tipo1['label']}” "
            f"({fmt_pct(tipo1['pct'])}). Tipos com baixa frequência isolada "
            f"podem ganhar relevância quando associados a temas de maior "
            f"gravidade, como segurança e acessibilidade."
        )
    if peak_day:
        leituras["diario"] = (
            f"A série diária tem média de {fmt_score(stats['media_dia'])} "
            f"registros e pico em {format_date(peak_day['data'])} "
            f"({fmt_int(peak_day['count'])}). Há {stats['dias_com_registro']} "
            f"dias com registro no período; a ausência de registros em "
            f"determinados dias reflete a rotina de inclusão no SATU e não "
            f"necessariamente a inexistência de falhas."
        )
    if peak_weekday:
        leituras["semana"] = (
            f"{peak_weekday['nome']} concentra {fmt_pct(peak_weekday['pct'])} "
            f"dos registros. A leitura por dia da semana deve ser interpretada "
            f"com cautela, pois se refere à data de inclusão da manifestação, "
            f"e não necessariamente à data da ocorrência."
        )
    if stats.get("mensal"):
        peak_month = stats.get("pico_mes")
        leituras["mensal"] = (
            f"A distribuição mensal mostra {qtd(len(stats['mensal']), 'mês', 'meses')} "
            f"com registro. O maior volume ocorre em "
            f"{peak_month['label']} ({fmt_int(peak_month['count'])}; "
            f"{fmt_pct(peak_month['pct'])})."
            if peak_month else
            "Não há meses suficientes para a leitura mensal."
        )
    if peak_hour:
        leituras["horas"] = (
            f"O maior volume de inclusões ocorre às {peak_hour['hora']:02d}h "
            f"({fmt_pct(peak_hour['pct'])}). O período da manhã, entre 5h e 9h, "
            f"concentra {fmt_pct(morning_pct)} dos registros, coerente com a "
            f"maior percepção de falhas no horário de pico."
        )
    if cons1:
        high_cons = max(
            (c for c in cons if c["criticidade_media"] is not None),
            key=lambda c: c["criticidade_media"], default=None,
        )
        leituras["consorcios"] = (
            f"{cons1['curto']} lidera em volume ({fmt_pct(cons1['pct'])}), "
            f"seguido por {join_pt([c['curto'] for c in cons[1:3]])}. "
            + (
                f"Em criticidade média, {high_cons['curto']} apresenta o maior "
                f"índice ({fmt_score(high_cons['criticidade_media'])}/100). "
                if high_cons else ""
            )
            + f"Os três primeiros concentram {fmt_pct(conc['top3_consorcios_pct'])} "
            f"do total, o que orienta a priorização da fiscalização."
        )
    if line1:
        leituras["linhas"] = (
            f"A linha {line1['linha']} é o principal ponto de atenção "
            f"({fmt_int(line1['count'])}; {fmt_pct(line1['pct'])}). As cinco "
            f"linhas mais citadas somam {fmt_pct(conc['top5_linhas_pct'])} do "
            f"total, e {qtd(len(crit_lines), 'linha', 'linhas')} atingem cinco "
            f"ou mais ocorrências no período."
        )
    if veiculos:
        top_veic = veiculos[:3]
        veic_text = join_pt([
            f"{item['placa']} ({fmt_int(item['count'])})"
            for item in top_veic
        ])
        leituras["veiculos"] = (
            f"Foram identificados "
            f"{qtd(stats.get('n_veiculos', 0), 'veículo', 'veículos')} em "
            f"{fmt_pct(stats.get('veiculos_pct_total', 0))} dos relatos. "
            f"Os mais recorrentes são {veic_text}. "
            f"A recorrência por placa é um indício operacional relevante, mas "
            f"depende da qualidade do preenchimento e da conferência de "
            f"mudanças de veículo na mesma linha."
        )
    if mun1:
        leituras["municipios"] = (
            f"{mun1['municipio']} lidera com {fmt_pct(mun1['pct'])} dos "
            f"registros, seguido de {join_pt([m['municipio'] for m in mun[1:3]])}. "
            f"A distribuição alcança {quality['n_municipios']} municípios, "
            f"o que recomenda leitura territorial combinada com a origem das "
            f"linhas."
        )
    if tema1:
        if tema2:
            relation = (
                f", seguido de {tema2['label']} ({fmt_pct(tema2['pct'])})"
                + (f" e de {tema3['label']} ({fmt_pct(tema3['pct'])})."
                   if tema3 else ".")
            )
        else:
            relation = "."
        leituras["temas"] = (
            f"{tema1['label']} é o tema mais presente "
            f"({fmt_pct(tema1['pct'])}){relation} "
            f"Ao todo, {fmt_pct(_pct(content['com_tema'], total))} dos relatos "
            f"foram enquadrados em pelo menos um tema, com média de "
            f"{fmt_score(content['media_temas_por_relato'])} temas por relato."
        )
    leituras["criticidade"] = (
        f"A distribuição por criticidade resulta em {fmt_pct(crit['alta_pct'])} "
        f"de casos altos, {fmt_pct(crit['media_pct'])} médios e "
        f"{fmt_pct(crit['baixa_pct'])} baixos. O índice é uma triagem "
        f"automatizada: deve orientar a priorização, mas não substitui a "
        f"apuração individual de cada manifestação."
    )
    if bigrams:
        top_terms = [term["label"] for term in bigrams[:5]]
        leituras["keywords"] = (
            f"As expressões mais recorrentes — {join_pt(top_terms)} — "
            f"confirmam a centralidade de horários, itinerários, condições do "
            f"veículo e atendimento no ponto. A frequência é calculada por "
            f"documento, evitando que um único relato muito longo distorça o "
            f"resultado."
        )

    # ------------------------------------------------------------------
    # Síntese por tema
    # ------------------------------------------------------------------
    tema_paragrafos: dict[str, str] = {}
    for tema in temas:
        parts = [
            f"{tema['label']} foi identificado em "
            f"{fmt_int(tema['count'])} manifestações ({fmt_pct(tema['pct'])}), "
            f"com criticidade média de {fmt_score(tema['criticidade_media'])}/100 "
            f"e {fmt_pct(tema['alta_pct'])} dos relatos na faixa alta."
        ]
        if tema.get("insight"):
            parts.append(tema["insight"])
        if tema["top_consorcios"]:
            parts.append(
                f"Os consórcios mais associados são "
                f"{_company_list(tema['top_consorcios'])}."
            )
        if tema["top_linhas"]:
            parts.append(
                f"As linhas com maior recorrência são "
                f"{_line_list(tema['top_linhas'])}."
            )
        if tema["top_horarios"]:
            parts.append(_time_phrase(tema["top_horarios"]))
        if tema["keywords"]:
            terms = [term for term, _ in tema["keywords"][:4]]
            parts.append(
                f"Entre as expressões mais frequentes estão "
                f"{join_pt(terms)}."
            )
        tema_paragrafos[tema["key"]] = " ".join(parts)

    # ------------------------------------------------------------------
    # Perfil por consórcio
    # ------------------------------------------------------------------
    recomendacao_tema = {
        "Pontualidade e oferta de viagens":
            "Recomenda-se auditoria da escala e da oferta programada, com "
            "confronto entre viagens previstas e realizadas e verificação dos "
            "horários citados.",
        "Conservação e conforto":
            "Recomenda-se vistoria da frota e comprovação do plano de "
            "manutenção preventiva dos veículos utilizados.",
        "Segurança e conduta":
            "Recomenda-se apuração prioritária dos episódios de segurança e "
            "encaminhamento dos indícios ao SINTRAM.",
        "Atendimento no ponto e recusa":
            "Recomenda-se verificação de imagens, telemetria e escalas para "
            "apurar queima de parada e recusa de embarque.",
        "Conduta e relacionamento":
            "Recomenda-se apuração individualizada da conduta do agente "
            "identificado e reforço de treinamento.",
        "Cobrança e bilhetagem":
            "Recomenda-se conferência dos registros eletrônicos de bilhetagem "
            "e da política de cobrança.",
        "Itinerário e informação":
            "Recomenda-se conferência do itinerário autorizado e da "
            "identificação visual dos veículos.",
    }
    empresas = []
    for empresa in cons:
        texto = (
            f"{empresa['nome']}: {fmt_int(empresa['count'])} manifestações "
            f"({fmt_pct(empresa['pct'])}), distribuídas em "
            f"{qtd(empresa['linhas'], 'linha', 'linhas')} e "
            f"{qtd(empresa['municipios'], 'município', 'municípios')}. "
        )
        if empresa.get("top_tema"):
            texto += (
                f"O tema mais frequente foi “{empresa['top_tema']}” "
                f"({fmt_int(empresa['top_tema_n'])} menções). "
            )
        texto += (
            f"A família de demanda predominante foi “{empresa['top_familia']}” "
            f"({fmt_int(empresa['top_familia_n'])} relatos) e a linha de maior "
            f"incidência foi {empresa['top_linha']} "
            f"({fmt_int(empresa['top_linha_n'])}). "
        )
        if empresa["criticidade_media"] is not None:
            texto += (
                f"A criticidade média foi "
                f"{fmt_score(empresa['criticidade_media'])}/100, com "
                f"{fmt_pct(empresa['alta_pct'])} dos relatos na faixa alta. "
            )
        texto += recomendacao_tema.get(
            empresa["top_familia"],
            "Recomenda-se acompanhamento periódico e verificação das causas "
            "recorrentes.",
        )
        empresas.append({"nome": empresa["nome"], "texto": texto})

    # ------------------------------------------------------------------
    # Conclusões e recomendações
    # ------------------------------------------------------------------
    conclusao = []
    if fam1:
        if periodicidade == "Mensal":
            recorte = f"O mês de {period.lower()}"
        else:
            recorte = f"O recorte {periodicidade.lower()} de {period}"
        conclusao.append(
            f"{recorte} encerra com {fmt_int(total)} manifestações e um perfil "
            f"dominado por {fam1['label'].lower()} ({fmt_pct(fam1['pct'])}). "
            f"O problema não é difuso: ele se concentra em poucos consórcios e "
            f"linhas, o que favorece uma atuação de fiscalização cirúrgica."
        )
    if cons1 and line1:
        conclusao.append(
            f"A concentração de {fmt_pct(conc['top3_consorcios_pct'])} nos três "
            f"maiores consórcios e de {fmt_pct(conc['top5_linhas_pct'])} nas "
            f"cinco linhas mais citadas indica que a maior parte do esforço de "
            f"verificação pode ser direcionada a um conjunto reduzido de "
            f"operações. A linha {line1['linha']} e o consórcio "
            f"{cons1['curto']} devem ser os primeiros alvos."
        )
    if tema1:
        conclusao.append(
            f"Do ponto de vista qualitativo, os relatos descrevem falhas "
            f"repetidas de horário, conservação e atendimento, com "
            f"{fmt_pct(crit['alta_pct'])} dos casos em alta criticidade. "
            f"A recorrência narrada pelos usuários é o principal indicativo de "
            f"que as medidas corretivas não estão sendo suficientes."
        )
    conclusao.append(
        "A leitura conjunta dos dados quantitativos e da análise de conteúdo "
        "fornece subsídio objetivo para notificação, apuração e eventual "
        "encaminhamento ao SINTRAM. O relatório deve ser compreendido como "
        "instrumento de triagem e priorização, e não como conclusão de "
        "responsabilidade sobre cada caso."
    )

    recomendacoes = []
    pontualidade = next((t for t in temas if t["key"] == "pontualidade"), None)
    seguranca = next((t for t in temas if t["key"] == "seguranca"), None)
    conservacao = next((t for t in temas if t["key"] == "conservacao"), None)
    acessibilidade = next((t for t in temas if t["key"] == "acessibilidade"), None)

    if pontualidade and pontualidade["top_linhas"]:
        recomendacoes.append({
            "titulo": "Fiscalização prioritária de pontualidade e oferta",
            "texto": (
                f"Direcionar verificação de escala, viagens programadas e "
                f"telemetria para as linhas "
                f"{_line_list(pontualidade['top_linhas'], 4)}, envolvendo "
                f"principalmente {_company_list(pontualidade['top_consorcios'])}. "
                f"Os horários mais citados são "
                f"{join_pt([t for t, _ in pontualidade['top_horarios'][:4]])}."
            ),
        })
    if veiculos:
        veic_top = veiculos[:5]
        veic_focus = join_pt([
            f"{item['placa']} ({fmt_int(item['count'])})"
            for item in veic_top
        ])
        recomendacoes.append({
            "titulo": "Fiscalização de veículos recorrentes",
            "texto": (
                f"Priorizar a verificação dos veículos {veic_focus}, "
                f"confrontando placa, linha, escala e horários de operação. "
                f"Para os casos de conservação e segurança, solicitar "
                f"manutenção, telemetria e demais evidências operacionais."
            ),
        })
    if cons1:
        recomendacoes.append({
            "titulo": "Notificação e plano de ação por consórcio",
            "texto": (
                f"Notificar {cons1['nome']} e os demais consórcios com maior "
                f"volume para apresentação de plano de ação com metas de "
                f"cumprimento de horário, conservação e atendimento no ponto, "
                f"acompanhado de evidências operacionais."
            ),
        })
    if seguranca:
        recomendacoes.append({
            "titulo": "Apuração de segurança e conduta",
            "texto": (
                f"Há {fmt_int(seguranca['count'])} relatos de segurança e "
                f"imprudência ({fmt_pct(seguranca['pct'])}), dos quais "
                f"{fmt_pct(seguranca['alta_pct'])} estão na faixa alta. "
                f"Priorizar a apuração dos casos que envolvem velocidade, uso "
                f"de celular, porta aberta e risco de acidente, com "
                f"encaminhamento ao SINTRAM quando cabível."
            ),
        })
    if conservacao or acessibilidade:
        partes = []
        if conservacao:
            partes.append(
                f"conservação e conforto ({fmt_int(conservacao['count'])} relatos; "
                f"linhas {_line_list(conservacao['top_linhas'], 3)})"
            )
        if acessibilidade:
            partes.append(
                f"acessibilidade e público prioritário "
                f"({fmt_int(acessibilidade['count'])} relatos; "
                f"{fmt_pct(acessibilidade['alta_pct'])} em alta criticidade)"
            )
        recomendacoes.append({
            "titulo": "Vistoria de frota, conforto e acessibilidade",
            "texto": (
                "Programar vistoria dirigida para os relatos de "
                + " e ".join(partes)
                + ", com verificação de itens de segurança, limpeza, "
                "climatização e equipamentos de acessibilidade."
            ),
        })
    if crit_lines:
        recomendacoes.append({
            "titulo": "Monitoramento de reincidência",
            "texto": (
                f"Manter acompanhamento específico das "
                f"{qtd(len(crit_lines), 'linha', 'linhas')} com cinco ou mais "
                f"ocorrências, com destaque para "
                f"{_line_list([(l['linha'], l['count']) for l in crit_lines[:5]], 5)}. "
                f"A reincidência deve ser tratada como indicador de efetividade "
                f"das medidas adotadas."
            ),
        })
    recomendacoes.append({
        "titulo": "Dossiê para o SINTRAM",
        "texto": (
            "Encaminhar este relatório, com o anexo de ocorrências e os "
            "trechos representativos, como dossiê de fiscalização. "
            "A organização por consórcio, linha e tema permite individualizar "
            "os procedimentos e comprovar a materialidade dos relatos."
        ),
    })
    recomendacoes.append({
        "titulo": "Rotina de monitoramento",
        "texto": (
            "Repetir a geração no mesmo formato e na periodicidade escolhida. "
            "O SIRMO registra "
            "um histórico local e, a partir do segundo ciclo, apresenta "
            "automaticamente a variação em relação ao período anterior."
        ),
    })

    # ------------------------------------------------------------------
    # Metodologia e limitações
    # ------------------------------------------------------------------
    metodologia = [
        (
            f"A base de origem é o relatório “Relatório de Ocorrências por "
            f"Linha e Informações Complementares”, extraído do SATU, com "
            f"{fmt_int(total)} registros no período de {date_range}. O arquivo "
            f"contém as colunas de número da ocorrência, data de inclusão, "
            f"solicitante, linha, placa/prefixo, consórcio/empresa, tipo de "
            f"demanda, informações complementares, tipo de ocorrência, "
            f"município, meio de entrada e assunto."
        ),
        (
            "Os dados passaram por limpeza de espaços e caracteres especiais, "
            "padronização de municípios e consórcios e conversão de datas. A "
            "coluna “Tipo de Demanda” é multivalorada: quando contém mais de "
            "um tipo, cada um é contabilizado separadamente. Por isso, a soma "
            "dos percentuais por tipo e por família pode superar 100%."
        ),
        (
            f"A análise de conteúdo utiliza 12 temas definidos por expressões "
            f"lexicais, com busca insensível a acentos e maiúsculas. "
            f"{fmt_int(content['com_tema'])} relatos "
            f"({fmt_pct(_pct(content['com_tema'], total))}) foram enquadrados "
            f"em pelo menos um tema, com média de "
            f"{fmt_score(content['media_temas_por_relato'])} temas por relato. "
            "As palavras e expressões são contadas por documento, e não por "
            "ocorrência bruta, para reduzir o efeito de textos muito longos."
        ),
        (
            "O índice de criticidade parte de 25 pontos e acrescenta pesos "
            "para risco à segurança, público prioritário, agressão, "
            "insatisfação intensa, reincidência, urgência e impacto social, "
            "com limite de 100. As faixas são: baixa (até 44), média (45 a 69) "
            "e alta (70 a 100). Trata-se de um instrumento de triagem, não de "
            "um juízo de valor sobre cada caso."
        ),
        (
            "Os trechos reproduzidos foram selecionados entre os relatos de "
            "maior criticidade de cada tema, com limite de extensão e "
            "anonimização de dados pessoais (nomes, telefones, e-mails, CPF e "
            "CNPJ). A íntegra das descrições permanece disponível no arquivo "
            "de origem e na versão completa deste relatório."
        ),
        (
            f"Qualidade da base: {fmt_int(quality['com_veiculo'])} registros "
            f"({fmt_pct(_pct(quality['com_veiculo'], total))}) trazem placa ou "
            f"prefixo do veículo, correspondendo a "
            f"{qtd(quality.get('n_veiculos', 0), 'veículo distinto', 'veículos distintos')}; "
            f"{qtd(quality['sem_info'], 'registro', 'registros')} "
            f"sem informação complementar; foram identificados "
            f"{fmt_int(quality['n_duplicados_grupos'])} grupos de relatos "
            f"semelhantes ({fmt_int(quality['n_duplicados_extras'])} registros "
            f"excedentes), mantidos na contagem por se tratarem de "
            f"manifestações distintas."
        ),
    ]

    limitacoes = [
        (
            "A base é autodeclaratória e depende da qualidade do preenchimento "
            "no SATU. Datas, horários e locais nem sempre estão completos ou "
            "corretos, e o município informado pode diferir do local efetivo "
            "da ocorrência."
        ),
        (
            "A classificação temática é lexical e pode não captar ironia, "
            "contexto ou relatos muito curtos. Ela deve ser lida como triagem "
            "e complementada pela análise humana dos casos prioritários."
        ),
        (
            "A placa/prefixo do veículo pode estar ausente, incompleta ou "
            "digitada de forma divergente. O ranking de veículos considera "
            "apenas os registros identificados e deve ser conferido com a "
            "escala e a telemetria antes de qualquer conclusão."
        ),
        (
            "A hora de inclusão no SATU não é necessariamente a hora da "
            "ocorrência. A leitura por dia da semana e por hora deve ser "
            "interpretada como padrão de registro, e não como cronologia exata "
            "dos fatos."
        ),
        (
            "Os percentuais de tipo de demanda e de temas não são mutuamente "
            "exclusivos. A soma pode ultrapassar 100% e não representa uma "
            "partição do total."
        ),
        (
            "O relatório não estabelece nexo causal nem conclui pela "
            "responsabilidade das empresas. Ele organiza indícios e "
            "indicadores para orientar a apuração e a fiscalização."
        ),
    ]

    # ------------------------------------------------------------------
    # Comparativo
    # ------------------------------------------------------------------
    comparativo: list[str] = []
    if comparison:
        comparativo.append(
            f"Em relação a {comparison.get('previous_periodo', 'período anterior')}, "
            f"o total de manifestações variou em {delta_text(comparison['total'])} "
            f"({fmt_int(comparison['previous_total'])} no período anterior)."
        )
        fams = sorted(comparison["familias"], key=lambda x: (-abs(x["abs"]), x["label"]))
        altas = [x for x in fams if x["abs"] > 0][:3]
        quedas = [x for x in fams if x["abs"] < 0][:3]
        if altas:
            comparativo.append(
                "As maiores elevações ocorreram em "
                + join_pt([f"{x['label']} ({delta_text(x)})" for x in altas])
                + "."
            )
        if quedas:
            comparativo.append(
                "As maiores reduções ocorreram em "
                + join_pt([f"{x['label']} ({delta_text(x)})" for x in quedas])
                + "."
            )
    else:
        comparativo.append(
            "Este é o primeiro ciclo registrado no histórico local do SIRMO, "
            "não havendo base anterior para comparação automática. A partir da "
            "próxima geração, o sistema confrontará o total, as famílias de "
            "demanda e os consórcios com o relatório imediatamente anterior."
        )

    criticidade_legenda = [
        ("Baixa (até 44)", "Relato descritivo, sem agravantes explícitos."),
        ("Média (45 a 69)", "Combina falha operacional com recorrência, "
                            "urgência ou impacto social."),
        ("Alta (70 a 100)", "Envolve segurança, público prioritário, "
                            "agressão ou risco à vida."),
    ]

    resumo[:] = [_fix_singular(item) for item in resumo]
    achados[:] = [_fix_singular(item) for item in achados]
    conclusao[:] = [_fix_singular(item) for item in conclusao]
    metodologia[:] = [_fix_singular(item) for item in metodologia]
    limitacoes[:] = [_fix_singular(item) for item in limitacoes]
    comparativo[:] = [_fix_singular(item) for item in comparativo]
    leituras = {key: _fix_singular(value) for key, value in leituras.items()}
    tema_paragrafos = {
        key: _fix_singular(value) for key, value in tema_paragrafos.items()
    }
    for item in empresas:
        item["texto"] = _fix_singular(item["texto"])
    for item in recomendacoes:
        item["texto"] = _fix_singular(item["texto"])

    return {
        "resumo": resumo,
        "achados": achados,
        "leituras": leituras,
        "temas": tema_paragrafos,
        "empresas": empresas,
        "conclusao": conclusao,
        "recomendacoes": recomendacoes,
        "metodologia": metodologia,
        "limitacoes": limitacoes,
        "comparativo": comparativo,
        "criticidade_legenda": criticidade_legenda,
        "casos_criticos": casos,
    }
