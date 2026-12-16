# Estimativa de custos, viabilidade econômica e estratégia tecnológica

[Voltar ao README](../README.md)

## 1. Objetivo

Este documento apresenta uma análise preliminar da viabilidade econômica e tecnológica do Next AI | Finance Intelligence, considerando os custos de desenvolvimento do protótipo, alternativas para implantação corporativa e potenciais benefícios operacionais.

A análise busca avaliar não apenas o custo da inteligência artificial, mas também sua contribuição para a eficiência operacional, a segurança das informações e a sustentabilidade da solução.

As estimativas utilizam referências públicas de mercado e premissas de planejamento, não representando informações internas do Grupo OLX.

## 2. Custos durante o desafio

O protótipo foi desenvolvido utilizando recursos locais, tecnologias de código aberto e a modalidade gratuita da API Gemini.

| Recurso | Custo incremental |
|---|---:|
| API Gemini | R$ 0,00 |
| Hospedagem local | R$ 0,00 |
| Banco de dados SQLite | R$ 0,00 |
| Bibliotecas utilizadas | R$ 0,00 |
| Infraestrutura adicional | R$ 0,00 |
| **Total incremental direto** | **R$ 0,00** |

O desenvolvimento também utilizou ferramentas de inteligência artificial e assinaturas previamente disponíveis.

O custo incremental direto não contempla horas de desenvolvimento, equipamentos, energia elétrica ou assinaturas existentes.

## 3. Escolha tecnológica do protótipo

A utilização do Gemini 3.5 Flash-Lite durante o desafio considerou:

- Facilidade de integração com a API.
- Disponibilidade de uma modalidade gratuita.
- Adequação à interpretação de linguagem natural.
- Suporte à geração de informações estruturadas.
- Possibilidade de processamento em lotes.
- Prazo disponível para desenvolvimento.

Essa escolha permitiu concentrar esforços na engenharia de dados, nas regras de negócio, na segurança e na avaliação do agente.

Entretanto, as restrições do desafio não representam necessariamente as condições de uma implantação empresarial.

Em um ambiente corporativo, a seleção tecnológica deverá considerar os requisitos reais da operação, a infraestrutura existente, os contratos disponíveis e as políticas de segurança da organização.

## 4. Avaliação estratégica de fornecedores

A escolha definitiva do modelo de inteligência artificial não deverá estar condicionada ao fornecedor utilizado durante o desenvolvimento do protótipo.

### 4.1. Alternativas de mercado

| Fornecedor | Família de modelos | Aplicação potencial |
|---|---|---|
| Google | Gemini Flash-Lite | Extração estruturada e classificação em escala |
| Google | Gemini Flash | Interpretação contextual e ambiguidades |
| OpenAI | GPT — modelos compactos | Extração, classificação e processamento em escala |
| OpenAI | GPT — modelos avançados | Interpretação de solicitações complexas |
| Anthropic | Claude Haiku | Extração e classificação em escala |
| Anthropic | Claude Sonnet | Compreensão contextual e tratamento de ambiguidades |

As aplicações apresentadas representam hipóteses de adequação tecnológica, não resultados de testes comparativos realizados neste projeto.

### 4.2. Adequação ao problema

A inteligência artificial possui uma responsabilidade específica na arquitetura: interpretar solicitações financeiras em linguagem natural e convertê-las em informações estruturadas.

A localização dos comprovantes, a validação das permissões e a decisão final permanecem sob responsabilidade de mecanismos determinísticos.

Consequentemente, a utilização do modelo mais avançado disponível não é necessariamente a alternativa mais eficiente.

Um modelo compacto poderá apresentar desempenho suficiente para a interpretação das solicitações, enquanto modelos mais avançados poderão ser considerados para situações de maior complexidade.

Essa hipótese deverá ser validada experimentalmente.

### 4.3. Matriz de seleção tecnológica

Propõe-se uma avaliação multicritério para apoiar a seleção do fornecedor.

| Critério | Peso proposto |
|---|---:|
| Qualidade e precisão da interpretação | 30% |
| Segurança e privacidade | 30% |
| Custo operacional | 15% |
| Latência e disponibilidade | 10% |
| Integração corporativa | 10% |
| Manutenção e evolução | 5% |
| **Total** | **100%** |

