# Artigo para LinkedIn

## Título

**Da manifestação à fiscalização: SIRMO e a priorização no transporte metropolitano**

## Subtítulo

Relatórios flexíveis que combinam análise quantitativa, leitura qualitativa e foco em evidências para apoiar a atuação da STIM junto ao SINTRAM.

---

Uma reclamação isolada é um indício. Centenas delas, organizadas por empresa, linha, tema e gravidade, formam um mapa de fiscalização.

Todos os meses, o SATU registra manifestações de usuários do transporte metropolitano da RMBH: atrasos, viagens suprimidas, veículos em mau estado, recusa de embarque, superlotação, problemas de acessibilidade, conduta de operadores e outras ocorrências. São relatos valiosos, mas dispersos em planilhas, textos livres e classificações que nem sempre dialogam entre si.

O desafio da fiscalização não é apenas contar ocorrências. É responder, com consistência, a quatro perguntas:

- onde estão os problemas mais frequentes?
- quais casos são mais graves?
- o que está se repetindo e indica falha estrutural?
- quais evidências precisam ser solicitadas para cada tipo de relato?

Foi para apoiar essa resposta que desenvolvi o **SIRMO — Sistema de Inteligência para Relatórios Mensais de Ocorrências**, uma aplicação local que lê a planilha do SATU e gera relatórios em PDF para a STIM, unidade da SUBMOB-SEINFRA.

## O que o SIRMO faz

O fluxo é simples:

1. A equipe exporta o relatório de ocorrências do SATU.
2. O SIRMO lê a base, padroniza os campos e classifica as demandas.
3. As descrições livres passam por uma análise de conteúdo com 12 temas.
4. São calculados indicadores de volume, reincidência, concentração e criticidade.
5. O sistema gera um PDF institucional, com gráficos, tabelas, trechos representativos e anexo de ocorrências.

A mesma base pode ser recortada em relatórios **diários, semanais, quinzenais, mensais ou anuais**. Há dois modelos: **completo**, com análise detalhada e anexos, e **sucinto**, com rankings, focos e recomendações.

O relatório não é apenas um painel. Ele foi desenhado como **instrumento de trabalho**: sumário executivo, panorama quantitativo, análise qualitativa, matriz empresa × tema, linhas críticas, recomendações objetivas e dossiê para encaminhamento ao SINTRAM.

## Como isso otimiza a fiscalização

### 1. Triagem automática de volume

Em vez de ler manualmente cada manifestação para descobrir o que é prioritário, a equipe recebe uma base organizada por:

- tipo de demanda;
- tipo de ocorrência;
- meio de entrada;
- consórcio/empresa;
- linha;
- município;
- veículo (placa/prefixo);
- tema de conteúdo;
- faixa de criticidade.

Isso reduz o tempo de leitura exploratória e libera a equipe para a apuração.

### 2. Priorização por gravidade e reincidência

O relatório não trata todas as ocorrências como iguais. Ele destaca:

- relatos com sinais de risco à segurança;
- situações que envolvem público prioritário e acessibilidade;
- casos de agressão ou desrespeito;
- indícios de reincidência e cronicidade;
- linhas com maior número de registros e de dias distintos com ocorrências;
- empresas que concentram volume e criticidade;
- veículos com maior recorrência por placa.

O cruzamento por placa permite verificar se a recorrência está concentrada em um veículo específico, em uma linha ou em uma operação inteira. É uma pista objetiva para pedidos de manutenção, telemetria, escala e imagens.

A fiscalização passa a mirar um conjunto reduzido de operações com maior probabilidade de retorno.

### 3. Evidência certa para cada tipo de problema

A classificação por tema ajuda a definir o que pedir em cada caso:

- pontualidade → escala, viagens programadas, telemetria e horários;
- conservação → plano de manutenção, vistoria e frota efetivamente utilizada;
- recusa de embarque → imagens, telemetria e apuração da conduta;
- segurança → priorização imediata e encaminhamento ao SINTRAM;
- acessibilidade → verificação de equipamentos e condições de embarque.

Isso torna a notificação mais objetiva e reduz idas e vindas.

### 4. Dossiê padronizado

O PDF reúne, no mesmo documento, a leitura executiva, os indicadores, os trechos representativos e o anexo com a relação completa das ocorrências. O material pode ser encaminhado como dossiê mensal, com padrão comparável entre ciclos.

### 5. Memória e comparabilidade

Cada geração salva um resumo local. No mês seguinte, o SIRMO compara o total, as famílias de demanda, os consórcios e os temas. Isso permite verificar se a notificação produziu efeito e se a reincidência caiu.

### 6. Rotina operacional

