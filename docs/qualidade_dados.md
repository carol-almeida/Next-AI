# Relatório de qualidade e engenharia de dados

[Voltar ao README](../README.md)

## 1. Objetivo

Este documento apresenta a análise de qualidade dos dados disponibilizados no desafio, os problemas identificados, as estratégias de tratamento adotadas e os resultados obtidos durante a preparação das bases utilizadas pelo agente de atendimento financeiro.

A engenharia de dados foi considerada uma etapa fundamental para a construção da solução, uma vez que a confiabilidade das decisões depende diretamente da qualidade das informações consultadas.

O tratamento foi orientado pelos seguintes princípios:

- Preservação das informações originais.
- Recuperação fundamentada em evidências.
- Padronização dos diferentes formatos.
- Identificação de inconsistências.
- Rastreabilidade das transformações.
- Prevenção de associações incorretas.
- Segurança das decisões financeiras.

O objetivo não foi produzir uma base artificialmente livre de inconsistências, mas construir uma estrutura confiável, capaz de identificar suas próprias limitações.

## 2. Caracterização das bases

### 2.1. Comprovantes financeiros

A base original contém 175 arquivos distribuídos entre três formatos.

| Formato | Arquivos |
|---|---:|
| XML | 100 |
| TXT | 50 |
| Excel | 25 |
| **Total** | **175** |

Os arquivos apresentam diferentes estruturas, nomenclaturas, padrões de preenchimento e formas de representação das informações financeiras.

### 2.2. Solicitações financeiras

| Canal | Solicitações | Participação |
|---|---:|---:|
| CSV | 3.000 | 37,5% |
| Slack | 3.000 | 37,5% |
| E-mail | 2.000 | 25,0% |
| **Total** | **8.000** | **100%** |

As solicitações apresentam diferentes níveis de estruturação, incluindo linguagem informal, abreviações, erros de digitação, referências temporais relativas e informações incompletas.

### 2.3. Cadastros de referência

| Cadastro | Quantidade |
|---|---:|
| Centros de custo | 54 |
| Fornecedores | 1.805 |
| Solicitantes | 24 |
| Áreas organizacionais | 8 |

Os cadastros foram utilizados como referências internas para identificação, validação, recuperação de informações e aplicação das regras de autorização.

### 2.4. Base rotulada

A base de avaliação contém 200 solicitações com decisões de referência.

Essas informações foram utilizadas exclusivamente para avaliação e desenvolvimento experimental do agente, não como fonte de consulta durante a identificação dos pagamentos.

## 3. Estratégia de tratamento

Antes de iniciar a integração com o modelo de inteligência artificial, priorizei a investigação dos arquivos e a compreensão dos problemas estruturais da base.

A preparação dos dados foi organizada em etapas independentes.

```mermaid
flowchart TD
    A[Arquivos originais] --> B[Leitura por formato]
    B --> C[Identificação de registros e metadados]
    C --> D[Recuperação estrutural]
    D --> E[Normalização]
    E --> F[Validação inicial]
    G[Cadastros internos] --> F
    F --> H[Enriquecimento controlado]
    G --> H
    H --> I[Revalidação]
    I --> J[Consolidação]
    J --> K[Persistência em SQLite]
    K --> L[Consulta pelo agente financeiro]
```

A separação das etapas permite identificar a origem dos problemas, acompanhar as transformações realizadas e evitar que diferentes tipos de inconsistência sejam tratados como equivalentes.

## 4. Leitura e recuperação estrutural

### 4.1. Resultado geral da extração

A leitura inicial identificou 150.213 registros, incluindo informações auxiliares e metadados.

| Classificação | Quantidade |
|---|---:|
| Registros identificados originalmente | 149.344 |
| Registros recuperados estruturalmente | 583 |
| Registros rejeitados | 73 |
| Metadados | 213 |
| **Total identificado** | **150.213** |

Após a exclusão dos metadados, foram identificados 150.000 registros candidatos a comprovantes financeiros.

| Indicador | Resultado |
|---|---:|
| Registros candidatos | 150.000 |
| Registros extraídos com sucesso | 149.927 |
| Registros rejeitados | 73 |
| Taxa de aproveitamento estrutural | 99,9513% |

A taxa de aproveitamento estrutural indica a capacidade de leitura dos registros, não sua validade financeira.

Um registro extraído com sucesso ainda pode apresentar informações ausentes, inválidas ou conflitantes.

### 4.2. Arquivos XML