Os pesos constituem uma proposta inicial e deverão ser validados com as áreas financeira, tecnológica e de segurança da informação.

Segurança, conformidade e proteção de dados constituem requisitos eliminatórios, independentemente da pontuação obtida nos demais critérios.

### 4.4. Metodologia de avaliação comparativa

A seleção definitiva deverá ser realizada por meio de um benchmark controlado:

1. Compreender o processo financeiro e seus requisitos.
2. Selecionar uma amostra representativa de solicitações reais, devidamente protegidas.
3. Definir os resultados esperados com especialistas do processo.
4. Executar os modelos candidatos sob condições comparáveis.
5. Avaliar a precisão individual dos campos extraídos.
6. Avaliar o impacto da interpretação nas decisões finais do agente.
7. Testar situações ambíguas, inconsistentes e adversariais.
8. Medir latência, disponibilidade e consumo de tokens.
9. Avaliar requisitos contratuais, privacidade e conformidade.
10. Comparar o custo por solicitação corretamente resolvida.
11. Selecionar a alternativa com melhor equilíbrio entre qualidade, segurança e custo total.

A avaliação deverá incluir solicitações não utilizadas durante o desenvolvimento ou ajuste dos modelos.

### 4.5. Independência tecnológica

Como evolução futura, propõe-se uma camada de integração padronizada que permita substituir o fornecedor de inteligência artificial sem modificar as regras financeiras centrais.

A interpretação poderá ser realizada por diferentes modelos, enquanto a busca, a autorização e a decisão final continuarão sob responsabilidade do motor determinístico.

Também poderá ser considerada uma estratégia de contingência com fornecedores alternativos, desde que previamente aprovados pelos requisitos corporativos.

Essa capacidade de integração com múltiplos fornecedores constitui uma proposta de evolução e não está implementada no protótipo atual.

## 5. Infraestrutura corporativa

A escolha do modelo de inteligência artificial não determina obrigatoriamente a infraestrutura de hospedagem da aplicação.

### 5.1. Alternativas de infraestrutura

| Componente | Google Cloud | Microsoft Azure | AWS |
|---|---|---|---|
| Serviços de IA | Vertex AI | Microsoft Foundry | Amazon Bedrock |
| Hospedagem | Cloud Run | Container Apps | ECS/Fargate |
| Banco de dados | Cloud SQL | Azure Database for PostgreSQL | Amazon RDS |
| Credenciais | Secret Manager | Key Vault | Secrets Manager |
| Monitoramento | Cloud Monitoring | Azure Monitor | CloudWatch |

A disponibilidade de modelos e serviços deverá ser confirmada conforme a plataforma, região e modalidade contratada.

A seleção deverá considerar prioritariamente a infraestrutura, os contratos e os mecanismos de governança já existentes na organização.

### 5.2. Arquitetura de referência para estimativa

Para permitir a construção de uma projeção financeira inicial, foi considerado o ecossistema Google Cloud como referência de planejamento.

| Componente | Tecnologia de referência |
|---|---|
| Interpretação principal | Gemini Flash-Lite |
| Interpretações complexas | Gemini Flash |
| Serviço corporativo de IA | Vertex AI |
| Hospedagem | Cloud Run |
| Banco de dados | PostgreSQL / Cloud SQL |
| Gestão de credenciais | Secret Manager |
| Monitoramento | Cloud Monitoring |
| Autenticação | SSO corporativo |

Essa arquitetura representa uma referência orçamentária, não uma recomendação definitiva de contratação.

## 6. Custos de inteligência artificial

### 6.1. Referências de preços

Para o cenário financeiro de referência, foram consideradas as seguintes tarifas de planejamento:

| Modelo | Entrada por milhão de tokens | Saída por milhão de tokens |
|---|---:|---:|
| Gemini 3.5 Flash-Lite | US$ 0,30 | US$ 2,50 |
| Gemini 3.5 Flash | US$ 1,50 | US$ 9,00 |

Os preços deverão ser reconfirmados conforme região, plataforma, modalidade de processamento e condições comerciais.

### 6.2. Estratégia de utilização

O cenário de referência considera o Flash-Lite como modelo principal e uma reserva para utilização adicional do Flash em situações de maior complexidade.

Essa estratégia permite estimar o impacto financeiro de uma eventual abordagem híbrida, sem pressupor que sua implementação seja necessária.

