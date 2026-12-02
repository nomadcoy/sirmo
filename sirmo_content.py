# -*- coding: utf-8 -*-
"""
SIRMO - análise de conteúdo das informações complementares.
Categorização lexical, índice de criticidade, termos recorrentes
e seleção de trechos representativos.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from sirmo_core import (
    clean_cell,
    format_date,
    norm_key,
    strip_accents,
)


# ---------------------------------------------------------------------------
# Temas de análise de conteúdo
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Theme:
    key: str
    label: str
    description: str
    patterns: tuple[str, ...]
    insight: str = ""

    def compiled(self) -> list[re.Pattern]:
        return [re.compile(p, re.IGNORECASE) for p in self.patterns]


THEMES: tuple[Theme, ...] = (
    Theme(
        "pontualidade",
        "Pontualidade e omissão de viagens",
        "Atrasos, viagens suprimidas, intervalos excessivos e descumprimento "
        "do quadro de horários.",
        (
            r"\bnao passou\b", r"\bnao passaram\b", r"\bnao passa\b",
            r"\bnao passava\b", r"\bdeixou de passar\b", r"\bmatou (?:o )?horario\b",
            r"\bmatando (?:o )?horario\b", r"\bomissao de viagem\b",
            r"\bviagem suprimida\b", r"\bhorario previsto\b",
            r"\bhorario de saida\b", r"\bhorario de partida\b",
            r"\bquadro de horario\b", r"\bdescumpr\w* horario\b",
            r"\batras", r"\bdemora", r"\bespera\b", r"\besperando\b",
            r"\besperei\b", r"\bintervalo\b", r"\bfrequencia\b",
            r"\bfrequente\b", r"\brecorrente\b", r"\bconstantemente\b",
            r"\btodos os dias\b", r"\btodas as semanas\b", r"\bnao cumpriu\b",
            r"\bfora do horario\b", r"\bhorario\b.{0,30}\bnao\b",
        ),
        "A recorrência de horários não cumpridos indica falha na escala e na "
        "oferta de viagens, com impacto direto na pontualidade do usuário.",
    ),
    Theme(
        "superlotacao",
        "Superlotação e capacidade",
        "Veículos lotados, passageiros em pé, impossibilidade de embarque e "
        "excesso de demanda.",
        (
            r"\blotad", r"\bsuperlot", r"\bcheio\b", r"\bcheios\b",
            r"\bsem lugar\b", r"\bnao cabe\b", r"\bapertad", r"\bexcesso de passageir",
            r"\bnao conseguiu embarcar\b", r"\bviagem cheia\b",
        ),
        "A lotação relatada sinaliza insuficiência de oferta nos horários de "
        "pico e risco de negação de embarque.",
    ),
    Theme(
        "conservacao",
        "Conservação, limpeza e conforto",
        "Veículos sucateados, peças com defeito, sujeira, falta de manutenção "
        "e más condições de conservação.",
        (
            r"\bsucatead", r"\bconservacao\b", r"\bdefeito\b", r"\bquebrad",
            r"\bmanutencao\b", r"\bhigiene\b", r"\bsujeira\b", r"\bsujo\b",
            r"\bsuja\b", r"\blimpeza\b", r"\bburaco\b", r"\bpneu\b",
            r"\bestragad", r"\bmau estado\b", r"\bpessimo estado\b",
            r"\bferrugem\b", r"\bvazamento\b", r"\bpoltrona\b", r"\bestofad",
            r"\bjanela\b", r"\bvidro\b", r"\bveiculo velho\b", r"\binsalubre\b",
        ),
        "Os relatos de conservação apontam risco à segurança e à dignidade do "
        "usuário, exigindo verificação da frota efetivamente em operação.",
    ),
    Theme(
        "climatizacao",
        "Climatização e ar-condicionado",
        "Ar-condicionado desligado ou com defeito, calor e falta de ventilação.",
        (
            r"\bar condicionado\b", r"\bclimatiza", r"\bventila", r"\bcalor\b",
            r"\babafad", r"\bquente\b", r"\bsem ar\b", r"\bar desligado\b",
        ),
        "A falha de climatização agrava o desconforto e pode configurar "
        "descumprimento das condições de conforto previstas.",
    ),
    Theme(
        "recusa",
        "Recusa, queima de parada e atendimento no ponto",
        "Veículo que não para, passa direto, recusa embarque, deixa de aguardar "
        "desembarque ou desrespeita o ponto.",
        (
            r"\brecus", r"\bnao parou\b", r"\bnao para\b", r"\bpassou direto\b",
            r"\bqueima de parada\b", r"\bqueimou a parada\b", r"\bdeixou de parar\b",
            r"\bnao embarc", r"\bdeixou passageir", r"\bnao respeitou o ponto\b",
            r"\bnao aguard", r"\bnao abriu a porta\b", r"\bnao deixou\b",
            r"\bfechou a porta\b", r"\bnao sinalizou\b",
        ),
        "A queima de parada e a recusa de embarque são condutas operacionais "
        "de alta gravidade e de fácil comprovação por meio da telemetria.",
    ),
    Theme(
        "conduta",
        "Conduta do operador e relacionamento",
        "Tratamento grosseiro, desrespeito, humilhação, discriminação e mau "
        "atendimento por parte de motoristas ou cobradores.",
        (
            r"\bgrosseir", r"\bmal educad", r"\beducacao\b", r"\bdesrespeit",
            r"\bhumilh", r"\bxingou\b", r"\bgritou\b", r"\bignorou\b",
            r"\bpreconceit", r"\bdiscrimin", r"\bagress", r"\bmau atendimento\b",
            r"\batendimento ruim\b", r"\btratamento\b",
            r"\bmotorista\b.{0,40}\b(?:gross|mal|desrespeit|ignorou|xingou|gritou)\b",
            r"\bcobrador\b.{0,40}\b(?:gross|mal|desrespeit|ignorou|xingou|gritou)\b",
        ),
        "Os relatos de conduta atingem a dimensão relacional do serviço e "
        "demandam apuração individualizada com identificação do agente.",
    ),
    Theme(
        "seguranca",
        "Segurança e imprudência",
        "Excesso de velocidade, uso de celular, freadas bruscas, acidentes, "
        "porta aberta e situações de risco.",
        (
            r"\bvelocidade\b", r"\bimprudenc", r"\bacidente\b", r"\bcelular\b",
            r"\bsemaforo\b", r"\bultrapass", r"\bfreou\b", r"\bfreada\b",
            r"\bbrusc", r"\bperigo\b", r"\bporta aberta\b", r"\bassalt",
            r"\batropel", r"\bcolis", r"\barma\b", r"\bdirecao perigosa\b",
            r"\brisco (?:mecanico|a vida|de acidente)\b",
        ),
        "Os episódios de segurança são os de maior potencial lesivo e devem "
        "ser priorizados na fiscalização e no encaminhamento ao SINTRAM.",
    ),
    Theme(
        "itinerario",
        "Itinerário e identificação",
        "Desvio ou descumprimento de trajeto, letreiro incorreto e falta de "
        "identificação do veículo.",
        (
            r"\bitinerario\b.{0,80}\b(?:nao|desvi|alter|errad|incorret|mudou|descumpr|fora|diferente)\b",
            r"\b(?:desvi|alter|mudou|descumpr|errad|incorret)\w*\b.{0,60}\bitinerario\b",
            r"\btrajeto\b.{0,60}\b(?:nao|desvi|alter|errad|incorret|mudou|descumpr|fora|diferente)\b",
            r"\b(?:desvi|alter|mudou|descumpr|errad|incorret)\w*\b.{0,60}\btrajeto\b",
            r"\bletreiro\b", r"\bsem identificacao\b", r"\bsem placa\b",
            r"\bnao informa\b", r"\bpainel\b", r"\baplicativo\b",
        ),
        "Falhas de itinerário e identificação comprometem a previsibilidade do "
        "serviço e a confiança do usuário.",
    ),
    Theme(
        "acessibilidade",
        "Acessibilidade e público prioritário",
        "Dificuldade de acesso a cadeirantes, idosos, gestantes, PCD e crianças, "
        "elevador inoperante e falta de acessibilidade.",
        (
            r"\bcadeirante", r"\bcadeira de rodas\b", r"\bdeficien", r"\bpcd\b",
            r"\bacessibil", r"\belevador\b", r"\bidoso", r"\bgestante\b",
            r"\bcrianca\b", r"\bprioritari", r"\brampa\b", r"\bnao esperou\b",
        ),
        "Os relatos de acessibilidade envolvem público prioritário e exigem "
        "verificação das condições de embarque e dos equipamentos.",
    ),
    Theme(
        "cobranca",
        "Cobrança, tarifa e bilhetagem",
        "Cobrança indevida, problema com cartão, roleta, gratuidade e "
        "bilhetagem eletrônica.",
        (
            r"\bcobranca\b", r"\btarifa\b", r"\bcobrou\b", r"\broleta\b",
            r"\bbilhet", r"\bgratuidade\b", r"\bpagamento\b", r"\btroco\b",
            r"\bcartao (?:otimo|de passagem|transporte)\b",
            r"\bpassagem\b.{0,50}\b(?:cobr|receb|pag|valor|preco|tarifa|gratuidade|cartao)\b",
            r"\b(?:cobr|receb|pag|valor|preco|tarifa|gratuidade|cartao)\w*\b.{0,50}\bpassagem\b",
            r"\brecusa\w* (?:a )?receber (?:a )?passagem\b",
        ),
        "As ocorrências de cobrança afetam a confiança no sistema de bilhetagem "
        "e devem ser confrontadas com os registros eletrônicos.",
    ),
    Theme(
        "impacto_social",
        "Impacto social e essencialidade do serviço",
        "Consequências no trabalho, saúde, escola e vida cotidiana do usuário.",
        (
            r"\btrabalho\b", r"\bemprego\b", r"\bdemiss", r"\bdesconto\b",
            r"\bconsulta\b", r"\bmedic", r"\bsaude\b", r"\bhospital\b",
            r"\bescola\b", r"\bfaculdade\b", r"\bprova\b", r"\bdireito\b",
            r"\bessencial\b", r"\bdignidade\b", r"\bsalario\b", r"\brenda\b",
        ),
        "A dimensão social evidencia que a falha do transporte se converte em "
        "perda de renda, acesso a serviços e direitos básicos.",
    ),
    Theme(
        "descaso",
        "Descaso, reincidência e demanda por fiscalização",
        "Percepção de descaso, reclamações reiteradas, pedidos de providência, "
        "fiscalização e punição.",
        (
            r"\bdescaso\b", r"\bfiscaliz", r"\bouvidoria\b", r"\bjustica\b",
            r"\bacao legal\b", r"\bnotific", r"\bpenalidade\b",
            r"\burgente\b", r"\bexijo\b", r"\babsurdo\b",
            r"\bvergonha\b", r"\breincid", r"\bja reclamei\b",
            r"\bja foram registradas\b", r"\bmedidas cabiveis\b",
        ),
        "A ênfase em descaso e reincidência indica que o usuário já percebeu a "
        "falha como estrutural, e não como episódio isolado.",
    ),
)

THEME_BY_KEY = {theme.key: theme for theme in THEMES}
THEME_LABELS = {theme.label: theme for theme in THEMES}


# ---------------------------------------------------------------------------
# Criticidade
# ---------------------------------------------------------------------------

SEVERITY_GROUPS: tuple[tuple[str, int, tuple[str, ...]], ...] = (
    (
        "Risco à segurança",
        25,
        (
            r"\bacidente\b", r"\bperigo\b", r"\batropel", r"\bcolis",
            r"\bcelular\b", r"\bporta aberta\b", r"\bvelocidade\b",
            r"\bimprudenc", r"\bassalt", r"\barma\b", r"\bfreou\b", r"\bbrusc",
            r"\bultrapass", r"\bsemaforo\b", r"\bdirecao perigosa\b",
            r"\brisco (?:mecanico|a vida|de acidente)\b",
        ),
    ),
    (
        "Público prioritário e acessibilidade",
        20,
        (
            r"\bcadeirante", r"\bcadeira de rodas\b", r"\bpcd\b", r"\bdeficien",
            r"\bidoso", r"\bgestante\b", r"\bcrianca\b", r"\bacessibil",
            r"\belevador\b", r"\bprioritari",
        ),
    ),
    (
        "Agressão ou desrespeito",
        15,
        (
            r"\bgrosseir", r"\bmal educad", r"\bdesrespeit", r"\bhumilh",
            r"\bxingou\b", r"\bgritou\b", r"\bpreconceit", r"\bdiscrimin",
            r"\bagress",
        ),
    ),
    (
        "Insatisfação intensa",
        15,
        (
            r"\babsurd", r"\bvergonha\b", r"\bpessim", r"\brevolt", r"\bindigna",
            r"\bdescaso\b", r"\binaceitavel", r"\bridicul", r"\blamentavel",
            r"\bsucatead", r"\bcaos\b",
        ),
    ),
    (
        "Reincidência ou cronicidade",
        10,
        (
            r"\brecorrente\b", r"\bconstant", r"\bsempre\b", r"\btodos os dias\b",
            r"\btodas as semanas\b", r"\bmeses\b", r"\bnovamente\b",
            r"\bmais uma vez\b", r"\bfrequen", r"\bdiariamente\b",
            r"\bha muito tempo\b", r"\bha anos\b", r"\bja foram registradas\b",
            r"\breincid",
        ),
    ),
    (
        "Urgência e demanda por fiscalização",
        10,
        (
            r"\burgent", r"\bimediat", r"\bprovidencia", r"\bfiscaliz",
            r"\bpenalidade", r"\bnotific", r"\bacao legal\b", r"\bjustica\b",
            r"\bdenunci", r"\bexijo\b",
        ),
    ),
    (
        "Impacto social e essencialidade",
        5,
        (
            r"\btrabalho\b", r"\bemprego\b", r"\bdemiss", r"\bhospital\b",
            r"\bmedic", r"\bsaude\b", r"\bescola\b", r"\bfaculdade\b",
            r"\bconsulta\b", r"\bdireito\b", r"\bessencial\b",
        ),
    ),
)

SEVERITY_COMPILED = tuple(
    (label, weight, tuple(re.compile(p, re.IGNORECASE) for p in patterns))
    for label, weight, patterns in SEVERITY_GROUPS
)


def severity_score(text_norm: str) -> tuple[int, list[str]]:
    if not text_norm:
        return 25, []
    score = 25
    hits: list[str] = []
    for label, weight, patterns in SEVERITY_COMPILED:
        if any(pattern.search(text_norm) for pattern in patterns):
            score += weight
            hits.append(label)
    return min(100, score), hits


def severity_band(score: int) -> str:
    if score >= 70:
        return "Alta"
    if score >= 45:
        return "Média"
    return "Baixa"


# ---------------------------------------------------------------------------
# Texto auxiliar
# ---------------------------------------------------------------------------

def analysis_text(value: Any) -> str:
    s = strip_accents(clean_cell(value)).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


TIME_COLON_RE = re.compile(
    r"(?<!\d)([01]?\d|2[0-3])\s*:\s*([0-5]\d)(?!\d)",
    re.IGNORECASE,
)
TIME_HM_RE = re.compile(
    r"(?<!\d)([01]?\d|2[0-3])\s*h(?:s|rs)?\s*([0-5]\d)(?!\d)",
    re.IGNORECASE,
)
TIME_HOUR_CONTEXT_RE = re.compile(
    r"(?i)(?:\bas\b|\bàs\b|a partir das|saida|saída|partida|"
    r"horario|horário|por volta das)\s*"
    r"([01]?\d|2[0-3])\s*h(?:s|rs)?(?!\s*[0-5]\d)\b"
)


def extract_times(value: Any) -> list[str]:
    text = clean_cell(value)
    found: set[str] = set()
    for regex in (TIME_COLON_RE, TIME_HM_RE):
        for match in regex.finditer(text):
            found.add(f"{int(match.group(1)):02d}:{int(match.group(2)):02d}")
    for match in TIME_HOUR_CONTEXT_RE.finditer(text):
        found.add(f"{int(match.group(1)):02d}:00")
    return sorted(found)


def anonymize(text: str) -> str:
    s = clean_cell(text)
    s = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[e-mail]", s)
    s = re.sub(r"https?://\S+|www\.\S+", "[link]", s)
    s = re.sub(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", "[CPF]", s)
    s = re.sub(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b", "[CNPJ]", s)
    s = re.sub(r"\(?\b\d{2}\)?\s?9?\d{4}[-.\s]?\d{4}\b", "[telefone]", s)
    s = re.sub(r"(?i)\b(?:M?ANIFESTA[CÇ][AÃ]O|MANIFESTANTE)\s*:?\s*\d{10,}\b", "", s)
    s = re.sub(
        r"(?i)\b(?:sr|sra|senhor|senhora|dr|dra)\.?\s+"
        r"[A-Za-zÀ-ÿ]+(?:\s+[A-Za-zÀ-ÿ]+){0,3}",
        "[nome]",
        s,
    )
    s = re.sub(
        r"(?i:\b(manifestante|cidad[ãa]o|usu[áa]rio|motorista|cobrador|condutor)\b)"
        r"\.?\s+(?:[A-ZÀ-Ý][a-zà-ÿ]+\s*){1,5}",
        r"\1 [nome] ",
        s,
    )
    return re.sub(r"\s+", " ", s).strip()


def truncate(text: str, limit: int = 320) -> str:
    s = re.sub(r"\s+", " ", clean_cell(text)).strip(" -:;,")
    if len(s) <= limit:
        return s
    cut = s[:limit].rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:-") + "…"


def clean_excerpt(text: str, anonymized: bool = True, limit: int = 320) -> str:
    s = clean_cell(text)
    s = re.sub(r"(?i)^(?:assunto|relato|reclamação|reclamacao)\s*:\s*", "", s)
    s = re.sub(r"(?i)\b(?:M?ANIFESTA[CÇ][AÃ]O|MANIFESTANTE)\s*:?\s*\d{10,}\b", "", s)
    s = re.sub(r"[\u00a0]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    if anonymized:
        s = anonymize(s)
    return truncate(s, limit)


# ---------------------------------------------------------------------------
# Palavras-chave
# ---------------------------------------------------------------------------

STOPWORDS = set("""
a acho agora ai ainda alem alguma algumas algum alguns ali ao aos aquela
aquelas aquele aqueles aquilo as assim ate atras bem bom cada caso certa
certamente com como contra quando qual qualquer quem sao seu seus sua suas
sem sempre ser sera sera sido so sobre tambem tanto tao tem tempo tenho ter
teve tinha tipo todos todas todo toda tu tua tudo um uma umas uns voce voces
vou vai vamos ver vez vezes via foi foram for esta estao estar estava estavam
este esta estes estas isso isto ja nao nem muito muita muitos muitas mais
menos mesmo mesma mesmos mesmas meu minha meus minhas na nas no nos num numa
nunca o os ou onde porque por para pela pelas pelo pelos pode podem poder
posso pouco pouca pra pro qual quais era eram entao entre eu ele ela eles elas
nos nosso nossa nossos nossas dele dela deles delas isso isto aquilo ja
dia dias hoje ontem amanha hora horas horario horarios onibus linha linhas
empresa empresas passageiro passageiros motorista motoristas cobrador
cobradores ponto pontos local lugar fato forma maneira coisa coisas parte
gostaria queria venho solicito solicitar pedir pedido reclamacao reclamar
reclamo registrar manifestacao manifestante ouvidoria senhor senhora sr sra
favor obrigado obrigada atenciosamente desde diante exposto segue anexo
certo certeza desta deste disso nisso ainda apenas somente cerca quase
tanto quanto como onde aqui la
""".split())

STOPWORDS |= set("""
data relata pede situacao veiculo usuarios providencias bairro volta numero
estacao belo horizonte transporte publico sendo essa dias horas servico centro
pessoa pessoas precisa precisamos necessario qualidade problema sistema
coletivo municipal estao sendo ainda sobre depois antes durante
sentido informa reclama falta pois esse essa final viagem sejam tomadas
apuracao fatos solicita geral estado colocando frente outro possivel
prezado prezada prezados prezadas espero seja localizado avenida proximo
simplesmente viagens passa
""".split())

GEO_STOP = set("""
belo horizonte contagem betim vespasiano ribeirao neves ibirite jaboticatubas
lagoa santa nova lima sabara brumadinho juatuba esmeraldas igarape mateus leme
rio acima uniao vilarinho morro alto jose almeida cidade industrial terminal
centro bairro rua estacao regiao municipal metropolitano
""".split())

BOILERPLATE_PATTERNS = [
    re.compile(r"manifestacao\s*\d+"),
    re.compile(r"manifestante\s*\d+"),
    re.compile(r"venho (?:por meio desta )?(?:registrar|manifestar|reclamar|informar)"),
    re.compile(r"gostaria de (?:registrar|reclamar|solicitar|informar|denunciar)"),
    re.compile(r"diante do exposto"),
    re.compile(r"desde ja(?: agradeco)?"),
    re.compile(r"aguardo (?:retorno|providencias|resposta)"),
    re.compile(r"certo de (?:sua|vosso|seu)"),
    re.compile(r"atenciosamente"),
    re.compile(r"em anexo"),
    re.compile(r"por favor"),
    re.compile(r"boa (?:tarde|noite|dia)"),
    re.compile(r"prezad[oa]s?\b"),
]


WORD_RE = re.compile(r"[A-Za-zÀ-ÿ]{4,}")


def display_terms(text: Any) -> list[tuple[str, str]]:
    """Retorna (chave normalizada, forma exibida com acentos)."""
    pairs: list[tuple[str, str]] = []
    for word in WORD_RE.findall(clean_cell(text)):
        key = norm_key(word)
        if (not key or len(key) < 4 or key.isdigit()
                or key in STOPWORDS or key in GEO_STOP):
            continue
        pairs.append((key, word.lower()))
    return pairs


def top_unigrams(texts: pd.Series, limit: int = 8) -> list[tuple[str, int]]:
    counter: Counter = Counter()
    display: dict[str, str] = {}
    for text in texts:
        pairs = display_terms(text)
        counter.update({key for key, _ in pairs})
        for key, shown in pairs:
            display.setdefault(key, shown)
    return [(display.get(key, key), int(count))
            for key, count in counter.most_common(limit)]


def doc_frequency(texts: pd.Series) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    unigram: Counter = Counter()
    bigram: Counter = Counter()
    uni_display: dict[str, str] = {}
    bi_display: dict[tuple[str, str], str] = {}
    for text in texts:
        pairs = display_terms(text)
        keys = [key for key, _ in pairs]
        shown = [word for _, word in pairs]
        unigram.update(set(keys))
        for key, word in pairs:
            uni_display.setdefault(key, word)
        seen: set[tuple[str, str]] = set()
        for i in range(len(keys) - 1):
            pair = (keys[i], keys[i + 1])
            if pair in seen:
                continue
            seen.add(pair)
            bigram[pair] += 1
            bi_display.setdefault(pair, f"{shown[i]} {shown[i + 1]}")
    uni = [
        {"label": uni_display.get(term, term), "count": int(count)}
        for term, count in unigram.most_common(30)
    ]
    bi = [
        {"label": bi_display.get(term, " ".join(term)), "count": int(count)}
        for term, count in bigram.most_common(30)
    ]
    return uni, bi


# ---------------------------------------------------------------------------
# Análise principal
# ---------------------------------------------------------------------------

@dataclass
class ThemeResult:
    key: str
    label: str
    description: str
    insight: str
    count: int = 0
    pct: float = 0.0
    criticidade_media: float = 0.0
    alta_pct: float = 0.0
    top_consorcios: list[tuple[str, int]] = field(default_factory=list)
    top_linhas: list[tuple[str, int]] = field(default_factory=list)
    top_municipios: list[tuple[str, int]] = field(default_factory=list)
    top_horarios: list[tuple[str, int]] = field(default_factory=list)
    keywords: list[tuple[str, int]] = field(default_factory=list)
    excerpts: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "key": self.key, "label": self.label,
            "description": self.description, "insight": self.insight,
            "count": self.count, "pct": self.pct,
            "criticidade_media": self.criticidade_media,
            "alta_pct": self.alta_pct,
            "top_consorcios": self.top_consorcios,
            "top_linhas": self.top_linhas,
            "top_municipios": self.top_municipios,
            "top_horarios": self.top_horarios,
            "keywords": self.keywords,
            "excerpts": self.excerpts,
        }


def _top(counter: Counter, n: int) -> list[tuple[str, int]]:
    return [(str(k), int(v)) for k, v in counter.most_common(n) if k]


def _excerpt_from_row(row: pd.Series, anonymized: bool) -> dict[str, Any]:
    return {
        "texto": clean_excerpt(row.get("info_limpa", ""), anonymized=anonymized),
        "linha": row.get("linha", ""),
        "municipio": row.get("municipio", ""),
        "data": format_date(row.get("data")),
        "empresa": row.get("consorcio_curto", ""),
        "criticidade": int(row.get("criticidade", 0)),
    }


def analyze_content(df: pd.DataFrame, anonymized: bool = True
                    ) -> tuple[pd.DataFrame, dict[str, Any]]:
    df = df.copy()
    df["texto_norm"] = df["info_limpa"].map(analysis_text)
    df["horarios_citados"] = df["info_limpa"].map(extract_times)

    theme_matches: dict[str, list[bool]] = {}
    for theme in THEMES:
        patterns = theme.compiled()
        flags = []
        for text in df["texto_norm"]:
            flags.append(any(pattern.search(text) for pattern in patterns))
        theme_matches[theme.key] = flags
        df[f"tema_{theme.key}"] = flags

    df["temas_list"] = [
        [theme.label for theme in THEMES if theme_matches[theme.key][idx]]
        for idx in range(len(df))
    ]
    df["temas"] = df["temas_list"].map(lambda items: " | ".join(items))
    df["n_temas"] = df["temas_list"].map(len)

    scores: list[int] = []
    hits_list: list[list[str]] = []
    for text in df["texto_norm"]:
        score, hits = severity_score(text)
        scores.append(score)
        hits_list.append(hits)
    df["criticidade"] = scores
    df["criticidade_faixa"] = [severity_band(s) for s in scores]
    df["criticidade_fatores"] = hits_list

    total = len(df)
    theme_results: list[ThemeResult] = []
    used_excerpts: set[str] = set()
    for theme in THEMES:
        mask = df[f"tema_{theme.key}"]
        subset = df[mask]
        count = int(mask.sum())
        if count == 0:
            continue
        result = ThemeResult(
            key=theme.key, label=theme.label, description=theme.description,
            insight=theme.insight, count=count, pct=count / total * 100 if total else 0,
        )
        result.criticidade_media = float(subset["criticidade"].mean())
        result.alta_pct = float((subset["criticidade_faixa"] == "Alta").mean() * 100)
        result.top_consorcios = _top(Counter(subset["consorcio_curto"]), 3)
        result.top_linhas = _top(Counter(subset["linha"]), 4)
        result.top_municipios = _top(Counter(subset["municipio"]), 3)
        time_counter: Counter = Counter()
        for times in subset["horarios_citados"]:
            time_counter.update(times)
        result.top_horarios = _top(time_counter, 5)

        result.keywords = top_unigrams(subset["info_limpa"], 6)

        ordered = subset.sort_values(
            by=["criticidade", "info_limpa"],
            ascending=[False, False],
        )
        picked = 0
        for _, row in ordered.iterrows():
            text = clean_excerpt(row["info_limpa"], anonymized=anonymized)
            key = norm_key(text)[:90]
            if len(text) < 60 or key in used_excerpts:
                continue
            used_excerpts.add(key)
            result.excerpts.append(_excerpt_from_row(row, anonymized))
            picked += 1
            if picked >= 2:
                break
        theme_results.append(result)

    theme_results.sort(key=lambda item: (-item.count, item.label))

    unigram, bigram = doc_frequency(df["info_limpa"])

    band_counter = Counter(df["criticidade_faixa"])
    criticidade_resumo = {
        "media": float(df["criticidade"].mean()),
        "alta": int(band_counter.get("Alta", 0)),
        "media_band": int(band_counter.get("Média", 0)),
        "baixa": int(band_counter.get("Baixa", 0)),
        "alta_pct": band_counter.get("Alta", 0) / total * 100 if total else 0,
        "media_pct": band_counter.get("Média", 0) / total * 100 if total else 0,
        "baixa_pct": band_counter.get("Baixa", 0) / total * 100 if total else 0,
    }

    combination_counter: Counter = Counter()
    for items in df["temas_list"]:
        if len(items) >= 2:
            for i in range(len(items)):
                for j in range(i + 1, len(items)):
                    combination_counter[(items[i], items[j])] += 1
    combinations = [
        {"a": a, "b": b, "count": int(count)}
        for (a, b), count in combination_counter.most_common(8)
    ]

    critical = df.sort_values(by=["criticidade", "info_limpa"], ascending=[False, False])
    casos_criticos = []
    used_critical = set()
    for _, row in critical.iterrows():
        text = clean_excerpt(row["info_limpa"], anonymized=anonymized, limit=280)
        key = norm_key(text)[:80]
        if key in used_critical or len(text) < 60:
            continue
        used_critical.add(key)
        casos_criticos.append({
            "num": row["num"], "data": format_date(row["data"]),
            "linha": row["linha"], "empresa": row["consorcio_curto"],
            "municipio": row["municipio"], "score": int(row["criticidade"]),
            "faixa": row["criticidade_faixa"], "texto": text,
            "temas": row["temas_list"][:3],
        })
        if len(casos_criticos) >= 6:
            break

    time_global: Counter = Counter()
    for times in df["horarios_citados"]:
        time_global.update(times)

    analysis = {
        "temas": [result.as_dict() for result in theme_results],
        "criticidade_resumo": criticidade_resumo,
        "faixas": [
            {"label": label, "count": int(band_counter.get(label, 0)),
             "pct": band_counter.get(label, 0) / total * 100 if total else 0}
            for label in ("Alta", "Média", "Baixa")
        ],
        "keywords": unigram,
        "bigrams": bigram,
        "combinacoes": combinations,
        "casos_criticos": casos_criticos,
        "horarios_globais": _top(time_global, 10),
        "com_tema": int((df["n_temas"] > 0).sum()),
        "sem_tema": int((df["n_temas"] == 0).sum()),
        "media_temas_por_relato": float(df["n_temas"].mean()),
        "n_anonymized": anonymized,
    }
    return df, analysis