Os arquivos XML apresentam duas estruturas principais de representação dos pagamentos, com diferenças na utilização de elementos, atributos e nomenclaturas.

Foram identificados problemas como:

- Caracteres especiais sem escape adequado.
- Inconsistências na estrutura das tags.
- Registros com fechamento ausente.
- Arquivos que não permitiam interpretação integral por mecanismos convencionais de leitura XML.

A estratégia adotada priorizou a leitura convencional. Quando necessário, foram utilizados mecanismos de recuperação de registros individuais.

A recuperação foi limitada a estruturas que permitiam identificar o conteúdo sem presumir informações financeiras inexistentes.

| Indicador | Quantidade |
|---|---:|
| Registros identificados | 49.993 |
| Registros extraídos originalmente | 49.562 |
| Registros recuperados | 422 |
| Registros rejeitados | 9 |
| **Registros aproveitados** | **49.984** |

Entre os nove registros rejeitados:

- Seis apresentavam incompatibilidade entre tags.
- Três apresentavam ausência de fechamento necessário à interpretação.

Esses registros não foram reconstruídos artificialmente.

### 4.3. Arquivos TXT

Os arquivos TXT apresentam três padrões de organização.

| Layout | Arquivos |
|---|---:|
| Delimitado por pipe | 15 |
| Delimitado por ponto e vírgula | 20 |
| Largura fixa | 15 |
| **Total** | **50** |

Também foram identificadas diferenças de codificação.

| Codificação | Arquivos |
|---|---:|
| UTF-8 | 42 |
| Latin-1 | 8 |

Os principais problemas observados foram:

- Delimitadores adicionais.
- Delimitadores ausentes.
- Registros truncados.
- Cabeçalhos repetidos.
- Rodapés.
- Diferenças de codificação.
- Ausência estrutural de determinados campos.

A recuperação foi realizada somente quando a estrutura permitia identificar uma interpretação suficientemente fundamentada.

| Indicador | Quantidade |
|---|---:|
| Registros identificados | 50.024 |
| Registros extraídos originalmente | 49.774 |
| Registros recuperados | 161 |
| Registros rejeitados | 64 |
| Metadados | 25 |
| **Registros aproveitados** | **49.935** |

Os 161 registros recuperados correspondem a:

| Problema | Recuperações |
|---|---:|
| Delimitador adicional em layout pipe | 68 |
| Delimitador ausente em layout ponto e vírgula | 93 |
| **Total** | **161** |

Os 64 registros rejeitados estavam associados a linhas truncadas de largura fixa.

### 4.4. Arquivos Excel

Os 25 arquivos Excel apresentam 58 planilhas internas.

| Tipo de planilha | Quantidade |
|---|---:|
| Planilhas de pagamentos | 49 |
| Planilhas auxiliares | 9 |
| **Total** | **58** |

A análise identificou:

- Diferentes nomenclaturas de colunas.
- Cabeçalhos em posições distintas.
- Linhas auxiliares.
- Rodapés.
- Registros incompletos.
- Datas armazenadas em formatos numéricos.
- Informações distribuídas em múltiplas planilhas.

A leitura foi estruturada para reconhecer os campos financeiros independentemente das variações de nomenclatura e posição.

| Indicador | Quantidade |
|---|---:|
| Linhas analisadas | 50.305 |
| Linhas vazias desconsideradas | 109 |
| Registros extraídos | 50.196 |
| Metadados | 188 |
| Registros rejeitados estruturalmente | 0 |
| **Registros financeiros aproveitados** | **50.008** |

Embora nenhum registro financeiro tenha sido rejeitado estruturalmente, foram identificados problemas de completude.

| Classificação | Quantidade |
|---|---:|
| Registros completos | 47.851 |
| Registros incompletos com protocolo | 1.860 |
| Registros sem protocolo | 297 |
| **Total** | **50.008** |

A ausência de informações não foi interpretada como motivo automático para exclusão durante a leitura.

Os registros foram encaminhados às etapas posteriores de validação.

### 4.5. Consolidação da extração por formato

| Formato | Originais | Recuperados | Rejeitados | Aproveitados |
|---|---:|---:|---:|---:|
| XML | 49.562 | 422 | 9 | 49.984 |
| TXT | 49.774 | 161 | 64 | 49.935 |
| Excel | 50.008 | 0 | 0 | 50.008 |
| **Total** | **149.344** | **583** | **73** | **149.927** |

