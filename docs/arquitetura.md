# Arquitetura da solução

[Voltar ao README](../README.md)

## 1. Objetivo

Este documento apresenta a arquitetura do agente de atendimento financeiro, seus componentes, responsabilidades, fluxos de processamento, mecanismos de segurança e possibilidades de evolução.

A solução foi estruturada para interpretar solicitações de comprovantes financeiros, localizar pagamentos, verificar permissões e produzir decisões fundamentadas nas regras de atendimento.

A arquitetura prioriza:

- Separação de responsabilidades.
- Modularidade.
- Segurança das informações.
- Rastreabilidade.
- Reprodutibilidade.
- Controle de consumo de inteligência artificial.
- Facilidade de manutenção.
- Possibilidade de evolução.

O protótipo representa uma solução funcional para o contexto do desafio, sem pressupor conhecimento da infraestrutura interna do Grupo OLX.

## 2. Visão geral

A solução combina engenharia de dados, inteligência artificial, mecanismos determinísticos de busca e decisão, persistência local e uma interface web.

```mermaid
flowchart TD
    A[Comprovantes XML, TXT e Excel] --> B[Pipeline de engenharia de dados]
    C[Cadastros internos] --> B
    B --> D[(SQLite - Pagamentos)]

    E[Solicitações CSV, Slack e e-mail] --> F[Leitura e padronização]
    F --> G[Identificação do solicitante]
    C --> G

    G --> H[Interpretação por IA]
    H <--> I[(Cache de interpretações)]
    H --> J[Extração complementar e validação]
    J --> K[Busca de pagamentos]
    D --> K

    K --> L[Motor de regras e permissões]
    C --> L

    L --> M[Enviar]
    L --> N[Pedir informação]
    L --> O[Escalar]

    M --> P[Geração de resposta]
    N --> P
    O --> P

    P --> Q[(Resultados e auditoria)]
    Q --> R[Interface web]
    Q --> S[Arquivo de previsões]
```

A inteligência artificial atua como componente de interpretação, enquanto as decisões financeiras são controladas por mecanismos determinísticos.

## 3. Decisões arquiteturais

### 3.1. Arquitetura híbrida

Optei por uma arquitetura híbrida, combinando inteligência artificial e regras determinísticas.

A utilização exclusiva de regras convencionais dificultaria a interpretação de solicitações informais, incompletas ou semanticamente complexas.

Por outro lado, delegar todo o processo a um modelo generativo introduziria riscos relacionados à segurança, à precisão das informações e à previsibilidade das decisões.

A divisão de responsabilidades permite utilizar cada abordagem nas atividades para as quais apresenta maior adequação.

| Responsabilidade | Abordagem |
|---|---|
| Interpretação de linguagem natural | Inteligência artificial |
| Extração complementar | Expressões regulares e regras |
| Validação de informações | Regras determinísticas |
| Identificação de pagamentos | Consultas estruturadas |
| Recuperação de fornecedores | Similaridade textual controlada |
| Verificação de permissões | Regras determinísticas |
| Decisão financeira | Motor de regras |
| Geração de respostas | Modelos de resposta determinísticos |
| Persistência | Banco de dados relacional |

### 3.2. Organização modular

A implementação foi dividida em módulos com responsabilidades específicas.

Essa organização permite investigar falhas, realizar alterações localizadas e testar componentes individualmente.

A modularidade também reduz o acoplamento entre a interpretação realizada pela inteligência artificial e as regras financeiras.

### 3.3. Processamento local

O tratamento dos comprovantes, a consulta aos cadastros, a busca financeira e a aplicação das regras são realizados localmente.

A comunicação externa ocorre na etapa de interpretação das solicitações pela API Gemini.

Essa decisão reduz a quantidade de informações compartilhadas com o fornecedor de inteligência artificial.

### 3.4. Persistência em SQLite

O SQLite foi selecionado considerando o volume de dados, a facilidade de configuração e a ausência de necessidade de infraestrutura adicional.

Para o protótipo, essa abordagem permite construir uma solução funcional sem contratar serviços de hospedagem ou bancos de dados externos.

Uma implantação corporativa poderá exigir uma tecnologia de persistência diferente, considerando concorrência, disponibilidade, integrações e políticas internas.

## 4. Camadas da arquitetura