A utilização de modelos mais avançados deverá ser justificada por ganhos mensuráveis de qualidade, segurança ou eficiência.

### 6.3. Premissas de consumo

| Variável | Premissa |
|---|---:|
| Tokens de entrada por solicitação | 1.500 |
| Tokens de saída por solicitação | 500 |
| Reserva para reprocessamento | 20% |
| Chamadas adicionais ao modelo avançado | 10% |
| Câmbio de planejamento | R$ 5,50/USD |
| Dias úteis mensais | 22 |

Os volumes de tokens constituem hipóteses de planejamento, não medições do consumo efetivo do protótipo.

O consumo real dependerá do tamanho das solicitações, do prompt operacional, do processamento em lotes e das características de cada modelo.

### 6.4. Cálculo do custo unitário

**Gemini Flash-Lite**

```text
Custo = [(1.500 × 0,30 + 500 × 2,50) / 1.000.000]
        × 5,50 × 1,20

Custo = R$ 0,01122 por solicitação
```

**Gemini Flash — chamadas adicionais**

```text
Custo = [(1.500 × 1,50 + 500 × 9,00) / 1.000.000]
        × 5,50 × 0,10 × 1,20

Custo = R$ 0,004455 por solicitação
```

**Custo combinado estimado**

```text
R$ 0,01122 + R$ 0,004455 = R$ 0,015675
```

O custo médio projetado de inteligência artificial corresponde a aproximadamente 1,6 centavo por solicitação.

O cálculo não considera eventuais descontos de cache, impostos ou tokens adicionais de raciocínio.

### 6.5. Comparação entre estratégias

Considerando 8.000 solicitações mensais:

| Estratégia | Custo mensal estimado |
|---|---:|
| Somente Flash-Lite | R$ 89,76 |
| Flash-Lite com chamadas adicionais ao Flash | R$ 125,40 |
| Somente Flash | R$ 356,40 |

A comparação demonstra que a utilização de um modelo mais avançado poderá ser economicamente viável caso apresente benefícios relevantes de qualidade.

### 6.6. Comparação entre fornecedores

Para a avaliação comercial de modelos Gemini, GPT e Claude, deverão ser utilizadas condições equivalentes de processamento.

A comparação deverá considerar:

- Preço por milhão de tokens de entrada.
- Preço por milhão de tokens de saída.
- Consumo de tokens de raciocínio, quando aplicável.
- Descontos por processamento em lote.
- Descontos por utilização de cache.
- Limites de consumo e capacidade contratada.
- Disponibilidade regional.
- Condições empresariais de segurança e retenção de dados.

A fórmula de referência para comparação é:

```text
Custo mensal =
Volume de solicitações
× [(tokens de entrada × tarifa de entrada
   + tokens de saída × tarifa de saída) / 1.000.000]
× câmbio
× fator de reprocessamento
```

As tarifas comerciais deverão ser obtidas nas páginas oficiais dos fornecedores e comparadas na mesma modalidade de processamento.

O menor preço por token não implica necessariamente o menor custo por atendimento corretamente resolvido.

### 6.7. Projeção por volume

Considerando a estratégia híbrida de referência:

| Solicitações mensais | Custo mensal de IA | Custo anual de IA |
|---|---:|---:|
| 1.000 | R$ 15,68 | R$ 188,10 |
| 8.000 | R$ 125,40 | R$ 1.504,80 |
| 20.000 | R$ 313,50 | R$ 3.762,00 |
| 50.000 | R$ 783,75 | R$ 9.405,00 |
| 100.000 | R$ 1.567,50 | R$ 18.810,00 |

A base fictícia de 8.000 solicitações foi utilizada como referência de simulação, sem pressupor que corresponda ao volume mensal real da organização.

## 7. Infraestrutura e manutenção

Para uma implantação inicial, considera-se a seguinte reserva orçamentária:

| Componente | Estimativa mensal |
|---|---:|
| Hospedagem da aplicação | R$ 300,00 |
| Banco de dados e backups | R$ 200,00 |
| Monitoramento e segurança | R$ 200,00 |
| Manutenção técnica | R$ 1.500,00 |
| Inteligência artificial — 8.000 pedidos | R$ 125,40 |
| **Total mensal** | **R$ 2.325,40** |
| **Total anual** | **R$ 27.904,80** |