Os registros rejeitados foram contabilizados para preservar a transparência sobre as limitações da extração.

## 5. Normalização dos dados

### 5.1. Estrutura padronizada

Após a leitura, os registros foram convertidos para uma estrutura comum, permitindo que os diferentes formatos fossem tratados pelos mesmos mecanismos de validação e consulta.

| Campo | Descrição |
|---|---|
| `protocolo` | Identificador do pagamento. |
| `data` | Data do pagamento. |
| `valor` | Valor financeiro. |
| `favorecido` | Nome do beneficiário. |
| `cnpj` | Identificador do fornecedor. |
| `centro_custo` | Centro de custo associado. |
| `forma` | Forma de pagamento. |
| `conta_destino` | Informações de destino, quando disponíveis. |
| `via` | Versão do comprovante. |
| `descricao` | Descrição complementar. |
| `autenticacao` | Informação de autenticação do comprovante. |
| `emissao` | Data de emissão, quando disponível. |

A estrutura também preserva informações de origem, como arquivo, planilha, posição do registro e transformações realizadas.

### 5.2. Datas

Foram identificados diferentes padrões de representação de datas, incluindo:

- Datas no formato brasileiro.
- Datas no formato ISO.
- Datas compactadas.
- Datas com meses representados textualmente.
- Datas armazenadas como números seriais do Excel.

A normalização converte as datas interpretáveis para uma representação consistente.

| Classificação | Quantidade |
|---|---:|
| Datas normalizadas | 148.145 |
| Datas ausentes | 1.204 |
| Datas inválidas | 578 |
| **Total** | **149.927** |

Entre as datas normalizadas, foram identificados anos fora do período esperado.

| Ano | Quantidade |
|---|---:|
| 2016 | 151 |
| 2026 | 147.680 |
| 2027 | 163 |
| 2062 | 150 |
| 2610 | 1 |
| **Total** | **148.145** |

Embora algumas datas apresentassem indícios de erros de digitação, optei por não presumir automaticamente que deveriam pertencer ao ano de 2026.

Essas ocorrências foram preservadas e sinalizadas para análise.

### 5.3. Valores financeiros

Os valores apresentavam diferentes padrões de representação decimal, incluindo formatos brasileiros, internacionais e valores expressos em centavos.

A normalização utiliza tratamento decimal para reduzir problemas de precisão associados à representação monetária.

| Classificação | Quantidade |
|---|---:|
| Valores positivos | 148.005 |
| Valores negativos | 453 |
| Valores zerados | 323 |
| Valores ausentes | 1.146 |
| **Total** | **149.927** |

Valores negativos e zerados foram identificados como ocorrências que exigem atenção, sem alteração automática de seu conteúdo.

Na persistência, os valores monetários são representados em centavos inteiros, favorecendo comparações exatas durante as consultas.

### 5.4. CNPJs

A normalização dos identificadores contemplou:

- Remoção de caracteres de formatação.
- Tratamento de espaços.
- Padronização da representação numérica.
- Correção de ocorrências específicas da letra O utilizada no lugar do número zero.
- Identificação de comprimentos incompatíveis.

Foram realizadas 638 correções relacionadas à substituição de caracteres.

Após a normalização inicial:

| Inconsistência | Quantidade |
|---|---:|
| CNPJs ausentes | 1.716 |
| CNPJs estruturalmente inválidos | 780 |

A base utiliza identificadores fictícios. Por esse motivo, a validação não pressupõe que os CNPJs atendam aos critérios de validade cadastral de empresas reais.

A identificação dos fornecedores utiliza principalmente as referências internas disponibilizadas no desafio.

### 5.5. Nomes de fornecedores

Os nomes dos fornecedores foram tratados para reduzir diferenças relacionadas a:

- Espaços adicionais.
- Variações de maiúsculas e minúsculas.
- Acentuação.
- Caracteres de pontuação.
- Problemas de codificação.

Foram identificadas 457 ocorrências de problemas de representação textual tratados durante a normalização.

A padronização das chaves de busca não substitui indiscriminadamente os nomes originais dos registros.

### 5.6. Formas de pagamento

| Forma | Quantidade |
|---|---:|
| PIX | 74.965 |
| TED | 45.073 |
| BOL | 29.889 |
| **Total** | **149.927** |

As diferentes representações foram convertidas para os identificadores padronizados utilizados pela solução.

### 5.7. Versões dos comprovantes

| Via | Quantidade |
|---|---:|
| Primeira via | 149.427 |
| Segunda via | 500 |
| **Total** | **149.927** |

