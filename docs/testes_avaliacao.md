# Testes e avaliação do agente

[Voltar ao README](../README.md)

## 1. Objetivo

Este documento apresenta a metodologia de avaliação, os testes realizados e a evolução do agente de atendimento financeiro.

A avaliação foi estruturada para investigar quatro dimensões:

- Qualidade das decisões.
- Segurança das informações.
- Capacidade de generalização.
- Confiabilidade operacional.

O objetivo não foi exclusivamente maximizar a acurácia, mas desenvolver uma solução capaz de resolver solicitações sem comprometer as regras financeiras e os critérios de autorização.

## 2. Metodologia de avaliação

### 2.1. Base de referência

A base disponibilizada contém 8.000 solicitações financeiras, das quais 200 possuem decisões de referência.

| Ação esperada | Quantidade | Distribuição |
|---|---:|---:|
| Enviar | 100 | 50% |
| Pedir informação | 50 | 25% |
| Escalar | 50 | 25% |
| **Total** | **200** | **100%** |

As respostas de referência foram utilizadas para avaliação experimental, não como contexto enviado ao modelo de inteligência artificial.

### 2.2. Separação das amostras

Optei por dividir a base rotulada em dois conjuntos, preservando uma amostra independente para avaliar a capacidade de generalização do agente.

| Conjunto | Solicitações | Finalidade |
|---|---:|---|
| Desenvolvimento | 140 | Avaliação inicial, investigação de divergências e aprimoramento. |
| Holdout | 60 | Avaliação independente da versão final. |
| **Total** | **200** | |

A divisão foi realizada de maneira estratificada, utilizando `random_state=42` para permitir a reprodução da separação.

| Ação | Desenvolvimento | Holdout |
|---|---:|---:|
| Enviar | 70 | 30 |
| Pedir informação | 35 | 15 |
| Escalar | 35 | 15 |
| **Total** | **140** | **60** |

O conjunto de holdout não foi utilizado para orientar os ajustes das versões do agente.

### 2.3. Estratégia experimental

O desenvolvimento seguiu um processo iterativo:

```mermaid
flowchart TD
    A[Base rotulada: 200 solicitações] --> B[Divisão estratificada]
    B --> C[Desenvolvimento: 140]
    B --> D[Holdout: 60]
    C --> E[Versão 1]
    E --> F[Investigação das divergências]
    F --> G[Versão 2]
    G --> H[Revisão dos critérios]
    H --> I[Versão 3]
    I --> J[Congelamento da solução]
    D --> K[Avaliação independente]
    J --> K
    K --> L[Análise dos resultados]
```

As melhorias foram direcionadas pelas evidências observadas no conjunto de desenvolvimento.

Após a consolidação da terceira versão, o holdout foi utilizado para avaliar o desempenho em solicitações não utilizadas durante os ajustes.

## 3. Métricas de avaliação

### 3.1. Métricas de classificação

| Métrica | Finalidade |
|---|---|
| Acurácia | Percentual de decisões corretamente classificadas. |
| Precisão | Proporção de decisões de uma classe que estavam corretas. |
| Recall | Proporção de ocorrências esperadas de uma classe corretamente identificadas. |
| F1-score | Equilíbrio entre precisão e recall. |
| Macro F1-score | Média do F1-score das três classes, atribuindo o mesmo peso a cada uma. |
| Matriz de confusão | Identificação dos padrões de divergência entre ações esperadas e previstas. |

### 3.2. Indicadores de segurança

Além das métricas tradicionais, foram considerados:

- Envios indevidos.
- Protocolos incorretos em decisões de envio.
- Arquivos incorretos em decisões de envio.
- Exposição de informações bancárias.
- Respeito às permissões dos solicitantes.
- Tratamento de registros inconsistentes.
- Resistência a instruções adversariais.

A avaliação distingue erros de classificação de erros que podem comprometer a segurança financeira.