Os valores de infraestrutura e manutenção constituem reservas preliminares de planejamento, não cotações comerciais dimensionadas.

A manutenção contempla uma estimativa de capacidade técnica destinada ao acompanhamento, correção e evolução da solução.

Os custos reais dependerão da disponibilidade exigida, volume de armazenamento, tráfego, integrações e infraestrutura existente.

## 8. Investimento inicial

Para fins de simulação, considera-se um investimento inicial hipotético de R$ 30.000,00.

Uma possível composição desse investimento é:

| Etapa | Horas estimadas | Custo estimado |
|---|---:|---:|
| Imersão e levantamento de requisitos | 40 | R$ 4.000 |
| Avaliação tecnológica e benchmark | 40 | R$ 4.000 |
| Adequação do agente e integrações | 80 | R$ 8.000 |
| Segurança, autenticação e infraestrutura | 60 | R$ 6.000 |
| Testes e validação | 40 | R$ 4.000 |
| Piloto, treinamento e implantação | 40 | R$ 4.000 |
| **Total** | **300** | **R$ 30.000** |

Para essa composição, foi adotado um custo técnico médio hipotético de R$ 100 por hora.

O mesmo valor permite interpretar a reserva mensal de manutenção de R$ 1.500 como aproximadamente 15 horas técnicas mensais.

Essas estimativas não representam propostas comerciais ou dimensionamentos definitivos de equipe. Sua finalidade é explicitar a composição das premissas utilizadas.

O investimento deverá ser revisado após o levantamento de requisitos e dimensionamento do esforço necessário.

## 9. Custo da operação humana

Como referência de mercado, considera-se a faixa salarial de R$ 4.700 a R$ 6.150 mensais para analistas financeiros juniores de grandes empresas, conforme referência consultada da Robert Half.

Para a simulação, foi adotado um custo econômico de R$ 40 por hora de trabalho.

Uma composição ilustrativa dessa premissa é:

| Componente | Valor |
|---|---:|
| Salário mensal de referência | R$ 5.000 |
| Provisão adicional de custos associados — 28% | R$ 1.400 |
| Custo mensal estimado | R$ 6.400 |
| Horas produtivas mensais | 160 |
| **Custo econômico por hora** | **R$ 40** |

A provisão de 28% é uma hipótese simplificada de planejamento, não uma apuração dos encargos trabalhistas efetivos.

O custo completo deverá considerar remuneração, benefícios, encargos, provisões, regime de contratação e disponibilidade produtiva.

O valor não representa o custo efetivo dos profissionais do Grupo OLX.

## 10. Impacto operacional

A solução não pressupõe a automatização integral de todas as solicitações.

Parte dos atendimentos continuará exigindo revisão, informações complementares ou intervenção humana.

### 10.1. Cenário intermediário

| Ação | Distribuição hipotética | Tempo manual | Tempo assistido |
|---|---:|---:|---:|
| Enviar | 50% | 8 min | 1 min |
| Pedir informação | 25% | 5 min | 2 min |
| Escalar | 25% | 5 min | 4 min |
| **Média ponderada** | **100%** | **6,5 min** | **2 min** |

As estimativas consideram a possibilidade de reduzir atividades como:

- Leitura e interpretação das solicitações.
- Consulta a diferentes fontes de informação.
- Localização de comprovantes.
- Validação de permissões.
- Elaboração de respostas.
- Registro e direcionamento de exceções.

O tempo assistido representa o esforço humano remanescente, não necessariamente o tempo total transcorrido até a conclusão do atendimento.

Os tempos e a distribuição das ações constituem premissas de simulação e deverão ser substituídos por medições operacionais durante o piloto.

### 10.2. Capacidade operacional liberada

Considerando 8.000 solicitações mensais:

| Indicador | Resultado projetado |
|---|---:|
| Esforço manual mensal | 866,7 horas |
| Esforço assistido mensal | 266,7 horas |
| Capacidade liberada mensal | 600 horas |
| Capacidade liberada anual | 7.200 horas |
| Redução estimada de esforço | 69,23% |

Considerando 160 horas produtivas mensais por profissional, a capacidade liberada equivale a aproximadamente 3,75 profissionais em tempo integral.