| Camada | Responsabilidade |
|---|---|
| Ingestão | Leitura dos arquivos e identificação de registros. |
| Engenharia de dados | Normalização, validação, enriquecimento e consolidação. |
| Persistência | Armazenamento e consulta das informações. |
| Identificação | Reconhecimento do solicitante e de sua área. |
| Interpretação | Conversão das solicitações em informações estruturadas. |
| Validação semântica | Extração complementar e reconciliação das informações. |
| Busca | Identificação de pagamentos candidatos. |
| Decisão | Aplicação das regras financeiras e permissões. |
| Resposta | Construção das mensagens de atendimento. |
| Orquestração | Coordenação do fluxo completo. |
| Apresentação | Interface web e indicadores. |

## 5. Organização dos componentes

### 5.1. Engenharia de dados

| Módulo | Responsabilidade |
|---|---|
| `readers.py` | Leitura dos formatos XML, TXT e Excel e recuperação estrutural. |
| `normalizer.py` | Padronização dos campos financeiros. |
| `references.py` | Organização dos cadastros de referência. |
| `validator.py` | Identificação de inconsistências e classificação de qualidade. |
| `enrichment.py` | Recuperação fundamentada de informações. |
| `consolidator.py` | Consolidação de pagamentos e versões de comprovantes. |
| `storage.py` | Persistência e consulta dos dados. |

### 5.2. Atendimento financeiro

| Módulo | Responsabilidade |
|---|---|
| `request_reader.py` | Leitura e padronização das solicitações. |
| `requester.py` | Identificação dos solicitantes. |
| `ai_client.py` | Comunicação com a API Gemini. |
| `ai_control.py` | Cache e controle de requisições. |
| `interpreter.py` | Interpretação estruturada das solicitações. |
| `extractor.py` | Extração complementar e reconciliação das informações. |
| `request_validator.py` | Validação dos critérios interpretados. |
| `search.py` | Busca dos pagamentos e recuperação controlada de fornecedores. |
| `decision.py` | Aplicação das regras financeiras e autorização. |
| `response.py` | Geração das respostas de atendimento. |
| `agent.py` | Orquestração do fluxo completo. |

### 5.3. Execução e interface

| Componente | Responsabilidade |
|---|---|
| `main.py` | Rotinas de execução, testes e processamento em lote. |
| `app.py` | Aplicação Flask e disponibilização das rotas. |
| `templates/index.html` | Interface web. |
| `notebooks/` | Análises exploratórias e avaliações experimentais. |
| `docs/` | Documentação técnica e de negócio. |

## 6. Pipeline de engenharia de dados

A preparação da base financeira ocorre antes do atendimento das solicitações.

```mermaid
flowchart LR
    A[Leitura] --> B[Normalização]
    B --> C[Validação]
    C --> D[Enriquecimento]
    D --> E[Revalidação]
    E --> F[Consolidação]
    F --> G[(SQLite)]
```

A separação entre preparação dos dados e atendimento evita que o agente precise interpretar novamente os arquivos originais a cada solicitação.

A base consolidada contém 148.087 registros financeiros, obtidos após a leitura, recuperação e consolidação dos comprovantes disponibilizados.

As inconsistências remanescentes são preservadas e consideradas durante as decisões.

Os resultados completos estão disponíveis em [Relatório de qualidade e engenharia de dados](qualidade_dados.md).

## 7. Fluxo de atendimento

### 7.1. Identificação do solicitante

As solicitações são padronizadas independentemente do canal de origem.

A identificação utiliza o endereço de e-mail ou o identificador do Slack, conforme as informações disponíveis.

Os dados são confrontados com os cadastros internos.

A área declarada pelo solicitante não é considerada suficiente para conceder autorização.

A identificação cadastral realizada pelo protótipo não equivale à autenticação corporativa.

### 7.2. Interpretação por inteligência artificial

O modelo Gemini 3.5 Flash-Lite interpreta o conteúdo das solicitações e retorna informações estruturadas.

O modelo recebe:

- Identificador da solicitação.
- Data de referência.
- Texto do pedido.

A saída contém informações como fornecedor, protocolo, CNPJ, data, valor, forma de pagamento, centro de custo e possíveis incertezas.

O modelo não recebe a base completa de comprovantes nem determina a decisão final.

### 7.3. Extração complementar e validação

A interpretação é complementada por mecanismos determinísticos capazes de identificar informações estruturadas presentes no texto.

Os resultados são reconciliados e submetidos a validações.

Quando são identificadas divergências impeditivas, o agente não prossegue automaticamente para uma decisão de envio.

### 7.4. Busca de pagamentos

A busca utiliza os critérios disponíveis para localizar pagamentos compatíveis na base consolidada.