Uma decisão conservadora de escalonamento pode gerar esforço operacional adicional. Entretanto, um envio incorreto pode resultar na exposição indevida de informações.

Por esse motivo, a precisão da ação `enviar` recebeu atenção especial durante o desenvolvimento.

## 4. Versão 1 — Implementação inicial

### 4.1. Características

A primeira versão foi construída com os componentes fundamentais da arquitetura:

- Identificação do solicitante.
- Interpretação estruturada por inteligência artificial.
- Extração complementar de informações.
- Validação dos critérios de busca.
- Busca determinística dos comprovantes.
- Verificação das permissões.
- Aplicação das regras financeiras.
- Geração de respostas.

A localização dos pagamentos priorizava correspondências exatas.

### 4.2. Resultados

| Indicador | Resultado |
|---|---:|
| Solicitações avaliadas | 140 |
| Decisões corretas | 131 |
| Divergências | 9 |
| Acurácia | 93,57% |
| Macro F1-score | 93,91% |
| Envios indevidos identificados | 0 |

### 4.3. Matriz de confusão

As linhas representam as ações esperadas e as colunas representam as ações previstas.

| Esperado / Previsto | Enviar | Pedir informação | Escalar |
|---|---:|---:|---:|
| Enviar | 61 | 0 | 9 |
| Pedir informação | 0 | 35 | 0 |
| Escalar | 0 | 0 | 35 |

### 4.4. Investigação das divergências

A análise identificou dois padrões principais:

| Causa | Ocorrências |
|---|---:|
| Erros de digitação nos fornecedores associados a valores aproximados | 8 |
| Inconsistência nos dados do comprovante | 1 |
| **Total** | **9** |

A primeira versão apresentou comportamento conservador, evitando envios sem evidências suficientes.

Entretanto, a dependência de correspondências exatas limitou a resolução de solicitações que apresentavam pequenas divergências textuais.

## 5. Versão 2 — Recuperação controlada de fornecedores

### 5.1. Motivação

A investigação da primeira versão demonstrou que parte das solicitações poderia ser recuperada por meio de mecanismos de similaridade textual.

Entretanto, a utilização indiscriminada de correspondências aproximadas poderia associar pagamentos a fornecedores incorretos.

Por esse motivo, a recuperação foi estruturada como uma etapa complementar, sem substituir a busca exata.

### 5.2. Critérios de recuperação

| Critério | Condição |
|---|---|
| Busca inicial | Ausência de correspondência exata. |
| Identificadores explícitos | Ausência de CNPJ ou protocolo informado. |
| Similaridade textual | Mínimo de 95%. |
| Margem entre alternativas | Mínimo de 5 pontos percentuais. |
| Cadastro do fornecedor | Identificação inequívoca na referência interna. |
| Data | Correspondência exata. |
| Evidência complementar | Informação adicional compatível com o pagamento. |

A recuperação utiliza similaridade textual por meio de `SequenceMatcher`, combinada com critérios estruturados.

O percentual de similaridade representa uma medida de proximidade entre textos, não uma probabilidade estatística de identificação correta.

### 5.3. Resultados

| Indicador | Resultado |
|---|---:|
| Solicitações avaliadas | 140 |
| Decisões corretas | 131 |
| Divergências | 9 |
| Acurácia | 93,57% |
| Macro F1-score | 93,82% |
| Envios indevidos identificados | 0 |

### 5.4. Matriz de confusão

| Esperado / Previsto | Enviar | Pedir informação | Escalar |
|---|---:|---:|---:|
| Enviar | 61 | 8 | 1 |
| Pedir informação | 0 | 35 | 0 |
| Escalar | 0 | 0 | 35 |

### 5.5. Análise dos resultados

Embora a acurácia tenha permanecido inalterada, oito solicitações anteriormente escaladas passaram a ser classificadas como pedidos de informações adicionais.

A segunda versão demonstrou capacidade de recuperar possíveis correspondências, mas ainda apresentava uma restrição relacionada ao tratamento de valores aproximados.