Essa equivalência não representa uma proposta de redução de quadro de funcionários, mas uma oportunidade de direcionamento da capacidade operacional para atividades de maior valor agregado.

## 11. Análise de sensibilidade

Foram considerados três cenários para avaliar a viabilidade da solução diante de diferentes níveis de eficiência e aproveitamento econômico.

### 11.1. Premissas

| Indicador | Conservador | Intermediário | Otimista |
|---|---:|---:|---:|
| Solicitações mensais | 8.000 | 8.000 | 8.000 |
| Minutos economizados por pedido | 2 | 4,5 | 6 |
| Aproveitamento econômico | 30% | 50% | 70% |
| Custo por hora | R$ 40 | R$ 40 | R$ 40 |
| Investimento inicial | R$ 30.000 | R$ 30.000 | R$ 30.000 |
| Custo recorrente mensal | R$ 2.325,40 | R$ 2.325,40 | R$ 2.325,40 |

O percentual de aproveitamento econômico representa a parcela da capacidade liberada que efetivamente se converte em benefício para a organização.

### 11.2. Resultados projetados

| Indicador | Conservador | Intermediário | Otimista |
|---|---:|---:|---:|
| Horas liberadas/mês | 266,7 | 600 | 800 |
| Benefício econômico/mês | R$ 3.200,00 | R$ 12.000,00 | R$ 22.400,00 |
| Benefício líquido/mês | R$ 874,60 | R$ 9.674,60 | R$ 20.074,60 |
| Benefício líquido no primeiro ano | -R$ 19.504,80 | R$ 86.095,20 | R$ 210.895,20 |
| ROI econômico no primeiro ano | -33,7% | 148,7% | 364,2% |
| Payback estimado | 34,3 meses | 3,1 meses | 1,5 mês |

O custo total projetado para o primeiro ano, incluindo implantação e operação, corresponde a R$ 57.904,80.

### 11.3. Ponto de equilíbrio

Considerando as premissas do cenário intermediário:

```text
Benefício econômico por solicitação =
4,5 / 60 × R$ 40 × 50%

Benefício econômico por solicitação = R$ 1,50
```

Descontando o custo variável de inteligência artificial:

```text
Contribuição por solicitação =
R$ 1,50 − R$ 0,015675

Contribuição = R$ 1,484325
```

O custo fixo mensal de R$ 2.200,00 corresponde ao custo operacional mensal projetado de R$ 2.325,40, descontando o custo variável de inteligência artificial de R$ 125,40.

Essa separação evita a dupla contabilização do custo de IA, que já foi considerado no cálculo da contribuição por solicitação.

Considerando o custo fixo mensal de R$ 2.200:

```text
Ponto de equilíbrio operacional =
R$ 2.200 / R$ 1,484325

Ponto de equilíbrio ≈ 1.483 solicitações mensais
```

Para recuperar também o investimento inicial dentro de 12 meses:

```text
Ponto de equilíbrio no primeiro ano =
(R$ 2.200 + R$ 30.000 / 12) / R$ 1,484325

Ponto de equilíbrio ≈ 3.167 solicitações mensais
```

Esses resultados pressupõem estabilidade dos custos fixos, tempos economizados e aproveitamento econômico.

## 12. Metodologia de cálculo

### Capacidade liberada

```text
Horas liberadas =
Volume mensal × minutos economizados / 60
```

### Benefício econômico

```text
Benefício mensal =
Horas liberadas × custo por hora × aproveitamento econômico
```

### Benefício líquido mensal

```text
Benefício líquido =
Benefício econômico − custo recorrente mensal
```

### Retorno sobre investimento — ROI

```text
ROI (%) =
(Benefício anual − custo total do primeiro ano)
÷ custo total do primeiro ano × 100
```

### Payback

```text
Payback =
Investimento inicial ÷ benefício líquido mensal
```

O payback somente é aplicável quando o benefício líquido mensal é positivo.

Os cálculos não contemplam desconto financeiro, impostos, período de maturação ou variações cambiais.

## 13. Governança e controle de custos

Uma implantação corporativa deverá estabelecer mecanismos de acompanhamento do consumo e da disponibilidade do serviço.

Entre os controles propostos estão:

