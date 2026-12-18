# Registros de decisões arquiteturais

Um ADR registra uma escolha duradoura, seus motivos e custos. Consulte este índice antes de propor mudanças na arquitetura.

| ID | Decisão | Estado |
| --- | --- | --- |
| 0001 | [Manter a documentação junto ao projeto](0001-documentacao-versionada.md) | Aceita |
| 0002 | [Controlar o fluxo científico em Python](0002-orquestracao.md) | Aceita |
| 0003 | [Registro de atividades do MVP](0003-registro-local.md) | Proposta |
| 0004 | [Memória científica local](0004-memoria.md) | Proposta |

## Como registrar uma decisão

1. Copie o [modelo](modelo.md) para um arquivo com o próximo número disponível e um título curto, como `0002-titulo-da-decisao.md`.
2. Descreva uma decisão por arquivo. Compare alternativas pelos mesmos critérios e indique os requisitos afetados.
3. Adicione o link ao índice com estado **Proposta**. Registre a justificativa e a referência da aprovação ou rejeição ao mudar para **Aceita** ou **Rejeitada**.
4. Para substituir uma decisão aceita, crie outro ADR. Quando ele for aceito, marque o anterior como **Substituída** e crie links nos dois sentidos. Preserve a justificativa original.
5. Atualize a [arquitetura](../../ARCHITECTURE.md) e o [histórico](../../CHANGELOG.md) quando aplicável.
