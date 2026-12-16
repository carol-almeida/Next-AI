# Next AI | Agente de Atendimento Financeiro

**Desafio prático — Programa de Trainee Next AI | Grupo OLX**

Solução inteligente para interpretação, localização e atendimento de solicitações de comprovantes financeiros, combinando engenharia de dados, inteligência artificial e regras determinísticas de negócio.

## 1. Sobre o projeto

O atendimento de solicitações financeiras pode envolver a consulta a diferentes fontes de dados, interpretação de pedidos incompletos, identificação de pagamentos e verificação de permissões.

Esse processo apresenta oportunidades de redução de esforço operacional, melhoria da rastreabilidade e padronização das decisões.

O projeto propõe um agente capaz de apoiar esse atendimento, preservando as regras financeiras e encaminhando situações excepcionais para análise humana.

A solução foi desenvolvida utilizando os dados fictícios disponibilizados no desafio.

## 2. Proposta de valor

- Reduzir o esforço manual na localização de comprovantes.
- Interpretar solicitações provenientes de diferentes canais.
- Padronizar decisões e respostas financeiras.
- Respeitar as permissões dos solicitantes.
- Identificar inconsistências e oportunidades de melhoria nos dados.
- Disponibilizar rastreabilidade das decisões.
- Apoiar a operação financeira sem eliminar a análise humana em situações excepcionais.

## 3. Como funciona

```mermaid
flowchart LR
    A[Solicitação] --> B[Identificação]
    B --> C[Interpretação por IA]
    C --> D[Validação]
    D --> E[Busca financeira]
    F[(Base consolidada)] --> E
    E --> G[Motor de regras]
    G --> H[Enviar]
    G --> I[Pedir informação]
    G --> J[Escalar]
```

A solução utiliza uma arquitetura híbrida.

A inteligência artificial interpreta as solicitações em linguagem natural. A localização dos pagamentos, a validação das informações, a verificação das permissões e a decisão final são realizadas por mecanismos determinísticos.

Essa separação permite utilizar inteligência artificial sem delegar a ela a autorização de informações financeiras.

## 4. Principais funcionalidades

### Engenharia de dados

- Leitura de comprovantes XML, TXT e Excel.
- Recuperação estrutural de registros.
- Normalização de informações financeiras.
- Validação por referências internas.
- Enriquecimento controlado.
- Consolidação de pagamentos e versões de comprovantes.

### Agente financeiro

- Leitura de solicitações provenientes de CSV, Slack e e-mail.
- Identificação dos solicitantes.
- Interpretação estruturada por inteligência artificial.
- Busca de pagamentos.
- Recuperação controlada de fornecedores.
- Aplicação das regras financeiras.
- Geração de respostas preliminares.

### Controle operacional

- Processamento em lotes.
- Cache de interpretações.
- Controle de consumo da API.
- Fallback automático entre modelos Gemini para falhas transitórias.
- Persistência incremental.
- Retomada de processamento.
- Registro de decisões e falhas técnicas.

### Interface web

- Visão geral da operação.
- Assistente de atendimento.
- Central de solicitações.
- Indicadores de qualidade dos dados.
- Consulta à trilha de auditoria.

## 5. Resultados

### 5.1. Engenharia de dados

| Indicador | Resultado |
|---|---:|
| Arquivos de comprovantes analisados | 175 |
| Registros candidatos | 150.000 |
| Registros extraídos com sucesso | 149.927 |
| Aproveitamento estrutural | 99,95% |
| Registros recuperados estruturalmente | 583 |
| Campos recuperados por enriquecimento | 4.436 |
| Registros válidos adicionais | 4.218 |
| Redução de registros com erros após enriquecimento | 37,77% |
| Registros financeiros consolidados | 148.087 |

A taxa de aproveitamento estrutural não representa a validade financeira de todos os registros.

As inconsistências remanescentes foram preservadas e consideradas nas decisões do agente.

### 5.2. Avaliação do agente

A avaliação utilizou 200 solicitações rotuladas, divididas de maneira estratificada em 140 exemplos de desenvolvimento e 60 exemplos de holdout.

| Avaliação | Acurácia | Macro F1-score |
|---|---:|---:|
| V1 — Desenvolvimento | 93,57% | 93,91% |
| V2 — Desenvolvimento | 93,57% | 93,82% |
| V3 — Desenvolvimento | 99,29% | 99,29% |
| V3 — Holdout | 90,00% | 89,41% |

Na avaliação independente:

- 54 das 60 decisões corresponderam às referências.
- A precisão da ação `enviar` foi de 100% nas 26 decisões de envio.
- Nenhum envio indevido foi identificado na amostra.
- As divergências permaneceram concentradas em decisões conservadoras.