- Monitoramento do consumo por modelo e área solicitante.
- Indicadores de custo por atendimento.
- Alertas de aproximação dos limites orçamentários.
- Controle de requisições e processamento em lotes.
- Reutilização segura de interpretações armazenadas.
- Registro e análise de falhas técnicas.
- Estratégias de contingência.
- Revisão periódica dos modelos utilizados.

Como referência inicial, poderão ser estabelecidos alertas ao atingir 80% do orçamento planejado.

Ao atingir o limite previsto, deverá ser acionado um fluxo de contingência, evitando interrupções indiscriminadas de solicitações legítimas.

Entre as alternativas estão processamento em fila, análise humana, utilização de capacidade adicional autorizada ou utilização de fornecedores previamente aprovados.

## 14. Validação em ambiente corporativo

Antes de uma implantação definitiva, recomenda-se realizar um piloto em paralelo ao atendimento manual, sem envio automático de comprovantes.

Durante o piloto, deverão ser acompanhados:

- Volume real de solicitações.
- Distribuição das decisões.
- Tempo médio de atendimento manual e assistido.
- Consumo efetivo de tokens.
- Custos reais de infraestrutura.
- Taxa de resolução e escalonamento.
- Retrabalho e inconsistências.
- Incidentes de segurança.
- Satisfação dos solicitantes.
- Aproveitamento da capacidade operacional liberada.

Essas informações permitirão substituir as premissas iniciais por indicadores observados e elaborar uma análise financeira mais representativa.

A decisão de expansão deverá considerar conjuntamente os resultados financeiros, operacionais, tecnológicos e de segurança.

## 15. Classificação das informações utilizadas

Para preservar a transparência da análise, as informações foram classificadas em três categorias.

| Categoria | Exemplos |
|---|---|
| Dados observados no projeto | Volume da base fictícia, resultados experimentais e ausência de cobrança incremental de API durante o exercício. |
| Referências externas de mercado | Tarifas de inteligência artificial, serviços de infraestrutura e faixas salariais. |
| Premissas de planejamento | Investimento inicial, manutenção, consumo de tokens, tempos de atendimento e aproveitamento econômico. |

As premissas não constituem resultados comprovados nem informações internas da organização.

## 16. Considerações finais

A análise preliminar indica potencial de geração de valor por meio da redução do esforço operacional, melhoria da qualidade do atendimento e maior rastreabilidade das decisões financeiras.

O cenário intermediário demonstra uma possibilidade de retorno econômico relevante, enquanto o cenário conservador evidencia que o investimento pode não apresentar retorno dentro do primeiro ano.

Essa diferença reforça a importância de uma implantação gradual, orientada por indicadores e fundamentada no conhecimento da operação real.

Do ponto de vista tecnológico, o Gemini permanece como modelo utilizado e avaliado no protótipo. Os modelos GPT e Claude constituem alternativas relevantes para avaliação corporativa.

A escolha definitiva deverá ser baseada em qualidade, segurança, custo total e aderência às necessidades da organização, não apenas na tecnologia utilizada durante o desafio.

Os benefícios apresentados representam estimativas econômicas de produtividade, não reduções de despesas comprovadas.

## 17. Referências

### Inteligência artificial

- [Google Cloud — Preços dos modelos de inteligência artificial](https://cloud.google.com/model-garden/pricing)
- [Google — Gemini API Pricing](https://ai.google.dev/gemini-api/docs/pricing)
- [OpenAI — API Pricing](https://openai.com/api/pricing/)
- [Anthropic — API Pricing](https://www.anthropic.com/pricing)

### Infraestrutura

- [Google Cloud — Cloud Run Pricing](https://cloud.google.com/run/pricing)
- [Google Cloud — Calculadora de preços](https://cloud.google.com/products/calculator)
- [Microsoft Azure — Calculadora de preços](https://azure.microsoft.com/pricing/calculator/)
- [AWS — Calculadora de preços](https://calculator.aws/)

### Referências salariais

- [Robert Half — Guia Salarial](https://www.roberthalf.com/br/pt/insights/guia-salarial)
- [Robert Half — Analista de Tesouraria/Financeiro Júnior](https://www.roberthalf.com/br/pt/vagas-detalhes/analista-de-tesouraria-financeiro-junior-g)

Referências consideradas em dezembro de 2026. Valores comerciais sujeitos a alterações e validação antes de contratação.