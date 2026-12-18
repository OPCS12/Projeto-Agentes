# Sistema Multiagente de Inteligência Artificial para Pesquisa Acadêmica

## 1. Visão geral

Desenvolver um sistema multiagente de inteligência artificial capaz de simular a dinâmica de uma equipe de pesquisa acadêmica. O sistema deverá reunir agentes especializados que colaborem de forma coordenada nas diferentes etapas do processo científico, desde o planejamento da pesquisa até a produção e revisão de artigos acadêmicos.

A arquitetura deverá ser modular, escalável, auditável e extensível, permitindo sua aplicação em diferentes áreas do conhecimento, com interesse inicial em bioinformática.

O sistema deverá atuar como um laboratório virtual de pesquisa, mantendo o pesquisador humano como autoridade científica final.

## 2. Objetivos

- Automatizar e auxiliar atividades relacionadas à pesquisa acadêmica.
- Desenvolver agentes especializados com responsabilidades e ferramentas próprias.
- Estabelecer mecanismos de colaboração entre agentes.
- Implementar revisão científica obrigatória em todas as etapas.
- Reduzir alucinações e inconsistências científicas.
- Garantir rastreabilidade das evidências e referências utilizadas.
- Manter memória persistente dos projetos de pesquisa.
- Promover rigor metodológico e reprodutibilidade científica.
- Permitir a integração de ferramentas e modelos especializados.

## 3. Arquitetura multiagente

O sistema deverá utilizar uma arquitetura hierárquica híbrida, combinando processos sequenciais, paralelos e iterativos.

O agente orientador será responsável pelo planejamento e pela coordenação da equipe. Os demais agentes executarão tarefas especializadas conforme as necessidades de cada projeto.

O agente revisor atuará transversalmente, avaliando obrigatoriamente as entregas de todos os demais agentes, inclusive as do orientador.

O fluxo de execução deverá ser controlado programaticamente, impedindo que etapas sejam concluídas sem passar pela revisão correspondente.

## 4. Equipe de agentes

| Agente        | Responsabilidades                                                                                                                           |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| Orientador    | Planejamento estratégico, formulação de objetivos, decomposição de tarefas, delegação e acompanhamento da pesquisa.                         |
| Pesquisador   | Busca bibliográfica, levantamento do estado da arte, identificação de lacunas científicas e síntese de evidências.                          |
| Metodologista | Formulação de hipóteses, desenho experimental, seleção de métodos e avaliação de vieses.                                                    |
| Analista      | Processamento de dados, execução de códigos, análises estatísticas, geração de gráficos e interpretação de resultados.                      |
| Redator       | Produção de artigos científicos, relatórios, dissertações e outros documentos acadêmicos.                                                   |
| Editor        | Refinamento textual, padronização acadêmica, organização estrutural e formatação dos documentos.                                            |
| Revisor       | Avaliação crítica e independente de todas as entregas, identificação de erros, solicitação de correções e controle de qualidade científica. |

Cada agente deverá possuir:

- Papel e objetivos específicos.
- Instruções de sistema individualizadas.
- Ferramentas e permissões próprias.
- Acesso ao conhecimento relevante.
- Memória individual e compartilhada.
- Formatos estruturados de entrada e saída.
- Critérios de avaliação específicos.

Não será necessário treinar um modelo distinto para cada agente. A especialização poderá ocorrer por meio de instruções, ferramentas, contextos e configurações individualizadas.

## 5. Revisão científica contínua

O agente revisor deverá participar obrigatoriamente de todas as etapas do processo científico, e não apenas da revisão do produto final.

O ciclo de execução deverá seguir esta lógica:

1. O agente recebe uma tarefa.
2. O agente executa a tarefa e produz uma entrega.
3. A entrega é encaminhada ao revisor.
4. O revisor avalia a qualidade e identifica eventuais problemas.
5. Caso necessário, a entrega retorna ao agente responsável para correção.
6. O processo é repetido até a aprovação ou encaminhamento para avaliação humana.
7. Somente após a aprovação a próxima etapa dependente poderá ser iniciada.

O revisor deverá emitir pareceres estruturados contendo:

- Status da avaliação.
- Pontuação por critérios.
- Problemas identificados.
- Gravidade dos problemas.
- Correções solicitadas.
- Justificativa da decisão.

Os possíveis status serão:

- **Aprovado:** permite o prosseguimento.
- **Revisão necessária:** devolve a tarefa ao agente responsável.
- **Bloqueado:** solicita intervenção humana.

Inicialmente, sugere-se um limite configurável de três tentativas por etapa, evitando ciclos infinitos e consumo excessivo de recursos.

Problemas críticos deverão impedir a aprovação independentemente da pontuação obtida.

A revisão deverá utilizar critérios adaptados à natureza de cada tarefa. O revisor deverá ter acesso independente às evidências e ferramentas necessárias para verificar as entregas.

## 6. Orquestração dos agentes

O framework principal será o **OpenAI Agents SDK**, utilizando Python como linguagem de desenvolvimento.

A implementação deverá combinar:

