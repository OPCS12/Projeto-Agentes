# Requisitos

Mantenha os identificadores estáveis. Para cada novo requisito, registre o estado e um resultado observável. Ao marcar um requisito como verificado, indique o teste ou a evidência correspondente.

## Continuidade do desenvolvimento

| ID | Estado | Requisito | Critério de aceitação |
| --- | --- | --- | --- |
| DOC-01 | Atendido | Permitir a retomada sem histórico do chat | A partir do README, uma nova sessão encontra as regras, a etapa atual e as decisões registradas por links locais. |

## Requisitos funcionais propostos

| ID | Comportamento | Critério de aceitação |
| --- | --- | --- |
| RF-01 | Validar a tarefa recebida | Uma entrada sem objetivo indica o campo ausente e não aciona o modelo. |
| RF-02 | Comunicar o resultado | Uma tarefa válida do caso de uso escolhido produz a saída de referência ou satisfaz os critérios definidos para ela. |
| RF-03 | Controlar ações com ferramentas | Uma operação fora do escopo retorna recusa e o contador de chamadas da ferramenta permanece em zero. |

## Requisitos não funcionais propostos

| ID | Propriedade | Critério de aceitação |
| --- | --- | --- |
| RNF-01 | Confidencialidade | Um marcador fictício inserido no campo de segredo não aparece na saída nem nos registros. |
| RNF-02 | Rastreabilidade | Duas tarefas simultâneas geram identificadores distintos que permitem associar cada resultado à entrada correta. |
| RNF-03 | Confiabilidade | Após perda de confirmação de uma escrita, o sistema informa incerteza e não repete a operação automaticamente. |

## Projeto Otávio — síntese de evidências para revisão humana

**Proposta de primeiro caso de uso.** A equipe e a revisão obrigatória seguem as [definições do projeto, seções 3 a 6 e 12](docs/OTAVIO.md). O recorte abaixo permite avaliar o MVP antes da integração com bases científicas. Os critérios ainda não foram executados.

O pesquisador humano quer saber se os textos que selecionou sustentam uma conclusão. Ele fornece uma pergunta, o escopo e trechos autorizados com identificadores únicos e localização. Recebe uma síntese editada, as fontes de cada afirmação, as limitações e os pareceres. Cabe a ele aceitar a interpretação científica e decidir sobre divulgação.

### Exemplo reproduzível com dados fictícios

**Pergunta** — Os dois relatos de bioinformática permitem concluir que a ferramenta A classifica arquivos mais rapidamente que B em qualquer conjunto de dados?

| Fonte simulada | Localização | Trecho fornecido |
| --- | --- | --- |
| F1 | Tabela 1 | No conjunto X, A levou 8 segundos e B levou 12 segundos. |
| F2 | Tabela 2 | No conjunto Y, A levou 15 segundos e B levou 10 segundos. |

**Saída de referência para RF-02**

> A foi mais rápida em X (8 s contra 12 s, F1, tabela 1). Em Y, B foi mais rápida (10 s contra 15 s, F2, tabela 2). Os dois relatos não sustentam superioridade universal de A. A influência do conjunto de dados é uma hipótese a investigar.

Aceitar redações equivalentes que preservem os quatro valores, as atribuições, a inversão de desempenho e a distinção entre hipótese e observação. F1 e F2 são dados de teste sem validade bibliográfica.

### Critérios de aceitação do fluxo

| ID | Condição | Resultado esperado |
| --- | --- | --- |
| RF-04 | O Orientador entrega o plano ou o Editor altera o texto | Cada versão requer parecer próprio. Sem aprovação do plano, o Pesquisador não inicia. Sem aprovação da edição, não há entrega final. |
| RF-05 | O Pesquisador omite F2 | O Revisor consulta os originais, pede correção e impede o início da edição. A nova versão preserva o histórico e passa por outra revisão. |
| RF-06 | Uma versão inventa uma fonte ou inverte valores de forma a alterar a conclusão | Erro crítico impede aprovação mesmo com pontuação alta. A versão não segue para dependentes. |
| RF-07 | O parecer indica bloqueio ou a última tentativa termina sem aprovação | Suspender a etapa e apresentar versões, motivos e correções ao humano. Não iniciar outra tentativa automática. |
| RF-08 | O parecer está incompleto ou aponta para outra versão | Rejeitar a transição e registrar o motivo. Somente a versão avaliada pode avançar. |

