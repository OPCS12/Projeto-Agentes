# Piloto supervisionado

Abra um protocolo salvo na aba Memória e informe termos presentes nas fontes. O ensaio local envia a pergunta salva e até cinco trechos ao controlador. O Orientador organiza a tarefa, o Pesquisador reproduz citações, o Editor preserva o texto e o Revisor confere igualdade textual. Os registros do diário distinguem teste técnico e avaliação com GPT. Não há avaliação científica automática no ensaio.

## OTAVIO-PILOTO-001

O ensaio local de 18/12/2026 investigou práticas de reprodutibilidade em bioinformática. A consulta PubMed foi `("reproducible research"[Title/Abstract] OR reproducibility[Title]) AND bioinformatics[Title/Abstract] AND 2020:2026[dp] AND hasabstract`. Os dez primeiros resultados tiveram DOI e título conferidos pelo Crossref. A busca local `reproducibility workflow software version documentation` selecionou cinco trechos de três resumos.

- [TAFFISH](https://doi.org/10.1093/bioinformatics/btag825) descreve o arquivamento conjunto de software, dados de teste, registros de comandos e somas de verificação.
- [hpci](https://doi.org/10.1093/bioinformatics/btag720) apresenta integração contínua em ambientes de computação de alto desempenho.
- [Vínculos entre artigos e código](https://doi.org/10.1093/bioinformatics/btag565) propõe relacionar etapas executáveis às respectivas descrições no artigo.

Essas observações são exploratórias. Três trechos vieram de um mesmo trabalho. O recorte de dez resumos e a busca lexical não permitem comparar a eficácia das práticas. A conferência bibliográfica não substitui leitura integral ou revisão por pares. O ensaio concluiu seis turnos locais sem chamadas externas de geração.

## Tarifas e autorização

[Preços oficiais](https://developers.openai.com/api/docs/pricing/) consultados em 18/12/2026, modalidade Standard, contexto curto. Valores em USD por milhão de tokens.

| Modelo | Entrada | Entrada em cache | Saída |
| --- | ---: | ---: | ---: |
| GPT-6.2 Sol | 2,00 | 0,10 | 10,00 |
| GPT-6.1 Terra | 1,00 | 0,05 | 5,00 |

A [tabela](../otavio/tarifas.py) expira em 17/01/2027 UTC por precaução local. Cada chamada admite até 15 mil tokens totais, com até 4.096 de saída. O livro limita a pesquisa ao menor valor entre o protocolo e US$ 0,50. Seis chamadas no máximo técnico por chamada custariam até US$ 0,345224 antes de correções, mas os limites individuais podem interromper a execução. Não há garantia de conclusão. O adaptador bloqueia se houver divergência de modelo, gravação de cache ou modalidade inesperada.

Use a chave pessoal OPENAI_API_KEY em segredo do ambiente restrito a api.openai.com. Não inclua a chave em arquivos ou no terminal. A CLI local usa o identificador completo do projeto exportado, a versão e os termos de recuperação.

```bash
.venv/bin/python -m otavio.piloto ID_DO_PROJETO 1 "reproducibility workflow software version documentation"
```

Somente após conferir permissões, tarifas, modalidade, cota e autorização de transmissão, acrescente `--autorizar-envio-e-custo` para uma execução real. Esse modo transmite à OpenAI as instruções, título, pergunta, trechos selecionados e histórico da execução para contagem e geração. Não habilita ferramentas externas. Cada nova execução recebe um identificador próprio e poderá consumir nova cota. Em bloqueio, examine o diário e a [reconciliação financeira](INTEGRACOES.md) antes de repetir. O painel não expõe o comando pago.
