# ADR 0004 — Memória científica local com SQLite FTS5

**Estado** — Proposta implementada para avaliação local.

## Contexto e alternativas

O piloto exige reabrir projetos e conferir cada citação sem chamadas pagas. Uma coleção em sessão se perde ao reiniciar. PostgreSQL e pgvector permitem compartilhamento e pesquisa vetorial, mas exigem infraestrutura adicional. SQLite FTS5 permite busca lexical e transações locais com o Python do MVP.

## Decisão proposta

Guardar versões imutáveis, consultas originais e um índice textual por projeto e versão. Gerar rascunhos extrativos a partir de trechos recuperados. Não indexar hipóteses, pareceres ou dados simulados como literatura.

## Consequências e verificação

Termos equivalentes em outros idiomas podem não aparecer. Os dados permanecem locais e a repetição de versões aumenta o uso de disco. Os testes de memória cobrem reabertura, referências, conflitos de edição e isolamento. Reavaliar o armazenamento para múltiplos usuários e recuperação semântica.
