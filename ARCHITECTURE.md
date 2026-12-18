# Arquitetura do laboratório virtual

As [diretrizes do projeto](docs/OTAVIO.md) definem uma hierarquia híbrida. O Orientador planeja e delega. O código Python controla dependências, tentativas, aprovação, bloqueio e encerramento. O pesquisador humano mantém a autoridade científica final. A [decisão arquitetural](docs/adr/0002-orquestracao.md) registra os motivos dessa divisão.

## Separação de autoridade

Os [perfis científicos](docs/PERFIS_CIENTIFICOS.md) definem instruções distintas. O controlador aceita planos e delegações do Orientador e pareceres exclusivamente do Revisor. A identidade do emissor deve ser conferida pelo contexto de execução. Um comando incluído no texto do plano não concede permissão para alterar o estado da revisão. Em impasse, registrar o bloqueio e encaminhar a divergência ao pesquisador humano sem liberar dependentes.

## Caminho do primeiro caso de uso

| Autor | Entrega | Verificação independente do Revisor |
| --- | --- | --- |
| Orientador | Plano com pergunta, fontes, tarefas e dependências | Escopo compatível com a pergunta e critérios de comparação explícitos |
| Pesquisador | Quadro de evidências e síntese | Conferência de cada valor e citação no trecho original, inclusive evidências divergentes |
| Editor | Texto revisado para o humano | Preservação do sentido, das fontes, das limitações e das incertezas |

O Pesquisador registra a cobertura das fontes e vincula cada conclusão à evidência correspondente. O Editor recebe a síntese aprovada e registra as mudanças. Se identificar conflito factual, sinaliza a divergência ao Pesquisador. Uma síntese corrigida exige novo parecer antes da retomada da edição. O texto editado também recebe parecer próprio.

Cada linha depende da aprovação da anterior. O Revisor recebe acesso independente às fontes autorizadas. Seu parecer passa por validação em código e pode exigir intervenção humana. Não há autorrevisão do agente produtor. Na expansão, tarefas independentes poderão ocorrer em paralelo. Cada dependência exigirá sua própria aprovação antes da consolidação.

## Contratos propostos para o MVP

- **Tarefa** — Projeto, identificador, objetivo, dependências, agente responsável, fontes autorizadas e limite de tentativas.
- **Entrega** — Identificador, versão, autoria, tarefa, conteúdo, fontes com localização, hipóteses separadas e histórico de pareceres.
- **Parecer** — Identificador e versão da entrega, status, pontuação por critério aplicável, justificativas de inaplicabilidade, limitações e incertezas. Cada achado inclui localização, fundamento, impacto, gravidade e ação recomendada. O parecer justifica a decisão. Listas vazias são explícitas.
- **Registro de atividade** — Projeto, tarefa, tentativa, versão, transição, motivo, duração e consumo quando disponível. Aplicar a [política de dados](SECURITY.md).

| Parecer válido | Ação do controlador |
| --- | --- |
| Aprovado | Liberar dependentes somente se as validações determinísticas passarem e não houver problema crítico. |
| Revisão necessária | Devolver ao autor com as correções e exigir nova versão. Ao esgotar o limite, bloquear. |
| Bloqueado | Suspender o fluxo afetado imediatamente e solicitar intervenção humana. |

Propõe-se contar a entrega inicial como a primeira das três tentativas configuráveis. Uma aprovação na terceira tentativa é válida. Parecer inválido nunca libera a etapa. Após intervenção, registrar a decisão e submeter qualquer versão corrigida a revisão. Validar estrutura, autoria, versão e presença das fontes em código. A fidelidade científica exige também leitura independente e supervisão humana.

## Tecnologias e evolução

Python e OpenAI Agents SDK coordenam modelos GPT. Usar Agents as Tools para delegação, Structured Outputs com Pydantic para contratos, Guardrails para entradas e saídas, Function Tools e MCP para integrações e OpenAI Tracing para acompanhamento. Cada agente terá instruções, ferramentas, permissões, contexto, memória individual e critérios próprios. Podem compartilhar um modelo.

A memória persistente compartilhada em PostgreSQL separará fontes científicas, decisões de projeto, experimentos e revisões. Preservar versões e separar hipóteses de evidências. A recuperação poderá usar pgvector, RAG ou File Search. O backend previsto é FastAPI. Streamlit ou React e Docker ou sandbox permanecem alternativas. O [roteiro](ROADMAP.md) distingue as fases de implantação.

## Arquitetura técnica do MVP

A demonstração usa quatro instâncias de Agent com saídas Pydantic e um [modelo simulado](otavio/simulacao.py). O controlador seleciona diretamente cada agente com Runner.run. A delegação via Agent.as_tool() fica para uma etapa posterior. A seleção direta permite reservar saldo antes de cada turno e evita chamadas aninhadas fora do controle da aplicação.

| Caminho | Responsabilidade | Estado |
| --- | --- | --- |
| [otavio/contratos.py](otavio/contratos.py) | Validar entradas, conteúdo por papel, referência de versão e parecer | Executável |
| [otavio/fluxo.py](otavio/fluxo.py) | Avaliar um par entrega e parecer, manter histórico e calcular reserva | Executável |
| [otavio/prompts](docs/PERFIS_CIENTIFICOS.md) | Instruções individuais e princípios comuns | Documentado |
| [tests/test_fluxo.py](tests/test_fluxo.py) | Simular respostas válidas e inválidas sem rede | Executável |
| [otavio/controlador.py](otavio/controlador.py) | Coordenar turnos, orçamento e persistência SQLite | Executável |
| [otavio/sdk.py](otavio/sdk.py) | Construir agentes e executar turnos isolados do SDK | Executável |
| [tests/test_mvp.py](tests/test_mvp.py) | Exercitar fluxo integrado, falhas e persistência | Executável |