A identificação da via é utilizada posteriormente na consolidação dos pagamentos e na seleção do comprovante preferencial.

### 5.8. Campos estruturalmente indisponíveis

Determinados layouts não disponibilizam todos os campos existentes na estrutura padronizada.

Foram identificados 14.936 registros provenientes do layout de largura fixa sem disponibilidade estrutural da informação de destino.

A solução distingue campos ausentes de campos que não são fornecidos pelo próprio layout.

Essa distinção evita classificar automaticamente uma limitação do formato como erro de preenchimento.

### 5.9. Resultado da normalização

| Classificação | Quantidade |
|---|---:|
| Registros completos | 142.210 |
| Registros incompletos | 6.362 |
| Registros com erros de normalização | 1.355 |
| **Total** | **149.927** |

Essa classificação representa o resultado da normalização e não substitui a validação posterior das regras de qualidade.

## 6. Validação inicial

Após a normalização, os registros foram confrontados com os cadastros internos e os critérios de qualidade definidos.

### 6.1. Critérios de validação

| Dimensão | Verificação |
|---|---|
| Completude | Presença dos campos necessários. |
| Formato | Compatibilidade de datas, valores e identificadores. |
| Integridade referencial | Existência de fornecedores e centros de custo nos cadastros. |
| Consistência | Compatibilidade entre CNPJ e nome do fornecedor. |
| Coerência temporal | Datas de pagamento e emissão. |
| Coerência financeira | Valores negativos, zerados ou ausentes. |
| Identificação | Presença e estrutura dos protocolos. |

### 6.2. Classificação de qualidade

| Status | Significado |
|---|---|
| `valid` | Registro sem inconsistências identificadas pelos critérios de validação. |
| `warning` | Registro com ocorrências que exigem atenção. |
| `error` | Registro com inconsistências impeditivas ou informações essenciais inválidas. |

Os status representam os critérios implementados no projeto, não uma certificação externa de validade financeira.

### 6.3. Resultados iniciais

| Status | Quantidade | Participação |
|---|---:|---:|
| Válidos | 135.284 | 90,23% |
| Com alertas | 3.355 | 2,24% |
| Com erros | 11.288 | 7,53% |
| **Total** | **149.927** | **100%** |

A análise demonstrou oportunidades de recuperação fundamentada, especialmente por meio dos cadastros de fornecedores e centros de custo.

## 7. Enriquecimento e recuperação de informações

### 7.1. Estratégia adotada

Durante a investigação, considerei diferentes alternativas para recuperar informações incompletas.

A consulta a fontes externas foi discutida, mas não foi adotada devido à natureza fictícia dos dados.

A recuperação foi direcionada aos cadastros internos, considerando a consistência entre as informações disponíveis.

O enriquecimento não foi utilizado para preencher campos arbitrariamente.

### 7.2. Recuperação de fornecedores

A identificação dos fornecedores considera:

- CNPJ informado.
- Nome normalizado.
- Correspondência com o cadastro interno.
- Unicidade da identificação.
- Compatibilidade entre as evidências.

Nos casos de CNPJs incompletos, foram investigadas correspondências estruturais com os identificadores cadastrados.

A recuperação foi autorizada quando as evidências permitiam sustentar a associação.

Quando existiam indícios de correspondência, mas não evidências suficientes, o registro permaneceu sinalizado para análise.

| Resultado da identificação | Quantidade |
|---|---:|
| Confirmada | 143.810 |
| Recuperada | 2.444 |
| Sugerida | 1.723 |
| Não resolvida | 1.950 |
| **Total** | **149.927** |

Uma identificação sugerida não equivale a uma recuperação confirmada.

### 7.3. Recuperação de CNPJs

| Tipo de inconsistência | Recuperações |
|---|---:|
| CNPJ ausente | 1.688 |
| CNPJ estruturalmente inválido | 756 |
| **Total** | **2.444** |

A recuperação utiliza evidências internas e não depende da geração de identificadores por inteligência artificial.

### 7.4. Recuperação de centros de custo

Foram utilizados dois mecanismos principais:

- Consulta ao centro de custo padrão do fornecedor identificado.
- Recuperação de inconsistências de prefixo quando a correspondência com o cadastro era inequívoca.

| Estratégia | Recuperações |
|---|---:|
| Centro de custo padrão do fornecedor | 1.529 |
| Correção de prefixo | 463 |
| **Total** | **1.992** |