Os resultados representam o desempenho observado nas amostras avaliadas e não constituem garantia de desempenho em produção.

### 5.3. Processamento das solicitações

| Indicador | Quantidade |
|---|---:|
| Solicitações disponibilizadas | 8.000 |
| Solicitações identificadas nos cadastros | 8.000 |
| Solicitações processadas | 8.000 |
| Solicitações rotuladas contempladas | 200 |
| Solicitações não rotuladas contempladas | 7.800 |
| Cobertura do processamento | 100% |
| Identificadores duplicados | 0 |
| Falhas técnicas na execução final | 0 |
| Chamadas à API no processamento oficial | 478 |

O processamento integral foi concluído em 16/12/2026, utilizando processamento em lotes, cache de interpretações e persistência incremental.

A primeira execução foi interrompida pelo limite diário configurado da API, preservando 5.903 resultados. A retomada permitiu concluir o processamento sem reconstruir a base financeira.

#### Distribuição das decisões

Os indicadores abaixo descrevem as 8.000 decisões persistidas após o processamento completo.

| Ação | Quantidade | Percentual |
|---|---:|---:|
| `enviar` | 3.293 | 41,16% |
| `pedir_informacao` | 1.760 | 22,00% |
| `escalar` | 2.947 | 36,84% |
| **Total** | **8.000** | **100%** |

63,16% das solicitações receberam um encaminhamento inicial sem necessidade de escalonamento humano imediato.

Esse indicador não representa uma taxa de resolução definitiva ou de acurácia sobre a base não rotulada.

O arquivo final `outputs/predicoes.csv` é uma exportação distinta: contém exclusivamente as 7.800 solicitações sem gabarito. Os 200 pedidos rotulados permanecem processados e persistidos no banco, mas são excluídos somente do entregável final.

#### Distribuição das predições entregues

| Ação | Quantidade | Percentual |
|---|---:|---:|
| `enviar` | 3.211 | 41,17% |
| `pedir_informacao` | 1.723 | 22,09% |
| `escalar` | 2.866 | 36,74% |
| **Total** | **7.800** | **100%** |

O CSV foi validado quanto à quantidade, unicidade, colunas, ações permitidas, campos obrigatórios e ausência dos pedidos de treino.

## 6. Tecnologias utilizadas

| Tecnologia | Aplicação |
|---|---|
| Python | Engenharia de dados e implementação do agente. |
| Pandas e NumPy | Análise e tratamento dos dados. |
| OpenPyXL | Processamento de arquivos Excel. |
| SQLite | Persistência e consultas estruturadas. |
| Gemini API | Interpretação das solicitações. |
| Pydantic | Validação de estruturas de dados. |
| Flask | Aplicação web e rotas da interface. |
| HTML, CSS e JavaScript | Interface de utilização. |
| Jupyter Notebook | Análise exploratória e avaliação experimental. |
| Plotly | Visualização dos resultados analíticos. |
| Git e GitHub | Controle de versão. |

## 7. Estrutura do projeto

```text
Next-AI/
├── data/
│   ├── raw/                     # Base original, não versionada
│   └── processed/               # Bancos e cache locais
├── docs/
│   ├── arquitetura.md
│   ├── estimativa_custos.md
│   ├── qualidade_dados.md
│   ├── testes_avaliacao.md
│   └── uso_ia.md
├── notebooks/
│   ├── 01_AnaliseExploratoria.ipynb
│   ├── 02_AnalisePedidos.ipynb
│   └── 03_AvaliacaoAgente.ipynb
├── outputs/
│   └── predicoes.csv            # Artefato final de entrega
├── src/
│   ├── __init__.py
│   ├── agent.py
│   ├── ai_client.py
│   ├── ai_control.py
│   ├── consolidator.py
│   ├── decision.py
│   ├── enrichment.py
│   ├── extractor.py
│   ├── interpreter.py
│   ├── normalizer.py
│   ├── readers.py
│   ├── references.py
│   ├── request_reader.py
│   ├── request_validator.py
│   ├── requester.py
│   ├── response.py
│   ├── search.py
│   ├── storage.py
│   └── validator.py
├── templates/
│   └── index.html
├── tests/
│   ├── test_ingestion.py
│   ├── test_data_quality.py
│   ├── test_decision.py
│   └── test_predictions.py
├── .env.example
├── .gitignore
├── app.py
├── main.py
├── requirements.txt
└── README.md
```

Os diretórios de dados e os artefatos intermediários são mantidos localmente.

O arquivo final de previsões, disponível em `outputs/predicoes.csv`, contém as 7.800 predições sem gabarito exportadas a partir das 8.000 solicitações processadas e constitui um dos artefatos de entrega do desafio.

## 8. Configuração e execução