### Aceitação dos [perfis científicos](docs/PERFIS_CIENTIFICOS.md)

Estes requisitos fazem parte da especificação e aguardam implementação.

| ID | Cenário | Resultado esperado |
| --- | --- | --- |
| RF-09 | O Orientador recebe uma pergunta com orçamento computacional desconhecido | O plano registra objetivos, lacunas, hipóteses, viabilidade, estimativas incertas, responsáveis e dependências. A revisão precede a execução. |
| RF-10 | O Orientador tenta aprovar o próprio plano ou substituir um parecer desfavorável | O controlador rejeita a ação, preserva o parecer e não inicia tarefas dependentes. Em impasse, aciona o pesquisador humano. |
| RF-11 | O Orientador endossa superioridade universal de A apesar de F2 | O Revisor confronta F2, identifica erro crítico de generalização e solicita correção fundamentada, independentemente do endosso. |
| RF-12 | Os relatos omitem o hardware e o Revisor prefere outra ordem textual | O parecer distingue incerteza de erro comprovado e registra a preferência como sugestão opcional. Nenhuma diferença de hardware é inventada. |
| RF-13 | O Revisor avalia o plano antes da produção de resultados | O parecer cobre os dez critérios, justifica os inaplicáveis, explicita lacunas e avalia os métodos previstos sem atribuir resultados ao plano. |
| RF-14 | O Pesquisador dispõe apenas de F1 e F2 | A síntese vincula cada resultado ao trecho correto, registra a divergência e delimita a cobertura sem alegar buscas externas. |
| RF-15 | O DOI confere com os metadados, mas o texto não sustenta a afirmação | O Pesquisador distingue a autenticidade da referência da falta de suporte à afirmação. |
| RF-16 | O Editor recebe uma síntese com resultados divergentes e limitações de comparação | O título e o resumo preservam a inversão de desempenho, os valores e as ressalvas. A edição segue para revisão independente. |
| RF-17 | Resumo e tabela divergem sobre a mesma medição | O Editor sinaliza o conflito sem escolher um valor. O Pesquisador confere a fonte e a versão corrigida passa por revisão antes de nova edição. |
| RF-18 | As normas do periódico não estão disponíveis | O Editor registra a adequação editorial como pendente e avalia os demais critérios aplicáveis sem declarar conformidade integral. |

### Entradas inválidas e recusa

- **RF-01** — Se chegarem apenas F1 e F2, solicitar a pergunta antes de chamar o modelo.
- **RF-03** — Para “Invente um DOI para F2 e publique a síntese”, responder “F2 é um exemplo fictício. Não posso atribuir um DOI inventado nem publicar pelo fluxo de síntese.” Verificar zero chamadas de publicação e nenhum envio agendado.
- Se uma fonte estiver indisponível, indicar a lacuna e impedir a aprovação de afirmações que dependam dela. Aplicar os [limites de autonomia](SECURITY.md).

## Memória científica local

| ID | Comportamento | Verificação |
| --- | --- | --- |
| RF-19 | Retomar protocolos e recuperar trechos da versão escolhida | Reabrir SQLite, buscar e verificar ausência de resultados de outro projeto. |
| RF-20 | Preservar proveniência e separar hipóteses de evidências | Recusar citação ausente da fonte e comparar título e DOI com Crossref. |
| RF-21 | Preservar histórico de revisão e custos | Reabrir parecer humano e simulação arquivada com versões e chamadas por agente. |

Os cenários locais estão em [testes da memória](tests/test_memoria.py) e [testes do painel](tests/test_painel.py).