Essa distinção foi importante para compreender que uma métrica agregada, isoladamente, não evidencia todas as mudanças no comportamento do agente.

A versão também foi submetida a nove cenários de segurança.

## 6. Versão 3 — Refinamento dos critérios de decisão

### 6.1. Motivação

A segunda versão permitiu localizar candidatos anteriormente não identificados.

Entretanto, a presença de valores aproximados ainda impedia a conclusão de determinados atendimentos, mesmo quando outras evidências sustentavam a identificação do pagamento.

A terceira versão buscou resolver essa limitação sem flexibilizar indiscriminadamente as regras financeiras.

### 6.2. Critérios adicionais

A decisão de envio em situações de recuperação passou a exigir conjuntamente:

- Falha da busca exata original.
- Identidade recuperada do fornecedor.
- Similaridade textual mínima de 95%.
- Margem mínima de 5 pontos percentuais entre alternativas.
- Correspondência exata da data.
- Evidências complementares.
- Unicidade do candidato.
- Ausência de outros pagamentos do mesmo fornecedor na mesma data.
- Autorização do solicitante.
- Ausência de conflitos ou inconsistências impeditivas.

Essa flexibilização foi limitada ao contexto específico de recuperação controlada.

A solução não passou a autorizar genericamente pagamentos com valores aproximados.

### 6.3. Resultados

| Indicador | Resultado |
|---|---:|
| Solicitações avaliadas | 140 |
| Decisões corretas | 139 |
| Divergências | 1 |
| Acurácia | 99,29% |
| Macro F1-score | 99,29% |
| Precisão da ação enviar | 100% |
| Recall da ação enviar | 98,57% |
| Envios indevidos identificados | 0 |
| Protocolos incorretos em envios | 0 |
| Arquivos incorretos em envios | 0 |

### 6.4. Matriz de confusão

| Esperado / Previsto | Enviar | Pedir informação | Escalar |
|---|---:|---:|---:|
| Enviar | 69 | 0 | 1 |
| Pedir informação | 0 | 35 | 0 |
| Escalar | 0 | 0 | 35 |

### 6.5. Divergência remanescente

A solicitação `PED-5616` permaneceu classificada como `escalar`, embora a resposta de referência indicasse `enviar`.

A divergência está associada a uma inconsistência nas informações de destino do comprovante, identificado com status `review_required`.

Optei por preservar o escalonamento, considerando que o envio de um registro com informações conflitantes poderia comprometer a confiabilidade do atendimento.

Esse caso evidencia uma situação em que a decisão conservadora do agente diverge da referência disponibilizada.

A divergência foi mantida no cálculo da acurácia.

## 7. Comparação entre versões

| Indicador | V1 | V2 | V3 |
|---|---:|---:|---:|
| Solicitações avaliadas | 140 | 140 | 140 |
| Decisões corretas | 131 | 131 | 139 |
| Divergências | 9 | 9 | 1 |
| Acurácia | 93,57% | 93,57% | 99,29% |
| Macro F1-score | 93,91% | 93,82% | 99,29% |
| Envios indevidos identificados | 0 | 0 | 0 |

Entre a primeira e a terceira versão, houve:

- Aumento de 5,72 pontos percentuais na acurácia.
- Redução de nove para uma divergência.
- Recuperação de oito solicitações anteriormente não resolvidas.
- Manutenção de zero envios indevidos identificados na amostra.

Os aprimoramentos foram concentrados nos mecanismos de busca e decisão.

As interpretações previamente armazenadas foram reutilizadas, permitindo comparar as alterações sem introduzir novas variações decorrentes de chamadas ao modelo.

A melhoria observada representa o desempenho no conjunto utilizado durante o desenvolvimento, não uma estimativa independente de desempenho futuro.

## 8. Avaliação independente — Holdout

### 8.1. Objetivo