A utilização do centro de custo padrão também está relacionada à política de atendimento disponibilizada no desafio.

### 7.5. Resultado do enriquecimento

| Campo | Recuperações |
|---|---:|
| CNPJ | 2.444 |
| Centro de custo | 1.992 |
| **Total de campos recuperados** | **4.436** |

Esse total representa ocorrências de recuperação de campos, não necessariamente 4.436 registros distintos.

Um mesmo registro pode apresentar mais de uma informação recuperada.

## 8. Revalidação após o enriquecimento

Após a recuperação, os registros foram submetidos novamente aos critérios de qualidade.

### 8.1. Comparação dos resultados

| Status | Antes | Depois | Variação |
|---|---:|---:|---:|
| Válidos | 135.284 | 139.502 | +4.218 |
| Com alertas | 3.355 | 3.400 | +45 |
| Com erros | 11.288 | 7.025 | -4.263 |
| **Total** | **149.927** | **149.927** | **0** |

### 8.2. Indicadores de melhoria

| Indicador | Resultado |
|---|---:|
| Validade inicial | 90,23% |
| Validade após enriquecimento | 93,05% |
| Aumento da proporção de registros válidos | 2,81 pontos percentuais |
| Registros válidos adicionais | 4.218 |
| Redução líquida de registros com erros | 4.263 |
| Redução relativa de registros com erros | 37,77% |

Os resultados demonstram que o enriquecimento controlado permitiu melhorar a qualidade da base sem eliminar registros para aumentar artificialmente os indicadores.

### 8.3. Inconsistências remanescentes

| Ocorrência | Quantidade |
|---|---:|
| CNPJ ausente | 28 |
| CNPJ estruturalmente inválido | 24 |
| CNPJ não encontrado no cadastro | 1.276 |
| Centro de custo ausente | 31 |
| Centro de custo desconhecido | 2.005 |
| Data ausente | 1.204 |
| Data inválida | 578 |
| Ano fora do período esperado | 465 |
| Valor ausente | 1.146 |
| Valor negativo | 453 |
| Valor zerado | 323 |
| Protocolo ausente | 886 |
| Nome de fornecedor desconhecido | 3.673 |
| Divergência entre nome e referência | 2.345 |
| Emissão anterior ao pagamento | 12 |

As ocorrências não são mutuamente exclusivas.

Um registro pode apresentar múltiplas inconsistências, portanto a soma desses indicadores não representa a quantidade de registros com erros.

A permanência de inconsistências é uma consequência intencional da estratégia de não realizar recuperações sem evidências suficientes.

## 9. Consolidação de comprovantes

### 9.1. Identificação de pagamentos repetidos

A análise identificou:

| Indicador | Quantidade |
|---|---:|
| Registros antes da consolidação | 149.927 |
| Protocolos distintos identificados | 147.201 |
| Registros sem protocolo | 886 |
| Grupos de protocolos repetidos | 1.840 |

Os grupos repetidos apresentavam dois registros associados ao mesmo protocolo.

| Composição do grupo | Quantidade |
|---|---:|
| Duas primeiras vias | 1.340 |
| Primeira e segunda via | 500 |
| **Total** | **1.840** |

A repetição de um protocolo não foi interpretada automaticamente como duplicidade integral.

Foi necessário verificar a consistência das informações relacionadas à identidade do pagamento.

### 9.2. Critérios de identidade

A consolidação considera os seguintes campos:

- Protocolo.
- Data do pagamento.
- Valor.
- CNPJ.
- Centro de custo.
- Forma de pagamento.

Também são verificadas divergências complementares, especialmente relacionadas ao favorecido e às informações de destino.

### 9.3. Seleção da via preferencial

Quando os registros representam o mesmo pagamento, a seleção considera:

1. Prioridade da via mais recente.
2. Disponibilidade e data de emissão.
3. Qualidade das informações do registro.

Essa estratégia está alinhada à política de atendimento, que estabelece a utilização da via mais recente quando existem diferentes versões do mesmo comprovante.

### 9.4. Divergências identificadas

Entre os grupos repetidos, foram observadas:

| Tipo de divergência | Grupos |
|---|---:|
| Representação do nome do favorecido | 302 |
| Informações de destino | 298 |

As divergências de representação textual não implicam necessariamente fornecedores diferentes.

Entretanto, conflitos nas informações de destino foram considerados relevantes para a confiabilidade do comprovante.