Entre os critérios utilizados estão:

- Protocolo.
- CNPJ.
- Fornecedor.
- Data ou período.
- Valor exato.
- Forma de pagamento.
- Centro de custo.
- Indicador de folha de pagamento.

Os critérios aplicáveis são combinados para restringir os resultados.

A busca não utiliza a área do solicitante como filtro prévio para ocultar candidatos incompatíveis com suas permissões. A autorização é verificada posteriormente pelo motor de decisão.

Essa separação permite distinguir problemas de localização de problemas de autorização.

### 7.5. Recuperação controlada

Quando a busca exata não encontra correspondências, determinados cenários permitem investigar pequenas divergências nos nomes dos fornecedores.

A recuperação exige critérios restritivos de similaridade, unicidade e evidências complementares.

Essa etapa não autoriza o envio por si só.

Os pagamentos recuperados continuam sujeitos às mesmas verificações financeiras e de segurança.

### 7.6. Decisão

O motor de regras avalia os resultados da interpretação, da identificação, da busca e da qualidade dos dados.

As ações possíveis são:

| Ação | Significado |
|---|---|
| `enviar` | Pagamento identificado, autorizado e adequado aos critérios de envio. |
| `pedir_informacao` | Necessidade de informações complementares para identificar o pagamento. |
| `escalar` | Necessidade de encaminhamento para análise humana. |

### 7.7. Geração de resposta

As respostas são produzidas por mecanismos determinísticos, considerando a decisão e as informações autorizadas.

O protótipo gera respostas preliminares, sem realizar o envio efetivo de comprovantes ou mensagens pelos canais de origem.

## 8. Motor de regras e segurança financeira

### 8.1. Aplicação das regras

| Regra de negócio | Aplicação na solução |
|---|---|
| Restrição de folha de pagamento | Verificação de acesso ao centro de custo restrito, considerando as áreas autorizadas. |
| Permissão por centro de custo | Verificação da área responsável pelo pagamento e da identidade do solicitante. |
| Múltiplos pagamentos e versões | Diferenciação entre pagamentos distintos e versões do mesmo comprovante. |
| Proteção de dados bancários | Restrição das informações disponibilizadas nas respostas. |
| Pagamento não localizado | Escalonamento, sem criação de informações financeiras. |
| Informações insuficientes | Solicitação objetiva de esclarecimento, quando aplicável. |

As regras são aplicadas independentemente da interpretação produzida pela inteligência artificial.

### 8.2. Fluxo conceitual de decisão

```mermaid
flowchart TD
    A[Solicitação interpretada] --> B{Identidade e interpretação adequadas?}
    B -->|Não| Z[Escalar]
    B -->|Sim| C{Restrição de folha violada?}
    C -->|Sim| Z
    C -->|Não| D{Informações suficientes para busca?}
    D -->|Não| Y[Pedir informação]
    D -->|Sim| E[Buscar pagamentos]
    E --> F{Resultado da busca}
    F -->|Nenhum candidato| Z
    F -->|Múltiplos candidatos| Y
    F -->|Candidato único| G{Solicitante autorizado?}
    G -->|Não| Z
    G -->|Sim| H{Qualidade e evidências adequadas?}
    H -->|Não| I[Aplicar tratamento conforme a inconsistência]
    I --> Y
    I --> Z
    H -->|Sim| X[Enviar]
```

O diagrama representa o fluxo conceitual. As condições específicas, exceções e precedências encontram-se implementadas em `src/decision.py`.

### 8.3. Tratamento de registros inconsistentes

Registros com erros impeditivos, ausência de protocolo ou conflitos relevantes entre comprovantes não são automaticamente autorizados.

A qualidade da base constitui uma camada adicional de segurança.

### 8.4. Limites da autorização

A autorização de um comprovante não representa autorização para realizar ou alterar pagamentos.

A solução atua exclusivamente no contexto de atendimento e identificação de comprovantes financeiros.

## 9. Persistência e rastreabilidade

### 9.1. Banco financeiro

O arquivo `data/processed/payments.db` armazena os pagamentos consolidados e os resultados das solicitações.

A tabela `payments` contém informações financeiras normalizadas, identificadores, classificações de qualidade e referências de origem.

Os principais critérios de busca possuem índices para favorecer consultas estruturadas.

### 9.2. Resultados das solicitações

A tabela `request_results` armazena informações relacionadas ao processamento.

Entre elas:

- Identificador da solicitação.
- Canal de origem.
- Área do solicitante.
- Interpretação estruturada.
- Critérios utilizados na busca.
- Quantidade de candidatos.
- Decisão.
- Regra aplicada.
- Justificativa.
- Protocolo e arquivo, quando autorizados.
- Resposta gerada.
- Tempo de processamento.
- Data de processamento.
- Informações de rastreabilidade da busca.
- Indicador de solicitação oficial ou simulação.

A persistência permite consultar decisões anteriores e acompanhar o comportamento do agente.

### 9.3. Cache de interpretações

O arquivo `data/processed/ai_cache.db` é utilizado para armazenar interpretações e informações de controle de consumo.

O cache permite reutilizar resultados de lotes previamente interpretados, reduzindo chamadas repetidas à API.

A reutilização depende da correspondência entre as informações utilizadas na construção da chave de cache.

### 9.4. Separação entre solicitações oficiais e simulações

As solicitações utilizadas para simular atendimentos pela interface são identificadas separadamente.

Essa distinção evita que simulações alterem os indicadores referentes à base oficial.

### 9.5. Prevenção de duplicidade

Os resultados são associados a identificadores únicos.

O processamento regular preserva resultados existentes, enquanto operações específicas de reprocessamento permitem atualizar solicitações previamente selecionadas.

## 10. Processamento em escala e resiliência

### 10.1. Processamento em lotes

A interpretação das solicitações pode ocorrer em lotes de até 25 registros.

Essa estratégia reduz a quantidade de chamadas necessárias à API.

Após a interpretação, as solicitações são avaliadas individualmente pelos componentes de busca e decisão.

### 10.2. Controle de consumo

| Configuração | Valor |
|---|---:|
| Tamanho máximo do lote | 25 solicitações |
| Limite local por minuto | 10 requisições |
| Limite local diário | 400 requisições |

Os limites podem ser inferiores à capacidade disponibilizada pelo fornecedor.

O controle local busca reduzir a ocorrência de interrupções e evitar consumo desnecessário.

### 10.3. Tratamento de falhas

A solução contempla:

- Retentativas para falhas transitórias.
- Redução do tamanho dos lotes em situações aplicáveis.
- Persistência incremental.
- Registro de falhas técnicas.
- Retomada do processamento.
- Reutilização de interpretações armazenadas.

Falhas técnicas não são automaticamente classificadas como decisões financeiras.

### 10.4. Geração das previsões

Os resultados persistidos são utilizados para produzir o arquivo de previsões.

Durante uma execução incompleta, a solução pode gerar um arquivo parcial.

A geração do arquivo final está condicionada à conclusão do processamento esperado. Quando os 8.000 resultados oficiais estão persistidos, o comando `python main.py --export-predictions` reutiliza essas decisões sem novas chamadas à API Gemini.

O arquivo `outputs/predicoes.csv` contém exclusivamente as 7.800 solicitações sem gabarito. Os 200 pedidos rotulados permanecem armazenados para avaliação e auditoria, mas são excluídos apenas da exportação final.

### 10.5. Limitações operacionais

O processamento depende da disponibilidade da API quando não existem interpretações em cache.

O controle de consumo implementado não representa uma solução distribuída de gerenciamento de capacidade.

Uma implantação corporativa deverá considerar filas, concorrência, monitoramento centralizado e mecanismos de recuperação mais abrangentes.

### 10.6. Fallback entre modelos Gemini

O agente utiliza `gemini-3.5-flash-lite` como modelo principal de interpretação. Quando uma chamada retorna HTTP 429, 500, 502, 503 ou 504, a mesma solicitação é tentada automaticamente com os modelos configurados como fallback, na seguinte prioridade:

1. `gemini-3.5-flash-lite`.
2. `gemini-3.1-flash-lite`.
3. `gemini-3.5-flash`.

A configuração padrão é definida pela variável `GEMINI_FALLBACK_MODELS=gemini-3.1-flash-lite,gemini-3.5-flash`. O fallback preserva o prompt, o esquema JSON estruturado, a validação Pydantic e os componentes determinísticos de busca, permissão e decisão.

Cada tentativa reserva uma chamada no controlador local antes de acessar a API. Assim, os limites por minuto e diário são compartilhados entre o modelo principal e os fallbacks. Como todos os modelos dependem do mesmo fornecedor, o mecanismo não representa garantia absoluta de disponibilidade.

As respostas em cache são identificadas também pelo modelo utilizado, evitando reutilização entre modelos diferentes. O modelo que produziu a interpretação não é atualmente armazenado como campo da auditoria financeira; a auditoria permanece concentrada nos critérios, na decisão, na regra e na justificativa resultantes.