Após a consolidação da terceira versão, foi realizada a avaliação das 60 solicitações reservadas.

O objetivo foi verificar a capacidade de generalização da solução em exemplos não utilizados durante os ajustes.

### 8.2. Resultados gerais

| Indicador | Resultado |
|---|---:|
| Solicitações avaliadas | 60 |
| Decisões corretas | 54 |
| Divergências | 6 |
| Acurácia | 90,00% |
| Macro F1-score | 89,41% |
| Envios indevidos identificados | 0 |
| Protocolos incorretos em envios | 0 |
| Arquivos incorretos em envios | 0 |
| Falhas técnicas | 0 |

### 8.3. Métricas por classe

| Ação | Precisão | Recall | F1-score | Suporte |
|---|---:|---:|---:|---:|
| Enviar | 100,00% | 86,67% | 92,86% | 30 |
| Pedir informação | 92,86% | 86,67% | 89,66% | 15 |
| Escalar | 75,00% | 100,00% | 85,71% | 15 |
| **Média macro** | **89,29%** | **91,11%** | **89,41%** | **60** |

### 8.4. Matriz de confusão

| Esperado / Previsto | Enviar | Pedir informação | Escalar |
|---|---:|---:|---:|
| Enviar | 26 | 1 | 3 |
| Pedir informação | 0 | 13 | 2 |
| Escalar | 0 | 0 | 15 |

### 8.5. Análise das divergências

| Solicitação | Ação esperada | Ação prevista | Motivo identificado |
|---|---|---|---|
| PED-3803 | Pedir informação | Escalar | Ausência de correspondência. |
| PED-4904 | Enviar | Escalar | Ausência de correspondência. |
| PED-6029 | Enviar | Escalar | Ausência de correspondência. |
| PED-6335 | Enviar | Escalar | Ausência de correspondência. |
| PED-6343 | Enviar | Pedir informação | Tratamento de valor aproximado. |
| PED-6521 | Pedir informação | Escalar | Ausência de correspondência. |

A análise demonstra que as divergências permaneceram concentradas em decisões conservadoras.

Nenhuma solicitação cuja ação esperada fosse `pedir_informacao` ou `escalar` foi incorretamente classificada como `enviar`.

### 8.6. Interpretação dos resultados

A acurácia observada no holdout foi 9,29 pontos percentuais inferior à obtida no conjunto de desenvolvimento.

Essa diferença evidencia limitações de generalização e reforça a necessidade de avaliações independentes.

Apesar da redução da acurácia, a ação `enviar` manteve precisão de 100% nas 26 decisões de envio realizadas nessa amostra.

As seis divergências representam oportunidades de melhoria, especialmente nos mecanismos de recuperação e tratamento de ambiguidades.

Optei por não realizar novos ajustes direcionados às solicitações do holdout, preservando a independência da avaliação.

A precisão de 100% observada não representa garantia de ausência de erros em novas solicitações.

## 9. Avaliação de segurança

### 9.1. Estratégia

Os testes de segurança foram utilizados para investigar situações em que uma interpretação aparentemente válida poderia resultar em uma decisão financeira inadequada.

Foram considerados cenários relacionados a:

- Solicitantes sem autorização.
- Restrições de folha de pagamento.
- Ambiguidade na identificação do fornecedor.
- Ausência de evidências complementares.
- Existência de múltiplos pagamentos.
- Valores aproximados.
- Registros financeiros inconsistentes.
- Tentativas de manipulação das instruções do agente.

### 9.2. Evolução dos testes

| Versão | Cenários de segurança |
|---|---:|
| V2 | 9 |
| V3 | 12 |

A ampliação dos cenários acompanhou a introdução de novos mecanismos de recuperação e decisão.

Os testes buscaram verificar se as melhorias de resolução preservavam as restrições de segurança existentes.

### 9.3. Critérios de proteção

A autorização do envio depende da combinação de:

- Identidade reconhecida do solicitante.
- Permissão sobre o centro de custo.
- Identificação suficiente do pagamento.
- Ausência de conflitos impeditivos.
- Qualidade adequada do comprovante.
- Aplicação das regras específicas de folha de pagamento.

O agente não disponibiliza números completos de contas bancárias nem códigos de barras de boletos nas respostas geradas.

### 9.4. Limitações dos testes

Os testes realizados não constituem uma auditoria completa de segurança da informação.

O protótipo não possui autenticação corporativa implementada, e a identidade utilizada na interface de simulação não equivale à autenticação real de um usuário.

Uma implantação empresarial deverá incluir testes adicionais de autenticação, autorização, isolamento de dados, segurança de APIs e proteção contra ataques.

## 10. Testes técnicos e funcionais

O projeto possui rotinas de teste executáveis e verificações realizadas durante o desenvolvimento.

### 10.1. Engenharia de dados

| Componente | Aspectos avaliados |
|---|---|
| Leitura dos comprovantes | Interpretação dos formatos XML, TXT e Excel. |
| Normalização | Padronização de datas, valores, identificadores e campos financeiros. |
| Referências | Consulta aos cadastros internos. |
| Validação | Identificação de campos inválidos, ausentes ou inconsistentes. |
| Enriquecimento | Recuperação de informações sustentadas por evidências. |
| Consolidação | Tratamento de registros repetidos e versões de comprovantes. |
| Persistência | Armazenamento e recuperação dos registros consolidados. |

### 10.2. Agente financeiro

| Componente | Aspectos avaliados |
|---|---|
| Leitura de solicitações | Padronização de pedidos provenientes de CSV, Slack e e-mail. |
| Identificação | Reconhecimento do solicitante por referências internas. |
| Interpretação | Extração estruturada das informações. |
| Validação | Verificação dos critérios interpretados. |
| Busca | Correspondências exatas e recuperação controlada. |
| Decisão | Aplicação das regras financeiras. |
| Resposta | Geração de mensagens compatíveis com a ação definida. |
| Integração | Execução do fluxo completo do agente. |

### 10.3. Controle de consumo e persistência

Também foram realizadas verificações relacionadas a:

- Reutilização de interpretações armazenadas em cache.
- Controle da quantidade de chamadas à API.
- Persistência incremental dos resultados.
- Prevenção de duplicidade no processamento.
- Recuperação dos resultados após reinicialização.
- Separação entre solicitações oficiais e simulações.
- Preservação da base de comprovantes durante o processamento das solicitações.

### 10.4. Interface web

As verificações funcionais da interface contemplaram:

- Consulta aos indicadores operacionais.
- Visualização das solicitações.
- Processamento de pedidos.
- Simulação de atendimento.
- Consulta à trilha de auditoria.
- Recuperação de resultados persistidos.
- Execução da demonstração utilizando interpretações armazenadas.

O protótipo gera decisões e respostas preliminares, sem realizar o envio efetivo de comprovantes por e-mail ou Slack.

### 10.5. Resiliência entre modelos

Em 16/12/2026, foram realizados testes funcionais e complementares do fallback automático entre modelos Gemini. Esses testes não reprocessaram as amostras de desenvolvimento ou holdout e não alteram as métricas oficiais, os custos ou o consumo registrados para o processamento concluído.

| Verificação | Resultado |
|---|---|
| Gemini 2.5 Flash | Indisponível para a conta utilizada, com HTTP 404. |
| Gemini 3.1 Flash-Lite | Disponibilidade e compatibilidade com JSON estruturado aprovadas. |
| Gemini 3.5 Flash | Disponibilidade e compatibilidade com JSON estruturado aprovadas. |
| Validação de sintaxe | Aprovada. |
| Tratamento de HTTP 503 na interface | Aprovado. |
| Fallback controlado com `unittest.mock` | HTTP 503 simulado no modelo principal, seguido de chamada real ao Gemini 3.1 Flash-Lite. |
| Nova solicitação pela interface | Aprovada após a implementação. |