Uma rotina possível:

- **D+0:** exportar o SATU e gerar o relatório;
- **D+1:** validar totais e avisos de consistência;
- **D+2:** selecionar linhas, empresas e casos de alta criticidade;
- **D+3:** solicitar evidências operacionais;
- **D+5:** notificar o consórcio/empresa e cobrar plano de ação;
- **D+10:** encaminhar o dossiê ao SINTRAM;
- **mês seguinte:** comparar indicadores e avaliar efetividade.

## Aspectos computacionais

O SIRMO foi construído com tecnologia simples e auditável:

- **Python + Tkinter** na interface local;
- **pandas** para leitura, limpeza e agregação;
- **matplotlib** para os gráficos;
- **ReportLab** para o PDF;
- **PyInstaller** para gerar um executável Windows.

O sistema também calcula rankings de veículos por placa, permite recortes temporais e gera modelos completo e sucinto.

Alguns cuidados de engenharia:

- leitura de `.xls` e `.xlsx` com detecção de cabeçalho por conteúdo;
- tratamento de tipos de demanda multivalorados;
- normalização de acentos, municípios, consórcios e linhas;
- análise lexical com 12 temas e frequência por documento;
- índice de criticidade como triagem, não como conclusão;
- PDF em duas passagens para numeração correta e bookmarks;
- histórico local em JSON para comparação mensal;
- fallback para `_atualizado.pdf` quando o arquivo de destino está aberto;
- suporte a execução congelada, com as marcas empacotadas no executável.

## LGPD e segurança

O projeto foi pensado para operar com dados sensíveis de forma responsável:

- processamento **100% local**, sem envio de dados a APIs ou nuvem;
- anonimização de nomes, e-mails, telefones, CPF e CNPJ nos trechos citados;
- o relatório não reproduz a coluna de solicitante;
- o histórico salva apenas totais agregados;
- o repositório público **não contém** bases reais, PDFs, históricos ou executáveis;
- a base de demonstração do repositório é **100% sintética**;
- o `.gitignore` bloqueia planilhas, PDFs e históricos de produção.

A anonimização automática é uma salvaguarda, não uma garantia absoluta. A revisão humana e a política institucional de retenção e acesso continuam necessárias.

## O que o SIRMO não é

O SIRMO **não** conclui responsabilidade, **não** aplica penalidades automaticamente e **não** substitui a apuração individual, o contraditório ou a verificação de evidências.

Ele organiza indícios, prioriza esforço e padroniza a entrega. A decisão fiscalizatória continua sendo humana e institucional.

## Código e documentação

O projeto está no GitHub:

**https://github.com/nomadcoy/sirmo**

O repositório inclui documentação de arquitetura, pipeline de dados, análise de conteúdo, geração do PDF, build do executável, limitações e uma base sintética para testes.

Se você atua em mobilidade, transporte metropolitano, ouvidoria, fiscalização, controle interno ou análise de dados, fico à disposição para trocar ideias sobre como esse tipo de ferramenta pode ser adaptado a outros contextos.

A tecnologia só gera valor quando aproxima o dado da decisão. E, no transporte público, essa decisão impacta diretamente o direito de ir e vir.

#MobilidadeUrbana #TransportePúblico #Fiscalização #LGPD #Python #AnáliseDeDados #STIM #SEINFRA #SINTRAM #RMBH

---

## Versão curta para o feed

Uma reclamação isolada é um indício. Centenas delas, organizadas, viram um mapa de fiscalização.

Desenvolvi o **SIRMO**, uma aplicação local que lê a planilha mensal do SATU e gera um relatório em PDF para apoiar a fiscalização da STIM junto ao SINTRAM.

O sistema organiza ocorrências por empresa, linha, município, veículo, tema e criticidade; destaca reincidência; permite recortes diários a anuais; seleciona trechos representativos; e produz modelos completo ou sucinto com comparativo histórico.

A lógica é simples: menos leitura dispersa, mais priorização por evidência.

E com cuidado com LGPD: processamento local, anonimização dos trechos, nenhum dado real no repositório e base de demonstração 100% sintética.

O SIRMO não substitui a apuração. Ele organiza o caminho até ela.

Código e documentação: https://github.com/nomadcoy/sirmo

#MobilidadeUrbana #TransportePúblico #Fiscalização #LGPD #Python #AnáliseDeDados #STIM #SEINFRA #SINTRAM #RMBH


---

## Texto alternativo para a imagem

Card institucional do SIRMO com a frase “Da manifestação à fiscalização”, a marca do sistema, a logo da SEINFRA e uma prévia do relatório mensal de ocorrências. A prévia usa dados sintéticos de demonstração.
