# ADR 0003 — Registro de atividades do MVP

**Estado** — Proposta

## Contexto

O protótipo precisa registrar tentativas, versões, pareceres e reservas sem depender de rede nos testes. RNF-02 exige rastreabilidade e RNF-03 exige tratamento de escritas incertas.

## Alternativas e decisão proposta

A memória em processo facilita testes, mas perde o histórico ao reiniciar. SQLite oferece transações locais com pouca configuração e limita concorrência de escrita. PostgreSQL suporta múltiplos trabalhadores e exige um serviço adicional.

Manter os testes unitários em memória e propor SQLite para o registro local da fase 1, atrás de uma interface de repositório. PostgreSQL e pgvector continuam previstos para a memória compartilhada da fase 2.

## Consequências e verificação

Restringir o arquivo a um ambiente local protegido fora do Git. Antes de aceitar a proposta, testar retomada, isolamento entre projetos e deduplicação após perda de confirmação. Reavaliar antes de operar com múltiplos trabalhadores.