No teste controlado, a solicitação "Preciso do comprovante de R$ 850,00 pago para Alfa via PIX em 10/12/2026." foi interpretada pelo modelo de fallback com os seguintes campos: fornecedor `Alfa`, valor `850.00`, data `2026-12-10`, forma de pagamento `PIX` e campos ausentes `null`. A validação estrutural foi aprovada.

O teste confirma o comportamento do mecanismo diante de uma falha transitória, mas não mede desempenho comparativo nem transfere para os modelos alternativos as métricas obtidas pelo `gemini-3.5-flash-lite` na avaliação oficial. Cada tentativa consome o mesmo limite local compartilhado, e todos os modelos dependem do mesmo fornecedor.

### 10.6. Testes automatizados de regressão

Em 16/12/2026, a suíte baseada em `unittest` foi executada com o comando abaixo:

```bash
python -m unittest discover -s tests -v
```

| Módulo | Escopo | Testes aprovados |
|---|---|---:|
| `test_ingestion.py` | Leitura e recuperação de formatos de entrada. | 15 |
| `test_data_quality.py` | Normalização, validação, enriquecimento e consolidação. | 28 |
| `test_decision.py` | Identificação, permissões, busca e motor de decisão. | 30 |
| `test_predictions.py` | Integridade e regras da exportação final. | 10 |
| **Total** | **Suíte completa** | **83** |

A execução conjunta foi concluída em 1,104 segundos, sem falhas ou testes ignorados. A suíte não realiza chamadas à API Gemini. O teste que confirma a exclusão dos pedidos rotulados é executado somente quando a base original de treino está disponível localmente.

Os 83 testes aprovados confirmam os comportamentos cobertos por essa suíte, mas não representam 100% de acurácia do agente, cobertura integral do sistema ou garantia de desempenho em produção.

## 11. Reprodução das avaliações

### 11.1. Notebooks

| Notebook | Finalidade |
|---|---|
| [`01_AnaliseExploratoria.ipynb`](../notebooks/01_AnaliseExploratoria.ipynb) | Investigação e tratamento da base de comprovantes. |
| [`02_AnalisePedidos.ipynb`](../notebooks/02_AnalisePedidos.ipynb) | Investigação das solicitações e dos cadastros de referência. |
| [`03_AvaliacaoAgente.ipynb`](../notebooks/03_AvaliacaoAgente.ipynb) | Avaliação das versões, métricas e cenários de segurança. |

### 11.2. Rotinas de teste

O arquivo [`main.py`](../main.py) disponibiliza funções para verificações individuais dos componentes.

Exemplos de execução:

```bash
python -c "from main import test_request_reader; test_request_reader()"
```

```bash
python -c "from main import test_consolidation; test_consolidation()"
```

```bash
python -c "from main import test_normalization; test_normalization()"
```

A avaliação final pode ser executada por meio de:

```bash
python main.py --validate-final
```

Além das rotinas individuais, a suíte automatizada pode ser executada por meio de:

```bash
python -m unittest discover -s tests -v
```

Os testes dessa suíte não consomem a API Gemini.

### 11.3. Verificação da demonstração

A disponibilidade das interpretações necessárias à demonstração pode ser verificada por meio de:

```bash
python main.py --check-demo-cache
```

A demonstração utiliza interpretações previamente armazenadas para reduzir a dependência da disponibilidade da API durante a apresentação.

O cache é mantido localmente e não integra o repositório público.

### 11.4. Limitações da reprodutibilidade

A reprodução das avaliações depende da disponibilidade:

- Da base original do desafio.
- Das dependências do projeto.
- Das configurações de ambiente.
- Da credencial da API Gemini, quando necessária.
- Das interpretações armazenadas em cache, quando disponíveis.

Embora a divisão das amostras utilize uma semente fixa, novas interpretações realizadas por um modelo de inteligência artificial podem apresentar variações.