Não foi realizada recuperação automática de informações bancárias conflitantes.

### 9.5. Resultado da consolidação

| Status | Quantidade |
|---|---:|
| `single` | 145.361 |
| `consolidated` | 1.542 |
| `missing_protocol` | 886 |
| `review_required` | 298 |
| **Total** | **148.087** |

Os status representam:

- `single`: registro sem necessidade de consolidação.
- `consolidated`: pagamento consolidado a partir de registros relacionados.
- `missing_protocol`: registro sem protocolo disponível.
- `review_required`: pagamento com divergências que exigem análise adicional.

A consolidação reduziu a quantidade de registros de 149.927 para 148.087, preservando a identificação dos registros relacionados e das respectivas origens.

### 9.6. Distribuição das vias selecionadas

| Via | Quantidade |
|---|---:|
| Primeira via | 147.587 |
| Segunda via | 500 |
| **Total** | **148.087** |

As 500 segundas vias foram preservadas como registros preferenciais nos respectivos grupos.

## 10. Qualidade da base consolidada

Após a consolidação, a base apresenta a seguinte distribuição de qualidade:

| Status de validação | Quantidade | Participação |
|---|---:|---:|
| Válidos | 137.755 | 93,02% |
| Com alertas | 3.367 | 2,27% |
| Com erros | 6.965 | 4,70% |
| **Total** | **148.087** | **100%** |

Os percentuais podem apresentar pequenas diferenças na soma devido ao arredondamento.

O status de validação e o status de consolidação representam dimensões diferentes.

Um registro pode estar estruturalmente válido e, simultaneamente, apresentar divergências entre vias que exijam revisão.

Por esse motivo, o agente considera ambas as classificações antes de autorizar uma decisão de envio.

### 10.1. Síntese da evolução da base

| Etapa | Registros |
|---|---:|
| Registros identificados, incluindo metadados | 150.213 |
| Registros candidatos a comprovantes | 150.000 |
| Registros extraídos com sucesso | 149.927 |
| Registros normalizados | 149.927 |
| Registros submetidos ao enriquecimento | 149.927 |
| Registros após consolidação | 148.087 |

A redução final decorre da exclusão de metadados, da rejeição de registros estruturalmente irrecuperáveis e da consolidação de comprovantes relacionados.

Ela não representa a exclusão indiscriminada de registros com problemas de qualidade.

## 11. Persistência e disponibilidade dos dados

### 11.1. Banco de dados

A base consolidada foi armazenada em SQLite.

A escolha considerou:

- Facilidade de execução local.
- Ausência de necessidade de infraestrutura adicional.
- Suporte a consultas estruturadas.
- Possibilidade de indexação.
- Adequação ao volume de dados do protótipo.
- Facilidade de reprodução do ambiente.

| Indicador | Resultado |
|---|---:|
| Registros financeiros persistidos | 148.087 |
| Tamanho observado da base após sua construção | Aproximadamente 337,67 MB |

O tamanho do banco pode variar após a persistência dos resultados das solicitações e outras operações.

### 11.2. Indexação

Foram utilizados índices associados aos principais critérios de busca:

- Protocolo.
- CNPJ.
- Chaves de identificação do fornecedor.
- Data.
- Valor em centavos.
- Centro de custo.

A indexação permite que o agente consulte os pagamentos sem realizar uma análise integral dos arquivos originais a cada solicitação.

### 11.3. Rastreabilidade

A persistência preserva informações como:

- Arquivo de origem.
- Planilha de origem, quando aplicável.
- Posição do registro.
- Dados normalizados.
- Informações originais preservadas.
- Transformações realizadas.
- Resultado da validação.
- Resultado da consolidação.
- Registros relacionados.

A rastreabilidade permite investigar divergências e compreender a origem das informações utilizadas nas decisões.

## 12. Qualidade das solicitações financeiras

### 12.1. Padronização dos canais

As solicitações foram convertidas para uma estrutura comum, independentemente do canal de origem.

| Campo | Finalidade |
|---|---|
| `request_id` | Identificação da solicitação. |
| `channel` | Canal de origem. |
| `requested_at` | Data e horário do pedido. |
| `requester_name` | Nome informado do solicitante. |
| `email` | Identificação por e-mail, quando disponível. |
| `slack_id` | Identificação no Slack, quando disponível. |
| `declared_area` | Área declarada, quando disponível. |
| `subject` | Assunto, quando disponível. |
| `text` | Conteúdo da solicitação. |
| `source_file` | Arquivo de origem. |