### 8.1. Clonar o repositório

```bash
git clone https://github.com/carol-almeida/Next-AI.git
cd Next-AI
```

### 8.2. Configurar o ambiente virtual

O desenvolvimento foi realizado utilizando Python 3.15.0.

```bash
python -m venv .venv
```

Windows — Git Bash:

```bash
source .venv/Scripts/activate
```

Windows — PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux ou macOS:

```bash
source .venv/bin/activate
```

Instalar as dependências:

```bash
python -m pip install -r requirements.txt
```

### 8.3. Configurar as variáveis de ambiente

Criar um arquivo `.env` utilizando o arquivo `.env.example` como referência.

```env
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_FALLBACK_MODELS=gemini-3.1-flash-lite,gemini-3.5-flash
AI_MAX_RPM=10
AI_MAX_RPD=400
```

A credencial da API deve ser preenchida localmente.

O arquivo `.env` não deve ser versionado.

O modelo principal é o `gemini-3.5-flash-lite`. Em erros transitórios HTTP 429, 500, 502, 503 ou 504, o agente tenta, nesta ordem, os modelos configurados em `GEMINI_FALLBACK_MODELS`.

Cada tentativa, inclusive uma que acione fallback, é contabilizada pelo controle local de consumo. O limite diário é compartilhado entre todos os modelos e eles dependem do mesmo fornecedor; portanto, o fallback reduz a dependência de um modelo específico, mas não garante disponibilidade da API.

### 8.4. Disponibilizar a base original

Os arquivos fornecidos no desafio devem ser organizados conforme a estrutura abaixo:

```text
data/raw/
├── comprovantes/
│   ├── xml/
│   ├── txt/
│   └── excel/
├── pedidos/
│   ├── pedidos.csv
│   ├── slack_export.json
│   └── emails/
├── treino/
│   └── respostas_treino.csv
├── centros_de_custo.xlsx
├── dicionario_layouts.md
├── politica_atendimento.md
└── README.md
```

A base original não é redistribuída pelo repositório.

### 8.5. Construir a base financeira

Para uma instalação inicial, executar:

```bash
python -c "from main import build_payment_database; build_payment_database()"
```

Esse comando realiza o tratamento dos comprovantes e a construção do banco financeiro.

**Atenção:** a reconstrução substitui o banco existente e pode remover resultados anteriormente processados. Não utilizar esse comando para retomar uma execução interrompida.

### 8.6. Executar a aplicação web

```bash
python app.py
```

A plataforma é executada em ambiente local. Após a inicialização do servidor Flask, o endereço de acesso será informado no terminal.

## 9. Processamento e avaliações

### Processamento das solicitações

```bash
python main.py --process-official
```

Para atualizar também os resultados previamente selecionados para demonstração:

```bash
python main.py --process-official --reprocess-demo
```

O processamento utiliza persistência incremental, permitindo retomar execuções interrompidas sem reconstruir a base financeira.

### Avaliação final

```bash
python main.py --validate-final
```

### Exportação final de predições

```bash
python main.py --export-predictions
```

Esse comando reutiliza exclusivamente os resultados persistidos: não reprocessa solicitações nem realiza chamadas à API Gemini. Quando os 8.000 resultados oficiais estão presentes, exporta as 7.800 solicitações sem rótulo para `outputs/predicoes.csv`.

### Verificação do cache da demonstração

```bash
python main.py --check-demo-cache
```

A demonstração depende da disponibilidade local das interpretações previamente armazenadas.

O cache não é distribuído no repositório.

### Testes automatizados

```bash
python -m unittest discover -s tests -v
```

| Módulo | Testes aprovados |
|---|---:|
| `test_ingestion.py` | 15 |
| `test_data_quality.py` | 28 |
| `test_decision.py` | 30 |
| `test_predictions.py` | 10 |
| **Total** | **83** |

A execução registrada foi concluída em 1,104 segundos, sem falhas ou testes ignorados. A suíte não consome a API Gemini. A verificação de exclusão dos 200 pedidos rotulados é condicionada à disponibilidade local da base original.

Os testes automatizados verificam comportamentos selecionados de ingestão, qualidade, decisão e exportação. Seus resultados não representam 100% de acurácia do agente nem cobertura integral do sistema.

## 10. Arquivo de previsões

O artefato final de entrega está disponível em:

[`outputs/predicoes.csv`](outputs/predicoes.csv)

O arquivo contém exclusivamente as 7.800 solicitações sem respostas de referência. As 8.000 solicitações, incluindo os 200 pedidos rotulados, permanecem processadas e persistidas no banco local.

A validação confirmou 7.800 identificadores únicos, as seis colunas exigidas, ações válidas, campos obrigatórios preenchidos e ausência dos 200 pedidos de treino.