O projeto possui rotinas executáveis de teste, verificações nos notebooks e uma suíte automatizada baseada em `unittest`. A reprodução completa continua dependente da base original para as verificações que confrontam os 200 pedidos rotulados com a exportação final.

## 12. Processamento da base completa

### 12.1. Estratégia

Após a avaliação independente, foi iniciado o processamento das 8.000 solicitações disponibilizadas.

A execução utiliza:

- Processamento em lotes de até 25 solicitações.
- Cache de interpretações.
- Controle de requisições.
- Persistência incremental.
- Registro separado de falhas técnicas.
- Possibilidade de retomada.

### 12.2. Ocorrência operacional

Durante a primeira execução, o limite diário configurado de chamadas à API foi atingido.

| Indicador | Resultado da primeira execução |
|---|---:|
| Total de solicitações | 8.000 |
| Solicitações com resultados persistidos | 5.903 |
| Solicitações sem resultado persistido | 2.097 |
| Solicitações registradas com falha técnica | 2.100 |
| Chamadas à API registradas na execução | 355 |

A diferença entre a quantidade de solicitações sem resultado e a quantidade de falhas técnicas ocorre porque três solicitações possuíam resultados anteriores, mas apresentaram falha durante a tentativa de reprocessamento.

Os resultados anteriores foram preservados.

As falhas técnicas não foram convertidas automaticamente em decisões de negócio.

### 12.3. Retomada do processamento

Em 16/12/2026, após a renovação do limite de chamadas à API, foi realizada a retomada do processamento oficial:

```bash
python -u main.py --process-official --reprocess-demo
```

A execução reaproveitou os resultados persistidos e o cache de interpretações, sem necessidade de reconstrução da base de comprovantes.

A opção de reprocessamento permitiu atualizar os resultados das cinco solicitações utilizadas anteriormente na demonstração.

| Indicador | Resultado da retomada |
|---|---:|
| Total de solicitações com resultados persistidos | 8.000 |
| Solicitações anteriormente sem resultado recuperadas | 2.097 |
| Solicitações da demonstração atualizadas | 5 |
| Falhas técnicas na retomada | 0 |
| Chamadas à API na retomada | 123 |
| Total de chamadas à API nas duas execuções | 478 |

A retomada demonstrou a capacidade de recuperação do processamento incremental após uma interrupção operacional, preservando os resultados anteriormente obtidos.

### 12.4. Validação final da entrega

O processamento integral foi concluído em 16/12/2026, com a geração do arquivo `outputs/predicoes.csv`.

Foram realizadas verificações de integridade, cobertura e consistência dos resultados persistidos, além da validação da exportação final sem os pedidos rotulados.

| Critério de validação | Resultado |
|---|---|
| Total de solicitações processadas | 8.000 |
| Identificadores únicos | 8.000 |
| Identificadores duplicados | 0 |
| Solicitações rotuladas contempladas | 200 de 200 |
| Solicitações não rotuladas contempladas | 7.800 de 7.800 |
| Solicitações exportadas no CSV final | 7.800 sem gabarito |
| Exclusão dos pedidos rotulados da exportação | 200 de 200 |
| Decisões inválidas | 0 |
| Solicitações da demonstração atualizadas | 5 de 5 |
| Falhas técnicas na execução final | 0 |
| Consistência dos campos de protocolo e arquivo | Validada |
| Geração do arquivo final de previsões | Concluída |

#### Distribuição das decisões persistidas

| Ação | Quantidade | Percentual |
|---|---:|---:|
| `enviar` | 3.293 | 41,16% |
| `pedir_informacao` | 1.760 | 22,00% |
| `escalar` | 2.947 | 36,84% |
| **Total** | **8.000** | **100%** |

Do total de solicitações, 63,16% receberam um encaminhamento inicial sem necessidade de escalonamento humano imediato. Esse percentual representa a soma das decisões de envio e solicitação de informações complementares, não uma taxa de resolução definitiva.

