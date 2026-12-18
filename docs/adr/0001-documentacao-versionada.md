# ADR 0001 — Manter a documentação junto ao projeto

**Estado** — Aceita por solicitação explícita do responsável pelo projeto ao definir a documentação inicial.

## Contexto

Conversas e modelos podem mudar entre tarefas. O requisito [DOC-01](../../REQUIREMENTS.md) exige que uma nova sessão consiga recuperar as orientações sem depender do chat anterior.

## Alternativas

Manter decisões apenas no chat facilita o registro imediato, mas exige acesso à conversa original. Uma wiki separada permite consulta compartilhada, mas exige sincronização com a revisão do código. Arquivos Markdown no repositório permitem revisar instruções e implementação em conjunto.

## Decisão

Manter [AGENTS.md](../../AGENTS.md) na raiz como ponto de entrada obrigatório para assistentes. Usar o [README](../../README.md) como índice para pessoas e registrar escolhas arquiteturais neste diretório.

## Consequências e verificação

As alterações relevantes exigem revisão da documentação. Assistentes sem leitura automática precisam receber uma instrução explícita para abrir AGENTS.md. Verifique a continuidade partindo do README e localizando as regras, o roteiro e este registro sem consultar conversas anteriores.