| Campo | Descrição |
|---|---|
| `id_pedido` | Identificador da solicitação. |
| `acao` | Decisão produzida pelo agente. |
| `protocolo` | Protocolo do pagamento, quando aplicável. |
| `arquivo` | Arquivo de origem, quando aplicável. |
| `justificativa` | Fundamentação da decisão. |
| `resposta_rascunho` | Resposta preliminar ao solicitante. |

As ações possíveis são:

- `enviar`
- `pedir_informacao`
- `escalar`

Os campos `protocolo` e `arquivo` são preenchidos exclusivamente nas decisões de envio, permanecendo vazios nas solicitações de informações complementares e nos escalonamentos.

Falhas técnicas são registradas separadamente e não representam decisões financeiras.

O processamento oficial foi concluído sem falhas técnicas na execução final, contemplando integralmente as 8.000 solicitações disponibilizadas. A exportação final exclui apenas os 200 pedidos rotulados.

A cobertura integral do processamento não representa uma medida de acurácia sobre as solicitações não rotuladas, uma vez que suas respostas de referência não foram disponibilizadas.

## 11. Segurança e limites da solução

A arquitetura estabelece uma separação entre interpretação e autorização.

A inteligência artificial não possui acesso direto à base financeira nem determina a decisão final.

As credenciais, os arquivos originais e os bancos locais são mantidos fora do versionamento.

O protótipo não realiza envios efetivos de comprovantes e não implementa autenticação corporativa.

A interface utiliza identidades simuladas para demonstrar o funcionamento das regras de atendimento.

A utilização em produção exigiria controles adicionais de segurança, privacidade, autenticação e integração.

## 12. Viabilidade e impacto no negócio

O desenvolvimento foi realizado sem custos incrementais diretos de contratação de API, infraestrutura ou ferramentas adicionais.

Para uma eventual implantação corporativa, foram elaborados cenários ilustrativos de investimento, manutenção e produtividade.

No cenário de referência, considerando 8.000 solicitações mensais:

| Indicador projetado | Estimativa |
|---|---:|
| Horas operacionais potencialmente liberadas por mês | 600 horas |
| Custo operacional mensal | R$ 2.325,40 |
| Investimento inicial | R$ 30.000,00 |
| Benefício econômico mensal realizável | R$ 12.000,00 |
| Benefício líquido mensal | R$ 9.674,60 |
| ROI estimado no primeiro ano | 148,68% |
| Payback estimado | 3,1 meses |

Os valores representam projeções condicionadas às premissas documentadas, não resultados medidos na operação do Grupo OLX.

A estimativa de custo do protótipo não contempla horas de desenvolvimento, equipamentos ou assinaturas previamente existentes.

## 13. Documentação

| Documento | Conteúdo |
|---|---|
| [Arquitetura da solução](docs/arquitetura.md) | Componentes, fluxos, segurança e evolução tecnológica. |
| [Qualidade e engenharia de dados](docs/qualidade_dados.md) | Diagnóstico, tratamentos e indicadores de qualidade. |
| [Testes e avaliação](docs/testes_avaliacao.md) | Metodologia experimental, evolução e resultados. |
| [Utilização de inteligência artificial](docs/uso_ia.md) | Ferramentas, prompts, decisões e análise crítica. |
| [Estimativa de custos e viabilidade](docs/estimativa_custos.md) | Premissas econômicas, cenários e estratégia de implantação. |

### Notebooks

- [Análise exploratória dos comprovantes](notebooks/01_AnaliseExploratoria.ipynb)
- [Análise das solicitações](notebooks/02_AnalisePedidos.ipynb)
- [Avaliação do agente](notebooks/03_AvaliacaoAgente.ipynb)

## 14. Próximos passos

Uma eventual implantação corporativa deverá considerar:

- Imersão no processo financeiro real.
- Integração com sistemas e canais corporativos.
- Autenticação e autorização por perfil.
- Comparação entre modelos de inteligência artificial.
- Continuidade conversacional.
- Monitoramento operacional e de segurança.
- Testes adicionais de regressão e carga.
- Piloto controlado em paralelo ao atendimento existente.

A evolução deverá ocorrer de maneira gradual, condicionada à validação das regras, da segurança e dos resultados de negócio.

## 15. Autoria

**Carolina Ornelas de Almeida**

Engenharia de Software

Projeto desenvolvido para a etapa de desafio prático do Programa de Trainee Next AI do Grupo OLX.

O desenvolvimento contou com apoio de ferramentas de inteligência artificial, utilizadas de maneira colaborativa, crítica e supervisionada.

As contribuições, decisões e limitações dessa utilização encontram-se detalhadas na documentação do projeto.