- Agents as Tools para delegação de tarefas especializadas.
- Orquestração via Python para controle dos fluxos obrigatórios.
- Structured Outputs para padronização das entregas.
- Function Tools para integração com ferramentas externas.
- Guardrails para validação de entradas e saídas.
- Tracing para acompanhamento das execuções.
- Human-in-the-loop para intervenção humana.

O agente orientador poderá definir estratégias e distribuir tarefas, mas as regras de revisão, aprovação, bloqueio e encerramento deverão ser controladas pelo código da aplicação.

Não utilizar inicialmente LangChain, LangGraph ou CrewAI, priorizando uma implementação centralizada no OpenAI Agents SDK.

## 7. Memória e gerenciamento do conhecimento

O sistema deverá possuir memória persistente compartilhada entre os agentes, organizada em quatro categorias:

### Memória científica

Artigos, livros, teses, referências bibliográficas, evidências e outros materiais acadêmicos.

### Memória de projeto

Objetivos, hipóteses, estratégias, tarefas, decisões e progresso das pesquisas.

### Memória experimental

Datasets, códigos, parâmetros, resultados, gráficos e histórico de experimentos.

### Memória de revisão

Pareceres, erros identificados, correções solicitadas, versões anteriores e decisões de aprovação.

A recuperação de conhecimento poderá utilizar RAG, permitindo que os agentes consultem informações relevantes sem precisar carregar todo o conteúdo no contexto de cada execução.

As hipóteses ainda não verificadas deverão permanecer separadas das evidências científicas confirmadas.

Cada entrega deverá possuir identificação, versão, autoria do agente, fontes utilizadas e histórico de revisão.

## 8. Ferramentas e integrações

O sistema deverá permitir a integração progressiva com:

- PubMed.
- OpenAlex.
- Semantic Scholar.
- Google Scholar, por meios de acesso compatíveis.
- Crossref.
- Zotero.
- GEO.
- SRA.
- Leitores de documentos e PDFs.
- Ferramentas de busca na internet.
- Interpretadores Python e R.
- Ferramentas estatísticas.
- Bancos de dados científicos.
- Servidores MCP.
- Repositórios GitHub.

Para aplicações em bioinformática, considerar também ferramentas como Scanpy, Seurat e modelos especializados, conforme as necessidades dos projetos.

A execução de códigos deverá ocorrer em ambientes controlados e isolados.

## 10. Stack tecnológica

| Componente                  | Tecnologia                 |
| --------------------------- | -------------------------- |
| Linguagem                   | Python                     |
| Framework multiagente       | OpenAI Agents SDK          |
| Modelos generativos         | OpenAI GPT                 |
| Orquestração                | Python                     |
| Saídas estruturadas         | Pydantic                   |
| Banco de dados              | PostgreSQL                 |
| Banco vetorial              | pgvector                   |
| Recuperação de conhecimento | RAG / File Search          |
| Busca na internet           | Web Search Tool            |
| Integração de ferramentas   | Function Tools e MCP       |
| Monitoramento               | OpenAI Tracing             |
| Backend                     | FastAPI                    |
| Frontend                    | Streamlit ou React         |
| Versionamento               | Git e GitHub               |
| Isolamento de execução      | Docker ou ambiente sandbox |
|                             |                            |

## 11. Princípios de desenvolvimento

- Modularidade e baixo acoplamento.
- Especialização de responsabilidades.
- Revisão obrigatória de todas as etapas.
- Rastreabilidade das evidências científicas.
- Persistência e versionamento das entregas.
- Transparência das decisões.
- Reprodutibilidade experimental.
- Controle do consumo de tokens e custos.
- Prevenção de ciclos infinitos.
- Proteção de dados de pesquisa.
- Supervisão humana.
- Proibição de fabricação de referências e resultados científicos.

O revisor também estará sujeito a erros. Por isso, suas avaliações deverão ser complementadas por validações determinísticas, consultas independentes às fontes e supervisão humana.

## 12. Roadmap de desenvolvimento

### Fase 1 — MVP

- Implementar o agente orientador.
- Implementar o agente pesquisador.
- Implementar o agente revisor.
- Implementar o agente editor.
- Desenvolver o ciclo obrigatório de revisão.
- Configurar saídas estruturadas.
- Implementar registro básico das atividades.

### Fase 2 — Conhecimento científico

- Integrar bases científicas.
- Implementar RAG.
- Desenvolver memória persistente.
- Implementar validação de referências.
- Registrar pareceres e versões das entregas.

### Fase 3 — Ampliação da equipe

- Implementar o agente metodologista.
- Implementar o agente analista.
- Implementar o agente redator.
- Integrar ferramentas de execução de código.
- Desenvolver fluxos paralelos e experimentais.

### Fase 4 — Aperfeiçoamento

- Investigar a integração com Jev.
- Desenvolver interface de gerenciamento de pesquisas.
- Implementar monitoramento de custos e desempenho.
- Aprimorar mecanismos de intervenção humana.
- Realizar avaliações sistemáticas da arquitetura.

## 13. Avaliação do sistema

O desempenho deverá ser avaliado considerando:

- Precisão científica.
- Fidelidade das citações.
- Qualidade metodológica.
- Capacidade de identificar erros.
- Taxa de alucinação.
- Qualidade das entregas.
- Reprodutibilidade.
- Consumo de tokens.
- Custo computacional.
- Tempo de execução.
