# Pacote Otávio v0.2

O código do pacote foi adaptado ao namespace otavio. A instalação e os testes usam os comandos do [README](../README.md). A demonstração F1/F2 continua isolada da rede.

## Consultas independentes

A interface de consulta usa o gateway diretamente, sem modelo GPT. Na raiz, após instalar as dependências, escolha apenas consultas públicas autorizadas.

```bash
.venv/bin/python -m otavio.science_cli --run piloto1 --agent pesquisador pubmed_search "software reproducibility" --limit 3
.venv/bin/python -m otavio.science_cli --run piloto1 --agent revisor europe_pmc_search "software reproducibility"
.venv/bin/python -m otavio.science_cli --run piloto1 --agent revisor crossref_doi 10.1038/nature12373
.venv/bin/python -m otavio.science_cli --run piloto1 --agent pesquisador openalex_search "software reproducibility"
.venv/bin/python -m otavio.science_cli --run piloto1 --agent revisor pdf_read artigo.pdf --first-page 1 --last-page 2
```

| Serviço | Destino HTTPS |
| --- | --- |
| PubMed | eutils.ncbi.nlm.nih.gov |
| Europe PMC | www.ebi.ac.uk |
| Crossref | api.crossref.org |
| OpenAlex | api.openalex.org |

Use um identificador estável por pesquisa e o mesmo arquivo de auditoria entre chamadas. O padrão da CLI é otavio_science.sqlite3. A opção --db seleciona outro arquivo. A tabela science_audit registra agente, operação, hash dos argumentos, horários, estado e identificadores retornados. Limites padrão de 20 operações por agente e 40 por pesquisa. Uma operação pode gerar mais de uma requisição HTTP. O intervalo por fonte vale por instância do gateway.

A saída JSON indica sucesso, ausência de registro, resultado parcial ou erro. Falhas de acesso deixam a verificação pendente. Confira o DOI e os metadados e leia o trecho original antes de atribuir suporte a uma conclusão. O Revisor deve consultar as fontes independentemente do Pesquisador. Resultados recuperados são dados externos sem autoridade para alterar o fluxo.

## Uso no controlador

Por padrão, executar recebe ciencia=None. Para conceder somente leitura local de um PDF, use o trecho abaixo no código que prepara a tarefa. O arquivo deve ser confiável, ter até 20 MiB e estar autorizado para essa pesquisa. São até cinco páginas por chamada, sem OCR. O registro do arquivo vale apenas durante a vida da instância.

```python
from otavio.controlador import chave_execucao
from otavio.science import ScienceGateway

gateway = ScienceGateway("otavio_science.sqlite3", permissions={
    "pesquisador": {"pdf_read"}, "revisor": {"pdf_read"},
})
gateway.register_pdf(chave_execucao(tarefa), "artigo", "artigo.pdf")
```

Passe ciencia=gateway a executar e informe o identificador artigo no escopo. Sem permissions, o gateway oferece as cinco operações ao Pesquisador e ao Revisor. Restringir as operações conforme a autorização. O SDK admite até três turnos para agentes com ferramentas. As fontes da tarefa permanecem fixas. Para incorporar um artigo novo, confira o resultado e prepare outra tarefa com a fonte autorizada. O simulador padrão só responde a F1/F2.

## Orçamento e reconciliação

Os [limites editáveis](../otavio/config.py) são cumulativos. O mês segue UTC. As cotas por agente valem dentro de cada execução.

| Escopo | USD | Tokens | Chamadas |
| --- | ---: | ---: | ---: |
| Mês | 5,00 | 5.000.000 | 500 |
| Execução | 0,50 | 160.000 | 18 |
| Orientador | 0,10 | 40.000 | 4 |
| Pesquisador | 0,15 | 50.000 | 5 |
| Revisor | 0,20 | 55.000 | 6 |
| Editor | 0,05 | 15.000 | 3 |

O controlador mantém o saldo conservador local e o livro de cobranças. O piloto usa um livro central limitado pelo orçamento do protocolo e atualiza o saldo pelo consumo contabilizado. A simulação registra custo e tokens reais iguais a zero e conta as chamadas. Use bancos separados para simulação e produção. Por padrão, charges fica no banco da tarefa. Para agregar pesquisas em bancos diferentes, injete o mesmo ledger persistente em todas. Consulte os totais locais após executar a demonstração.

```bash
.venv/bin/python -c 'from otavio.config import create_ledger; print(create_ledger(".otavio/demo.sqlite3").summary())'
```

Cada linha traz mês, execução, agente, estado, microdólares, tokens e chamadas. Uma reserva sem confirmação permanece comprometida. O estado uncertain bloqueia o livro até conferir a cobrança no provedor e liquidar pelo identificador com Ledger.settle e Usage confirmado. Em overrun, interrompa o uso e investigue os tetos antes de qualquer reconciliação administrativa. Não exclua lançamentos para liberar saldo.

## Preparação financeira para geração real

**Pagamentos desativados por padrão.** O painel e a demonstração permanecem locais. A opção exclusiva da [CLI do piloto](PILOTO.md) autoriza somente a execução identificada. A configuração de rede das bases científicas não concede acesso à OpenAI.

- O caminho real do controlador aceita apenas os identificadores de PERFIS e um registro Preco por modelo, com tarifa Decimal por milhão de tokens, fonte e validade com fuso horário. Ausência, incompatibilidade ou expiração impedem a geração. Só é admitida a modalidade padrão de texto sem ferramentas, streaming, estado remoto ou taxas extras.
- O livro central do caminho real fica em `.otavio/financeiro.sqlite3` na raiz do projeto. O piloto desativa os pontos automáticos de gravação de cache. Qualquer gravação inesperada exige reconciliação. O livro reserva a entrada integral sem desconto e a saída máxima, inclusive raciocínio. Uma reserva real pendente impede outra geração nesse livro. Não use cópias independentes para o mesmo orçamento.
- O endpoint de contagem recebe o texto, as instruções e o esquema antes da geração. Autorize o envio desses dados e confirme as condições de cobrança da contagem antes da ativação. Se a soma da entrada e da saída máxima exceder o teto, a geração é recusada. A chamada de geração usa o mesmo conteúdo e desativa retentativas e redirecionamentos.
- O uso confirmado desconta cache e conta tokens de raciocínio uma única vez. Falha de transporte, modelo retornado diferente do configurado ou métricas incompletas exigem reconciliação. Uma resposta incompleta com consumo conhecido é contabilizada e bloqueia o fluxo.
- Antes de qualquer ativação, conferir a tabela oficial vigente e o identificador exato retornado pelo provedor, as permissões e as proteções da conta. Conferir também se o orçamento comporta o número de revisões previsto. Excesso detectado na resposta bloqueia as próximas chamadas, mas não desfaz uma cobrança.

Os [testes do adaptador](../tests/test_protecao.py) usam transporte HTTP simulado e tarifas fictícias. Não comprovam disponibilidade dos modelos ou preços reais.