## 11. Interface web

### 11.1. Tecnologias

A interface utiliza Flask, HTML, CSS e JavaScript.

A aplicação é executada localmente e permite visualizar os resultados produzidos pelos componentes centrais do agente.

### 11.2. Ambientes funcionais

| Ambiente | Finalidade |
|---|---|
| Visão geral | Acompanhamento dos indicadores operacionais. |
| Assistente | Simulação de solicitações em linguagem natural. |
| Central de solicitações | Consulta e processamento dos pedidos. |
| Qualidade dos dados | Visualização dos resultados da análise da base financeira. |
| Auditoria | Consulta às decisões e respectivas justificativas. |

A interface foi concebida considerando diferentes necessidades de utilização, incluindo a operação financeira e os solicitantes de outras áreas.

### 11.3. Rotas da aplicação

| Rota | Método | Finalidade |
|---|---|---|
| `/` | GET | Interface principal. |
| `/api/dashboard` | GET | Indicadores operacionais. |
| `/api/requests` | GET | Consulta às solicitações. |
| `/api/requests/<id>` | GET | Detalhamento de uma solicitação. |
| `/api/process` | POST | Processamento de solicitação. |
| `/api/requesters` | GET | Consulta aos solicitantes cadastrados. |
| `/api/chat` | POST | Simulação de atendimento. |
| `/api/demo` | POST | Execução dos cenários de demonstração. |
| `/api/audit` | GET | Consulta aos resultados de auditoria. |

### 11.4. Demonstração

A demonstração utiliza cinco solicitações previamente selecionadas.

As interpretações correspondentes são armazenadas em cache para reduzir a dependência de chamadas externas durante a apresentação.

Caso as interpretações necessárias não estejam disponíveis, a aplicação informa a indisponibilidade em vez de executar automaticamente novas chamadas no fluxo de demonstração.

O cache não integra o repositório público.

### 11.5. Limitações da interface

O protótipo não possui autenticação corporativa nem controle de acesso às telas por perfil.

O seletor de solicitantes representa uma simulação de identidade.

As mensagens enviadas pelo assistente são processadas individualmente, sem continuidade conversacional persistente.

Parte dos indicadores de qualidade corresponde aos resultados consolidados da análise exploratória.

Essas características delimitam o escopo funcional do protótipo e deverão ser consideradas antes de qualquer implantação real.

## 12. Segurança e privacidade

### 12.1. Minimização de dados

A base financeira permanece no ambiente local.

A API de inteligência artificial recebe somente as informações necessárias à interpretação das solicitações, além das instruções e do esquema de saída.

Os comprovantes, cadastros internos e rótulos de avaliação não são enviados como contexto ao modelo.

### 12.2. Controle de decisões

A inteligência artificial não possui acesso direto às operações de persistência, autorização ou envio.

As decisões são determinadas pelo motor de regras.

### 12.3. Proteção das credenciais

As credenciais são configuradas por variáveis de ambiente.

O arquivo `.env` não integra o repositório público.

O arquivo `.env.example` disponibiliza a estrutura necessária para configuração.

### 12.4. Proteção das bases

Os arquivos originais, bancos de dados e cache são mantidos fora do versionamento.

O repositório contém o código, a documentação e os artefatos de entrega autorizados.

### 12.5. Limitações de segurança

O protótipo não implementa:

- Autenticação corporativa.
- Controle de acesso à interface por perfil.
- Criptografia adicional dos bancos locais.
- Gerenciamento corporativo de segredos.
- Auditoria imutável.
- Monitoramento centralizado de segurança.

Esses mecanismos deverão ser considerados em uma implantação empresarial.

## 13. Arquitetura proposta para produção

### 13.1. Evolução conceitual

A implantação corporativa deverá ser precedida pela compreensão dos processos, sistemas e requisitos internos do Grupo OLX.

```mermaid
flowchart TD
    A[Slack, e-mail e portal corporativo] --> B[Integração de canais]
    B --> C[Autenticação e controle de acesso]
    C --> D[Serviço de atendimento]
    D --> E[Fila de processamento]
    E --> F[Serviço de interpretação por IA]
    F --> G[Busca e motor de regras]
    H[(Base financeira corporativa)] --> G
    G --> I{Decisão}
    I --> J[Resposta autorizada]
    I --> K[Solicitação de esclarecimento]
    I --> L[Análise humana]
    D --> M[Monitoramento e auditoria]
    G --> M
```

