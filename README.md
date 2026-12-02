<p align="center">
  <img src="assets/emblema_sirmo.png" width="120" alt="SIRMO">
</p>

<h1 align="center">SIRMO</h1>

<p align="center">
  <strong>Sistema de Inteligência para Relatórios Mensais de Ocorrências</strong><br>
  STIM — Superintendência de Transporte Coletivo Intermunicipal e Metropolitano<br>
  SUBMOB-SEINFRA
</p>

<p align="center">
  <img src="assets/logo_seinfra.png" width="180" alt="SEINFRA — Infraestrutura e Mobilidade">
</p>

> **Aviso LGPD:** este repositório **não contém** bases reais do SATU, PDFs de relatórios, históricos de produção ou dados pessoais de usuários. A base de exemplo incluída é **100% sintética**. Leia a seção [LGPD e segurança](#lgpd-e-segurança) antes de contribuir.

---

## Visão geral

O SIRMO é uma aplicação local, em Python/Tkinter, que transforma a planilha do SATU em um relatório institucional em PDF para apoiar a fiscalização da STIM junto ao **SINTRAM — Sindicato das Empresas de Transporte de Passageiros Metropolitano**.

Fluxo de geração:

```text
Exportação do SATU (.xls/.xlsx)
        ↓
Leitura e limpeza dos dados
        ↓
Classificação de demandas + análise de conteúdo
        ↓
Indicadores, gráficos e triagem de criticidade
        ↓
Relatório PDF institucional + histórico comparativo
        ↓
Priorização da fiscalização e dossiê ao SINTRAM
```

O sistema foi desenhado para rodar **offline**, sem envio de dados a serviços externos e sem dependência de banco de dados. O histórico é local, em JSON, e permite comparação automática entre ciclos.

A mesma base pode ser recortada em relatórios **diários, semanais, quinzenais, mensais ou anuais**, em dois modelos: **completo** (análise de conteúdo detalhada + anexos) ou **sucinto** (rankings, focos e recomendações).

---

## Por que isso otimiza a fiscalização da STIM junto ao SINTRAM

O ganho principal não é apenas “gerar um PDF”, mas **reduzir o esforço de triagem** e transformar centenas de manifestações em uma pauta objetiva de fiscalização.

### 1. Priorização por evidência, não por percepção

O relatório combina cinco dimensões:

| Dimensão | Pergunta que responde | Uso na fiscalização |
|---|---|---|
| Volume | Onde há mais ocorrências? | Direciona equipe e amostragem |
| Reincidência | O que se repete no mês? | Identifica falha estrutural, não episódica |
| Criticidade | O que é mais grave? | Prioriza segurança, acessibilidade e risco à vida |
| Tema | Qual é a natureza do problema? | Define a evidência a solicitar (escala, telemetria, manutenção, câmera) |
| Concentração | Quem concentra os relatos? | Orienta notificação por consórcio/empresa e por linha |
| Comparativo | O problema está piorando? | Mede efetividade das medidas adotadas |

### 2. Triagem automática de grandes volumes

A rotina manual de ler, classificar e tabular centenas de descrições livres é substituída por:

- padronização de tipo de demanda, família, linha, consórcio e município;
- categorização lexical de 12 temas de conteúdo;
- índice de criticidade de 0 a 100;
- seleção de trechos representativos;
- ranking de linhas, empresas e temas;
- geração automática de texto explicativo.

Isso libera a equipe para o que exige julgamento humano: apurar, confrontar evidências, notificar e acompanhar.

### 3. Dossiê padronizado para o SINTRAM

O PDF entrega, no mesmo documento:

- leitura executiva do mês;
- panorama quantitativo;
- análise qualitativa com trechos;
- matriz empresa × tema;
- linhas críticas e reincidência;
- conclusões e recomendações objetivas;
- anexo com a relação completa das ocorrências;
- dicionário de temas e notas metodológicas.

Isso reduz retrabalho de montagem e permite que a STIM encaminhe ao SINTRAM um material comparável mês a mês.

### 4. Foco em reincidência e concentração

O relatório evidencia:

- empresas que concentram volume;
- linhas com maior número de ocorrências e maior número de dias distintos com registro;
- combinações empresa × tema;
- casos de alta criticidade;
- variação em relação ao mês anterior.

A fiscalização deixa de ser dispersa e passa a mirar um conjunto reduzido de operações com maior probabilidade de retorno.

### 5. Padronização e memória institucional

Cada ciclo salva um resumo em `historico/`. No mês seguinte, o SIRMO compara automaticamente:

- total de manifestações;
- famílias de demanda;
- consórcios/empresas;
- temas e criticidade.

Isso cria uma série histórica auditável e permite avaliar se a notificação produziu efeito.

### 6. Rotina operacional sugerida

| Momento | Ação | Produto |
|---|---|---|
| D+0 | Exportar o relatório do SATU e gerar o PDF no SIRMO | Relatório do período |
| D+1 | Validar total, avisos de consistência e sumário executivo | Leitura de consistência |
| D+2 | Selecionar linhas/empresas prioritárias e casos de alta criticidade | Lista de apuração |
| D+3 | Solicitar evidências (escala, telemetria, manutenção, imagens) | Dossiê de evidências |
| D+5 | Notificar o consórcio/empresa e cobrar plano de ação | Notificação e plano |
| D+10 | Encaminhar relatório e anexos ao SINTRAM | Processo de fiscalização |
| Ciclo seguinte | Comparar indicadores e verificar redução/reincidência | Avaliação de efetividade |

### 7. Ranking de veículos recorrentes

O relatório cruza a placa/prefixo do veículo com linha, consórcio, município, tema e criticidade. Isso permite:

- identificar veículos que aparecem repetidamente em manifestações;
- verificar se a recorrência está concentrada em uma linha ou em várias;
- direcionar pedidos de manutenção, telemetria, escala e imagens;
- distinguir falha pontual de problema operacional recorrente;
- acompanhar se a troca de veículo ou a manutenção reduziu os relatos.

O ranking considera apenas os registros com placa/prefixo preenchido. Como o campo pode estar incompleto ou divergente, a conferência com a escala e a telemetria é obrigatória antes de qualquer conclusão.

### 8. Indicadores sugeridos para acompanhamento

- total de manifestações e média diária;
- percentual de relatos de alta criticidade;
- linhas com 5 ou mais ocorrências no período;
- empresas com maior participação e maior criticidade média;
- veículos com maior recorrência por placa;
- temas mais recorrentes;
- tempo entre notificação e resposta;
- redução de reincidência no ciclo seguinte.

> O SIRMO é instrumento de **triagem e priorização**. Ele não conclui responsabilidade, não substitui a apuração individual e não aplica penalidades automaticamente.

---

## Aspectos computacionais

### Arquitetura

| Módulo | Responsabilidade |
|---|---|
| `sirmo.py` | Ponto de entrada do aplicativo |
| `sirmo_core.py` | Leitura do SATU, metadados, limpeza, padronização, estatística e histórico |
| `sirmo_content.py` | Análise de conteúdo: temas, palavras-chave, criticidade, trechos e anonimização |
| `sirmo_narrative.py` | Geração dos textos sintéticos e explicativos do relatório |
| `sirmo_charts.py` | Gráficos com Matplotlib (backend Agg), paleta institucional |
| `sirmo_pdf.py` | Composição do PDF com ReportLab, tabelas, gráficos, bookmarks e paginação |
| `sirmo_theme.py` | Identidade visual, fontes, paleta SEINFRA e preparação das marcas |
| `sirmo_app.py` | Interface Tkinter, threading, fila de eventos e suporte a executável congelado |
| `sirmo.spec` | Configuração do PyInstaller |
| `executar_sirmo.bat` | Atalho de execução: prioriza `SIRMO.exe`, com fallback para Python |
| `gerar_executavel.bat` | Recompila o executável com PyInstaller |
| `instalar_dependencias.bat` | Instala as dependências do `requirements.txt` |

### Pipeline de dados

1. **Leitura robusta**
   - aceita `.xls`, `.xlsx` e `.xlsm`;
   - localiza a linha de cabeçalho por conteúdo, não por posição fixa;
   - mapeia colunas por nome normalizado;
   - extrai período, data do relatório e total declarado do cabeçalho.

2. **Limpeza e normalização**
   - remove espaços não separáveis, quebras excessivas e prefixos de manifestação;
   - padroniza municípios, consórcios, meios de entrada e tipos de ocorrência;
   - converte datas e horários com tratamento de falhas;
   - separa número e nome da linha;
   - separa placa e prefixo/número do veículo;
   - detecta relatos duplicados por similaridade textual.

3. **Classificação multivalorada**
   - a coluna “Tipo de Demanda” pode conter vários tipos separados por `|`;
   - cada tipo é canonicalizado em uma taxonomia controlada;
   - tipos são agrupados em 9 famílias gerenciais;
   - fragmentos truncados pelo SATU são descartados ou associados ao tipo compatível.

4. **Análise de conteúdo**
   - 12 temas definidos por expressões lexicais, com busca sem acentos;
   - frequência por documento para evitar distorção por textos longos;
   - extração de horários citados;
   - índice de criticidade por soma ponderada de fatores;
   - seleção de trechos representativos por tema;
   - anonimização de nomes, e-mails, telefones, CPF e CNPJ.

5. **Estatística e concentração**
   - distribuições por tipo de ocorrência, meio, família, tipo de demanda, consórcio, linha, município e veículo;
   - série diária, mensal, dia da semana e hora de inclusão;
   - top linhas, top empresas, top veículos e top municípios;
   - indicadores de concentração e reincidência.

6. **Gráficos**
   - Matplotlib com backend `Agg` (sem interface gráfica);
   - paleta vermelho, rosa e grafite;
   - gráficos de barras, rosca, linha, heatmap e comparativo;
   - imagens em alta resolução incorporadas ao PDF.

7. **Geração do PDF**
   - ReportLab/Platypus;
   - páginas A4 retrato e paisagem;
   - capa, seções, tabelas, callouts, citações e anexos;
   - modelos **completo** e **sucinto**; o sucinto prioriza rankings, focos e recomendações;
   - **duas passagens** de build: a primeira conta as páginas; a segunda grava “Página X de Y” e mantém os bookmarks corretos;
   - se o arquivo de destino estiver aberto em um leitor de PDF, salva automaticamente uma versão `_atualizado.pdf` em vez de falhar.

8. **Histórico e comparação**
   - cada geração salva `historico/sirmo_AAAA-MM.json`;
   - a geração seguinte localiza o período anterior e calcula variações;
   - se não houver histórico, o relatório informa que aquele é o primeiro ciclo.

### Periodicidade e modelos de relatório

A interface permite escolher:

- **Mensal** — recorte padrão, normalmente o mês inteiro do arquivo;
- **Diário** — um dia com registros;
- **Semanal** — semanas de segunda a domingo;
- **Quinzenal** — blocos de 15 dias a partir do início do período;
- **Anual** — o ano do arquivo.

Para cada periodicidade, a interface lista os recortes disponíveis e permite escolher qual será gerado. O nome do arquivo, o histórico e o comparativo respeitam o recorte escolhido.

Também há dois modelos:

- **Completo** — inclui análise de conteúdo detalhada, trechos por tema, perfil por consórcio e Anexo I com a relação completa;
- **Sucinto** — prioriza sumário executivo, rankings, análise temática resumida, focos e recomendações.


### Análise de conteúdo e criticidade

Os temas atuais são:

1. pontualidade e omissão de viagens;
2. superlotação e capacidade;
3. conservação, limpeza e conforto;
4. climatização e ar-condicionado;
5. recusa, queima de parada e atendimento no ponto;
6. conduta do operador e relacionamento;
7. segurança e imprudência;
8. itinerário e identificação;
9. acessibilidade e público prioritário;
10. cobrança, tarifa e bilhetagem;
11. impacto social e essencialidade do serviço;
12. descaso, reincidência e demanda por fiscalização.

O índice de criticidade parte de uma base e acrescenta pesos para:

- risco à segurança;
- público prioritário e acessibilidade;
- agressão ou desrespeito;
- insatisfação intensa;
- reincidência ou cronicidade;
- urgência e demanda por fiscalização;
- impacto social.

Faixas: **baixa**, **média** e **alta**. O índice é uma triagem automatizada, não um juízo de valor.

### Robustez e desempenho

- processamento local, sem chamadas de rede;
- suporte a Unicode e acentuação;
- fontes Arial com fallback para DejaVu Sans;
- validação de colunas obrigatórias com mensagens claras;
- avisos de consistência para datas inválidas, total divergente e registros sem descrição;
- interface não bloqueia durante a geração: o processamento roda em thread e se comunica por fila;
- suporte a execução congelada (`PyInstaller`), copiando as marcas empacotadas para a pasta do executável;
- exclusão automática de caches antigos de gráficos.

O tempo de geração varia com o volume de registros e com o custo das duas passagens do PDF. Em bases mensais usuais, o processo é concluído em dezenas de segundos.

---

## Estrutura do repositório

```text
SIRMO/
├── assets/
│   ├── emblema_sirmo.png
│   ├── logo_seinfra.png
│   ├── logo_seinfra_icon.png
│   ├── logo_seinfra_original.png
│   └── sirmo.ico
├── exemplos/
│   ├── gerar_base_sintetica.py
│   └── base_sintetica.xlsx
├── divulgacao/
│   ├── artigo_linkedin.md
│   ├── gerar_card_linkedin.py
│   ├── linkedin_sirmo_1200x627.png
│   └── preview_relatorio_sintetico.png
├── sirmo.py
├── sirmo_app.py
├── sirmo_core.py
├── sirmo_content.py
├── sirmo_narrative.py
├── sirmo_charts.py
├── sirmo_pdf.py
├── sirmo_theme.py
├── sirmo.spec
├── requirements.txt
├── requirements-dev.txt
├── executar_sirmo.bat
├── gerar_executavel.bat
├── instalar_dependencias.bat
└── README.md
```

As pastas `relatorios/`, `historico/` e `assets/cache/` são de execução e não recebem arquivos no Git.

---

## Instalação e execução

### Requisitos

- Windows 10/11;
- Python 3.10 ou superior (testado em 3.14);
- Tkinter disponível na instalação do Python.

### A partir do código-fonte

```bat
py -3 -m pip install -r requirements.txt
py -3 sirmo.py
```

Ou:

```bat
instalar_dependencias.bat
executar_sirmo.bat
```

### Executável

O arquivo `SIRMO.exe` é gerado localmente e **não é versionado** (binário grande). Para gerar:

```bat
gerar_executavel.bat
```

O script usa `sirmo.spec`, gera `dist/SIRMO.exe` e copia para a raiz do projeto. O executável:

- não exige Python instalado;
- contém as dependências e as marcas;
- usa a nova identidade visual do SIRMO;
- pode ser distribuído por GitHub Releases em vez de ser commitado.

Na primeira execução, o Windows pode levar alguns segundos para extrair os arquivos temporários. Por não ter assinatura digital, pode exibir aviso do SmartScreen.

### Uso

1. Abra o SIRMO.
2. Selecione a planilha do SATU.
3. Escolha a periodicidade (diária, semanal, quinzenal, mensal ou anual) e o recorte.
4. Confira o período e o total do recorte.
5. Escolha o modelo: completo ou sucinto.
6. Escolha a pasta de destino.
7. Marque as opções desejadas:
   - incluir Anexo I com a relação completa (somente no modelo completo);
   - anonimizar dados pessoais nos trechos;
   - abrir o PDF ao concluir.
8. Clique em **GERAR RELATÓRIO PDF**.

---

## Base sintética para testes

O repositório inclui uma base **fictícia** para permitir testes sem dados reais:

```bat
py -3 exemplos/gerar_base_sintetica.py
```

O arquivo gerado é `exemplos/base_sintetica.xlsx`, com 42 registros, linhas, consórcios e municípios fictícios. Nenhum nome, telefone, documento ou relato real é utilizado.

Use essa base para validar:

- leitura do cabeçalho e metadados;
- classificação de demandas;
- análise de conteúdo;
- geração de gráficos;
- montagem do PDF;
- comportamento do histórico.

---

## LGPD e segurança

### O que o repositório não contém

O `.gitignore` bloqueia explicitamente:

- bases do SATU (`*.xls`, `*.xlsx`, exceto a base sintética);
- relatórios PDF;
- históricos JSON de produção;
- caches de gráficos;
- executáveis e artefatos de build.

**Nunca faça commit de dados reais**, mesmo que pareçam anonimizados. Uma descrição livre pode conter nome, endereço, telefone, documento, placa, local de trabalho ou outros dados pessoais.

### Como o SIRMO trata os dados

- O processamento é **local**. Não há envio de dados para APIs, nuvem ou serviços de terceiros.
- As descrições completas permanecem no arquivo de origem.
- Os trechos reproduzidos no relatório passam por anonimização de nomes, e-mails, telefones, CPF e CNPJ.
- O relatório não reproduz a coluna de solicitante.
- O Anexo I contém apenas campos operacionais, sem texto integral da manifestação.
- O histórico salva apenas totais agregados, não descrições individuais.

### Cuidados no uso institucional

- Armazene bases e PDFs em ambiente institucional aprovado, com controle de acesso.
- Trate o PDF como **documento de uso interno**, mesmo quando os trechos estiverem anonimizados.
- Defina prazo de retenção e descarte conforme a política de dados da SEINFRA/STIM.
- Restrinja a circulação do anexo completo às equipes que precisam dele.
- Antes de compartilhar externamente, revise os trechos e remova dados desnecessários.
- A anonimização automática é uma salvaguarda, não uma garantia absoluta. A revisão humana continua necessária.

### Checklist antes de contribuir

```bat
git status
git diff --cached
```

Confirme que **não** existem no commit:

- arquivos `.xls`, `.xlsx` reais;
- PDFs gerados;
- JSONs de `historico/`;
- capturas de tela com dados de usuários;
- logs com nomes, telefones ou documentos;
- executáveis grandes.

---

## Divulgação

O material de comunicação do projeto está em `divulgacao/`:

- `artigo_linkedin.md`: versão longa para LinkedIn Articles e versão curta para o feed;
- `linkedin_sirmo_1200x627.png`: card 1200×627 para link/article;
- `gerar_card_linkedin.py`: script reproduzível do card;
- `preview_relatorio_sintetico.png`: capa de demonstração.

A imagem usa exclusivamente a base sintética e é identificada como demonstração. Nenhum dado real foi utilizado.

---

## Limitações

- A base é autodeclaratória e depende do preenchimento no SATU.
- A classificação temática é lexical e pode não captar ironia, contexto ou relatos muito curtos.
- O índice de criticidade é uma triagem, não uma conclusão pericial.
- Percentuais de tipo de demanda e de temas não são mutuamente exclusivos.
- A hora de inclusão no SATU não é necessariamente a hora da ocorrência.
- A placa/prefixo pode estar ausente, incompleta ou divergente; o ranking de veículos deve ser conferido com escala e telemetria.
- O relatório não estabelece nexo causal nem conclui responsabilidade.
- A apuração individual, o contraditório e a verificação de evidências continuam sendo etapas humanas.

---

## Roadmap

- [ ] Testes automatizados para leitura, classificação e geração de PDF.
- [ ] Integração com consultas ao SINTRAM/telemetria para confrontar viagens programadas e realizadas.
- [ ] Comparação com bases de frota, escala e manutenção.
- [ ] Indicadores de tempo de resposta e efetividade das notificações.
- [ ] Exportação adicional em CSV/XLSX para painéis internos.
- [ ] Assinatura digital e versionamento dos relatórios oficiais.
- [ ] Empacotamento do executável em GitHub Releases.
- [ ] Revisão da taxonomia com base no retorno das equipes de fiscalização.

---

## Contribuição

Contribuições são bem-vindas, desde que observem:

1. **Nenhum dado real** no repositório, em issues, testes, prints ou exemplos.
2. Uso da base sintética para reproduzir problemas.
3. Preservação da separação entre núcleo, conteúdo, gráficos, PDF e interface.
4. Execução de `python -m compileall` antes de abrir a contribuição.
5. Descrição clara do problema, do comportamento esperado e do impacto na rotina de fiscalização.

---

## Uso e titularidade

Projeto desenvolvido para apoio à atuação da **STIM/SUBMOB-SEINFRA**. As marcas e logotipos institucionais pertencem aos seus titulares. Não há concessão de licença de redistribuição sem autorização da unidade responsável.
