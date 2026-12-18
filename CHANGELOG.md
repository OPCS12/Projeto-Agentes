# Histórico de alterações

## Ainda não lançado

- Conectados protocolos salvos ao controlador com ensaio extrativo local e piloto pago opcional por execução. Incluídas tarifas por modelo e validações de orçamento.

## v0.3.0 — Memória científica local

- Adicionada memória científica local por projeto, com protocolos versionados, conferência de referências, síntese extrativa, diário, pareceres e exportação.

## v0.2.0 — MVP com integrações científicas e interface Streamlit

### Adicionado

- Guia de uso e instruções obrigatórias para assistentes de desenvolvimento.
- Propostas de arquitetura, requisitos com critérios de aceitação e roteiro de desenvolvimento.
- Política de segurança e permissões.
- [Registro inicial](docs/adr/0001-documentacao-versionada.md) sobre a manutenção do contexto entre sessões.
- Cenários fictícios de validação, resposta e recusa para orientar a definição do primeiro caso de uso do projeto Otávio.

### Alterado

- Substituídos os exemplos genéricos pela proposta de síntese de evidências do [projeto Otávio](docs/OTAVIO.md). Documentados o escopo do MVP, os controles de revisão e as quatro fases do produto.

- Incorporados os [perfis científicos](docs/PERFIS_CIENTIFICOS.md) do Orientador e do Revisor, com dez critérios, quatro níveis de gravidade e encaminhamento de impasses ao pesquisador humano.
- Completados os quatro perfis do MVP com as instruções do Pesquisador e do Editor, ferramentas prioritárias, critérios editoriais e princípios compartilhados.

- Detalhada a arquitetura técnica do MVP. Separadas as instruções dos quatro agentes e adicionados contratos Pydantic, modelo de revisão, reserva de orçamento e testes locais.

### MVP local

- Integrados quatro agentes ao OpenAI Agents SDK com modelo simulado, controlador de revisão, registro SQLite e cenários de aprovação, correção e bloqueio.
- Configurados modelos e níveis de raciocínio por agente no SDK, mantendo a demonstração local simulada.

### Integrações v0.2

- Integrados controle financeiro persistente por chamada, cotas científicas, auditoria, consultas bibliográficas e leitura de PDFs. Adicionados os testes do pacote e cenários do SDK com ferramentas simuladas.

### Proteção financeira

- Adicionado controle de geração por modelo com contagem prévia, validação de tarifas, reserva exclusiva e testes HTTP simulados. Pagamentos permanecem desligados.

### Interface Streamlit

- Adicionados planejamento de pesquisa, consulta de bases e PDFs, anexos, simulação F1/F2, histórico de pareceres e exportações JSON.