A padronização permite que o agente utilize o mesmo fluxo de interpretação e decisão para os três canais.

### 12.2. Identificação dos solicitantes

A identificação utiliza os cadastros internos, priorizando identificadores específicos de cada canal.

| Método | Solicitações identificadas |
|---|---:|
| E-mail | 5.000 |
| Identificador do Slack | 3.000 |
| **Total** | **8.000** |

Todas as solicitações disponibilizadas puderam ser associadas aos solicitantes cadastrados.

Esse resultado corresponde à identificação dentro da base fictícia, não à autenticação real dos usuários.

A autenticação corporativa deverá ser implementada em uma eventual evolução para produção.

### 12.3. Distribuição por área

| Área | Solicitações | Participação |
|---|---:|---:|
| Marketing | 1.362 | 17,03% |
| Tecnologia | 1.262 | 15,78% |
| Comercial | 1.216 | 15,20% |
| Recursos Humanos | 1.091 | 13,64% |
| Jurídico | 1.002 | 12,53% |
| Produtos | 970 | 12,13% |
| Facilities | 927 | 11,59% |
| Finanças | 170 | 2,13% |
| **Total** | **8.000** | **100%** |

A distribuição demonstra que o processo de atendimento financeiro envolve diferentes áreas organizacionais.

Por esse motivo, a solução foi concebida considerando tanto a operação financeira quanto a experiência dos solicitantes.

### 12.4. Desafios semânticos

Diferentemente dos comprovantes, parte significativa das dificuldades relacionadas às solicitações não é exclusivamente estrutural.

Foram identificados desafios como:

- Nomes de fornecedores com erros de digitação.
- Informações financeiras aproximadas.
- Datas relativas.
- Ausência de identificadores.
- Referências incompletas.
- Abreviações.
- Linguagem informal.
- Ambiguidade na identificação dos pagamentos.

Essas características fundamentaram a utilização de inteligência artificial para interpretação de linguagem natural.

A interpretação semântica complementa a engenharia de dados, mas não substitui as validações determinísticas.

## 13. Impacto da qualidade dos dados nas decisões

A qualidade da base financeira é utilizada diretamente durante o processo de decisão.

| Situação | Tratamento |
|---|---|
| Registro identificado e autorizado | Avaliação dos demais critérios para envio. |
| Informações insuficientes | Solicitação de esclarecimento, quando aplicável. |
| Múltiplos pagamentos compatíveis | Solicitação de informação adicional, quando aplicável. |
| Ausência de correspondência | Escalonamento. |
| Registro com erro impeditivo | Escalonamento. |
| Protocolo ausente | Escalonamento quando o registro é candidato ao envio. |
| Conflito entre comprovantes | Escalonamento. |
| Solicitante sem autorização | Escalonamento. |

O agente não utiliza a qualidade dos dados exclusivamente como indicador analítico.

As classificações influenciam diretamente a possibilidade de concluir uma solicitação.

### 13.1. Exemplo de aplicação

Durante a avaliação experimental, a solicitação `PED-5616` apresentou uma divergência entre a decisão do agente e a resposta de referência.

O comprovante associado possuía inconsistência nas informações de destino, com status `review_required`.

Apesar de a referência indicar envio, o agente manteve o escalonamento.

Essa decisão evidencia a utilização prática dos mecanismos de qualidade na proteção do processo financeiro.

O caso está detalhado em [Testes e avaliação do agente](testes_avaliacao.md).

## 14. Indicadores de qualidade

A solução permite acompanhar indicadores relacionados à qualidade da base financeira.

| Dimensão | Indicador |
|---|---|
| Extração | Taxa de aproveitamento dos registros. |
| Recuperação estrutural | Quantidade de registros recuperados. |
| Completude | Ocorrências de campos ausentes. |
| Consistência | Divergências entre campos relacionados. |
| Integridade referencial | Compatibilidade com os cadastros internos. |
| Enriquecimento | Quantidade de informações recuperadas. |
| Validação | Distribuição dos status de qualidade. |
| Consolidação | Quantidade de pagamentos consolidados. |
| Revisão | Registros com conflitos que exigem análise. |

Esses indicadores podem apoiar a identificação de problemas recorrentes nas fontes financeiras.

Em uma implantação corporativa, sua evolução permitiria investigar quais sistemas, processos ou etapas de preenchimento contribuem para a geração das inconsistências.