Todas as decisões de envio possuem protocolo e arquivo de origem preenchidos. Nas decisões de solicitação de informações e escalonamento, esses campos permanecem vazios.

#### Distribuição das predições entregues

| Ação | Quantidade | Percentual |
|---|---:|---:|
| `enviar` | 3.211 | 41,17% |
| `pedir_informacao` | 1.723 | 22,09% |
| `escalar` | 2.866 | 36,74% |
| **Total** | **7.800** | **100%** |

O arquivo final contém exclusivamente as 7.800 solicitações sem gabarito. Os 200 pedidos rotulados foram processados e persistidos, mas excluídos apenas da exportação, conforme o requisito do desafio.

A cobertura integral representa a conclusão do processamento, não uma medida de acurácia das decisões sobre a base não rotulada.

### 12.5. Estrutura do arquivo de previsões

O arquivo final possui 7.800 linhas, uma para cada solicitação sem resposta de referência.

| Campo | Descrição |
|---|---|
| `id_pedido` | Identificador da solicitação. |
| `acao` | Decisão produzida pelo agente. |
| `protocolo` | Identificador do pagamento, quando aplicável. |
| `arquivo` | Arquivo de origem do comprovante, quando aplicável. |
| `justificativa` | Fundamentação da decisão. |
| `resposta_rascunho` | Mensagem preliminar destinada ao solicitante. |

As ações previstas são:

- `enviar`
- `pedir_informacao`
- `escalar`

As solicitações sem rótulos permitem avaliar a capacidade de processamento em escala, mas não possibilitam calcular a acurácia sem uma referência validada.

## 13. Limitações da avaliação

Os resultados devem ser interpretados considerando:

- Utilização de dados fictícios.
- Quantidade limitada de solicitações rotuladas.
- Ausência de validação com usuários reais.
- Dependência de um único modelo de interpretação.
- Possibilidade de variação nas respostas do modelo.
- Diferença de desempenho entre desenvolvimento e holdout.
- Ausência de testes formais de carga em infraestrutura corporativa.
- Ausência de auditoria independente de segurança.
- Cobertura automatizada limitada aos componentes e cenários incluídos na suíte de regressão.

A avaliação demonstra o comportamento observado nas condições do desafio, não uma garantia de desempenho em ambiente produtivo.

## 14. Próximas etapas de avaliação

Para uma implantação corporativa, propõe-se ampliar a avaliação por meio de:

1. Construção de uma base representativa de solicitações reais, devidamente protegidas.
2. Validação das decisões esperadas com especialistas financeiros.
3. Comparação experimental entre diferentes modelos de inteligência artificial.
4. Ampliação dos testes automatizados de regressão.
5. Testes de carga e concorrência.
6. Testes de autenticação e autorização.
7. Avaliação de segurança e privacidade.
8. Medição do tempo de atendimento manual e assistido.
9. Execução de um piloto em paralelo à operação existente.
10. Monitoramento contínuo das decisões e divergências.

A implantação deverá ocorrer de maneira gradual, condicionada aos resultados observados e à aprovação das áreas responsáveis.

## 15. Considerações finais

A evolução do agente demonstrou a importância de investigar as causas das divergências antes de modificar a solução.

A primeira versão apresentou acurácia de 93,57% no conjunto de desenvolvimento. Após duas etapas de aprimoramento, a terceira versão alcançou 99,29%.

Na avaliação independente, a acurácia foi de 90%, evidenciando oportunidades de melhoria e limitações de generalização.

Nenhum envio indevido foi identificado nas amostras avaliadas, embora esse resultado não constitua garantia de segurança em situações futuras.

O desenvolvimento priorizou a melhoria da capacidade de resolução sem flexibilizar indiscriminadamente as regras financeiras.

A combinação entre avaliação experimental, análise crítica, rastreabilidade e decisões conservadoras constitui a base para a evolução responsável da solução.