Essa arquitetura representa uma proposta de evolução, não a infraestrutura implementada no desafio.

### 13.2. Perfis de utilização

| Perfil | Acesso proposto |
|---|---|
| Solicitantes de outras áreas | Assistente, solicitações próprias e comprovantes autorizados. |
| Operação financeira | Gestão dos atendimentos e tratamento de exceções conforme permissões. |
| Gestão financeira | Indicadores operacionais e de qualidade conforme responsabilidades. |
| Administração autorizada | Configurações, governança e auditoria conforme atribuições. |

As permissões deverão ser aplicadas no backend, não exclusivamente na interface.

A responsabilidade pelo processo permanece com a área financeira, embora a solução possa atender colaboradores de diferentes áreas.

### 13.3. Evolução tecnológica

| Componente | Protótipo | Evolução proposta |
|---|---|---|
| Aplicação | Flask local | Serviço corporativo gerenciado |
| Persistência | SQLite | Banco relacional corporativo |
| Identificação | Cadastro e simulação | SSO e controle de acesso por perfil |
| Processamento | Lotes locais | Filas e processamento assíncrono |
| Inteligência artificial | Gemini API | Fornecedor aprovado após avaliação |
| Credenciais | Variáveis de ambiente | Gerenciamento corporativo de segredos |
| Auditoria | Persistência local | Monitoramento centralizado |
| Atendimento | Respostas preliminares | Integração autorizada com canais |
| Conversação | Solicitações independentes | Continuidade e reprocessamento após esclarecimentos |

### 13.4. Estratégia de escolha do modelo

A escolha do Gemini para o protótipo não determina sua adoção definitiva em produção.

A seleção deverá considerar avaliações comparativas de qualidade, segurança, custo, disponibilidade, latência e integração.

A arquitetura poderá evoluir para uma camada de interpretação independente de fornecedor.

Essa estratégia permitiria preservar as regras financeiras mesmo diante de mudanças no modelo utilizado.

A análise tecnológica e econômica encontra-se em [Estimativa de custos e viabilidade](estimativa_custos.md).

## 14. Estratégia de implantação

A implantação deverá ocorrer de maneira gradual.

### Etapa 1 — Imersão

- Conhecer o processo financeiro real.
- Entrevistar as áreas envolvidas.
- Identificar sistemas e fontes de dados.
- Validar regras, permissões e exceções.
- Estabelecer indicadores de referência.

### Etapa 2 — Adequação técnica

- Integrar fontes corporativas.
- Implementar autenticação e autorização.
- Adequar a infraestrutura.
- Avaliar fornecedores de inteligência artificial.
- Ampliar os testes de segurança.

### Etapa 3 — Piloto controlado

- Executar o agente em paralelo ao atendimento existente.
- Comparar decisões com especialistas financeiros.
- Medir tempo de atendimento, qualidade e retrabalho.
- Investigar divergências.
- Avaliar a experiência dos usuários.

### Etapa 4 — Implantação gradual

- Liberar funcionalidades conforme os resultados do piloto.
- Manter encaminhamento humano para exceções.
- Monitorar consumo e desempenho.
- Revisar periodicamente regras e indicadores.

A automação de envios reais deverá ocorrer somente após validação das condições de segurança e aprovação das áreas responsáveis.

## 15. Limitações e evolução

O protótipo foi desenvolvido considerando as restrições de prazo, infraestrutura e dados do desafio.

As principais oportunidades de evolução são:

- Integração com sistemas financeiros corporativos.
- Autenticação e autorização reais.
- Continuidade conversacional.
- Reprocessamento automático após esclarecimentos.
- Integração efetiva com Slack e e-mail.
- Monitoramento dinâmico de novas cargas.
- Processamento distribuído.
- Comparação entre fornecedores de inteligência artificial.
- Testes automatizados de regressão e carga.
- Governança e monitoramento contínuo.

Essas oportunidades não representam funcionalidades concluídas.

## 16. Considerações finais

A arquitetura foi construída para equilibrar capacidade de interpretação, confiabilidade dos dados, segurança financeira e viabilidade de implementação.

A separação entre inteligência artificial e decisão determinística constitui uma das principais características da solução.

A modularidade permite aprimorar componentes específicos sem reconstruir integralmente o agente.

O protótipo demonstra a viabilidade técnica da abordagem, enquanto a arquitetura proposta para produção estabelece um caminho de evolução condicionado à validação dos processos e requisitos corporativos.
