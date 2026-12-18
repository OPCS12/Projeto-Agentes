# ADR 0002 — Controlar o fluxo científico em Python

**Estado** — Aceita conforme as [diretrizes do responsável pelo projeto, seções 3, 5 e 6](../OTAVIO.md).

## Contexto

O Orientador também produz entregas sujeitas a revisão. A aplicação precisa impedir avanço indevido mesmo diante de uma resposta incorreta do modelo.

## Alternativas

Delegar todo o controle ao Orientador simplificaria a implementação, mas permitiria que o próprio autor liberasse o plano. Centralizar as transições em Python exige contratos explícitos e permite verificar as condições de avanço em testes.

## Decisão e consequências

Usar OpenAI Agents SDK para a delegação e Python para aplicar revisão, aprovações, limites e bloqueios. O Revisor avalia o conteúdo e o humano conserva a decisão científica final. A aplicação precisa vincular pareceres a versões e registrar as transições.

## Verificação

Exercitar RF-04 a RF-08 dos [requisitos](../../REQUIREMENTS.md), incluindo parecer de versão anterior e pontuação alta com problema crítico. Confirmar que tarefas dependentes permanecem sem execução nesses casos.