### Fronteiras de confiança e comunicação

1. O controlador revalida a tarefa antes de qualquer chamada. O exemplo usa escopo e fontes fixos. O modelo recebe apenas a tarefa corrente, a referência e seu histórico. Por padrão não há ferramentas. O [gateway opcional](docs/INTEGRACOES.md) habilita operações autorizadas para Pesquisador e Revisor.
2. O adaptador combina regras comuns e instruções específicas. Usa Plano, Sintese, Edicao ou Parecer como saída estruturada. Cada execução tem um turno sem ferramentas ou até três com ferramentas, limite de 90 segundos e tracing desativado.
3. O controlador associa autoria e versão à entrega. O Revisor recebe uma chamada independente com a entrega e as fontes. A função decidir verifica a referência e o emissor. O controlador grava o resultado antes da etapa seguinte.

### Máquina de estados

```mermaid
stateDiagram-v2
    [*] --> Orientador
    Orientador --> Pesquisador: plano aprovado
    Pesquisador --> Editor: síntese aprovada
    Editor --> Concluido: edição aprovada
    Orientador --> Orientador: corrigir plano
    Pesquisador --> Pesquisador: corrigir síntese
    Editor --> Editor: corrigir texto
    Orientador --> Bloqueado: impasse ou limite
    Pesquisador --> Bloqueado: impasse ou limite
    Editor --> Bloqueado: impasse ou limite
```

Cada seta exige entrega e parecer da mesma versão. A fase indica o autor atual. O controlador distinguirá produção e espera de parecer por eventos separados. As correções mantêm o identificador e incrementam a versão. Apenas uma aprovação válida encerra a etapa com sucesso. Em conflito factual detectado pelo Editor, bloquear a edição e abrir uma tarefa vinculada de correção da síntese. Invalidar dependências desatualizadas antes de retomar. A demonstração bloqueia a aprovação com divergência pendente. A abertura automática de tarefa vinculada ainda não foi implementada.

O modelo adota como proposta notas inteiras de 0 a 5, de insuficiente a plenamente atendido. Uma nota nula exige justificativa. Não há média de aprovação. Achados Crítico, Major ou Minor exigem resolução. Sugestões são opcionais. Parecer incompatível, fonte desconhecida ou versão antiga gera erro sem avançar o estado. O controlador deverá registrar a rejeição, suspender o fluxo e impedir novas chamadas automáticas. Cobertura de identificadores não comprova fidelidade científica.

### Persistência, rastreabilidade e falhas

O controlador usa SQLite local como experimento da [proposta de registro](docs/adr/0003-registro-local.md). Uma chave única por projeto e tarefa impede repetir a mesma execução. Antes de chamar o SDK, grava na mesma transação a reserva e o evento pendente com número, versão, agente e hash das instruções. Ao retornar, grava a resposta, o consumo informado e o novo estado atomicamente. Falhas bloqueiam a execução e registram o tipo da exceção. Interrupção abrupta pode deixar operação pendente. A reconciliação ainda é manual.

O banco de demonstração guarda dados fictícios em texto aberto. A separação por chave não substitui autenticação e autorização. Antes de usar dados reais, separar eventos e conteúdo protegido, implementar isolamento de acesso e retomada humana auditável.

### Orçamento e testes

A demonstração reserva 10 mil tokens e mil milionésimos de dólar fictícios por chamada, com saldo inicial para 18 chamadas. O [livro de cobranças](docs/INTEGRACOES.md) verifica cotas mensais, por execução e por agente a cada chamada do modelo. No saldo local, a reserva inteira é debitada mesmo quando o simulador informa consumo zero. O saldo insuficiente impede a chamada. Esses números não representam preços ou limites garantidos de uma API. O [adaptador financeiro](docs/INTEGRACOES.md) permanece desligado. Ele exige tarifas vigentes, conta a entrada, limita a saída, desativa retentativas e reconcilia o consumo em livro próprio.

A [suíte integrada](tests/test_mvp.py) verifica correção, persistência após reabertura, bloqueio, saldo, falha, entrada inválida e isolamento de identificadores. Os [testes unitários](tests/test_fluxo.py) exercitam contratos e transições. Restam testes com concorrência, interrupções abruptas e avaliação científica independente de respostas reais.

## Painel Streamlit

O [painel](app.py) usa [operações locais](otavio/painel.py) e isola a simulação das consultas manuais. O operador inicia cada consulta. O protocolo fica na sessão e o controlador recebe apenas dados fictícios. O histórico local compartilhado exige uso privado.

## Memória científica

A [camada de memória](otavio/memoria.py) mantém protocolos e registros em SQLite. Uma transação de escrita verifica a versão base e salva o protocolo, os registros e o índice FTS5. A chave de deduplicação combina origem, identificador e hash de PDF. Consultas de bases diferentes conservam sua proveniência. A busca usa BM25 e seleciona frases dos resumos ou páginas da versão. Memoria.tarefa converte o contexto recuperado em Tarefa com fontes rastreáveis. A geração local extrativa usa esse contrato sem acionar modelos pagos. A [interface](otavio/biblioteca.py) registra a revisão humana e separa simulações de literatura. Ver [ADR 0004](docs/adr/0004-memoria.md).