O protótipo disponibiliza uma área de visualização da qualidade dos dados. Parte dos indicadores apresentados nessa área corresponde aos resultados consolidados da análise exploratória, não a um monitoramento dinâmico de novas cargas.

## 15. Recomendações para evolução da qualidade

Com base nos problemas identificados, foram estabelecidas recomendações para uma eventual implantação corporativa.

| Problema identificado | Recomendação |
|---|---|
| Diversidade de layouts | Padronizar contratos de dados e estruturas de integração. |
| Campos essenciais ausentes | Estabelecer validações obrigatórias na origem. |
| CNPJs inconsistentes | Integrar a validação com o cadastro corporativo de fornecedores. |
| Centros de custo desconhecidos | Sincronizar referências com os sistemas financeiros. |
| Datas inválidas ou atípicas | Implementar controles de formato e coerência temporal. |
| Valores inconsistentes | Estabelecer regras de validação conforme a natureza da transação. |
| Protocolos ausentes | Garantir identificadores únicos na origem. |
| Comprovantes repetidos | Implementar controle formal de versionamento. |
| Divergências bancárias | Estabelecer processos de revisão e reconciliação. |
| Solicitações incompletas | Disponibilizar orientações e mecanismos de coleta estruturada. |

A resolução dos problemas na origem tende a reduzir a necessidade de recuperação posterior e a melhorar a confiabilidade do atendimento.

Essas recomendações representam propostas de evolução, não funcionalidades implementadas nos sistemas corporativos do Grupo OLX.

## 16. Limitações

A análise deve ser interpretada considerando:

- Natureza fictícia dos dados.
- Ausência de acesso aos sistemas financeiros reais.
- Dependência dos cadastros de referência disponibilizados.
- Impossibilidade de recuperar informações sem evidências suficientes.
- Ausência de validação externa dos pagamentos.
- Ausência de reconciliação com instituições financeiras.
- Existência de registros estruturalmente irrecuperáveis.
- Existência de inconsistências que exigem análise humana.
- Ausência de monitoramento contínuo de novas cargas em produção.

A classificação de qualidade representa os critérios implementados no protótipo e não substitui processos formais de auditoria financeira.

## 17. Reprodutibilidade

A análise exploratória e a investigação dos dados encontram-se nos seguintes notebooks:

- [`01_AnaliseExploratoria.ipynb`](../notebooks/01_AnaliseExploratoria.ipynb)
- [`02_AnalisePedidos.ipynb`](../notebooks/02_AnalisePedidos.ipynb)

Os componentes responsáveis pelo tratamento encontram-se no diretório [`src`](../src/).

| Módulo | Responsabilidade |
|---|---|
| `readers.py` | Leitura e recuperação estrutural. |
| `normalizer.py` | Padronização das informações. |
| `references.py` | Organização dos cadastros internos. |
| `validator.py` | Validação da qualidade. |
| `enrichment.py` | Recuperação fundamentada de informações. |
| `consolidator.py` | Consolidação dos comprovantes. |
| `storage.py` | Persistência e consulta dos dados. |
| `request_reader.py` | Leitura das solicitações. |
| `requester.py` | Identificação dos solicitantes. |

A construção da base financeira pode ser realizada por meio do comando:

```bash
python -c "from main import build_payment_database; build_payment_database()"
```

A execução pressupõe que os arquivos originais estejam disponíveis na estrutura esperada pelo projeto.

**Atenção:** a reconstrução da base substitui o banco de dados existente e pode remover resultados de solicitações anteriormente processadas. Não deve ser executada para retomar um processamento interrompido.

## 18. Considerações finais

A análise de qualidade demonstrou que a construção de um agente financeiro confiável exige mais do que a interpretação de solicitações por inteligência artificial.

Dos 150.000 registros candidatos a comprovantes, 149.927 foram extraídos com sucesso, incluindo 583 recuperações estruturais.

O enriquecimento fundamentado permitiu recuperar 4.436 campos e aumentar a quantidade de registros classificados como válidos em 4.218 ocorrências.

Após a consolidação, foram disponibilizados 148.087 registros financeiros para consulta pelo agente.

As inconsistências remanescentes foram preservadas e classificadas, permitindo que a solução reconheça situações nas quais não existem evidências suficientes para concluir um atendimento.

A estratégia adotada priorizou a integridade dos dados, a rastreabilidade e a segurança das decisões.

A engenharia de dados constitui, portanto, uma das principais bases de confiabilidade da solução desenvolvida.