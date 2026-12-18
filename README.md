# Projeto Otávio — laboratório virtual de pesquisa acadêmica

O sistema reunirá agentes especializados para apoiar o pesquisador humano, autoridade científica final. O foco inicial é bioinformática. As [definições do projeto](docs/OTAVIO.md) descrevem o produto completo.

**Estado atual** — O MVP local executa quatro agentes com OpenAI Agents SDK e respostas simuladas. Usa dados fictícios F1/F2, sem credenciais ou chamadas externas.

## Pesquisa personalizada

Na aba Memória, selecione um projeto salvo, informe termos do corpus e escolha **Ensaiar protocolo com quatro agentes**. Veja o [guia do piloto](docs/PILOTO.md) para o relatório, custos e limites.

## Modelos por agente

| Agente | Modelo no SDK | Reasoning effort |
| --- | --- | --- |
| Orientador | `gpt-6.2-sol` | `high` |
| Pesquisador | `gpt-6.2-sol` | `medium` |
| Revisor | `gpt-6.2-sol` | `high` |
| Editor | `gpt-6.1-terra` | `medium` |

A função `equipe()` em [otavio/sdk.py](otavio/sdk.py) aplica esses perfis. A demonstração injeta o simulador em todos os papéis e mantém os níveis configurados. As respostas fictícias não dependem do nível de raciocínio.

## Validar a arquitetura

Na raiz do repositório, com Python 3.12, prepare o ambiente e execute os testes. A instalação pode precisar de acesso ao índice de pacotes. Os testes usam dados fictícios e dispensam rede, banco e chave de API.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
```

## Como começar

1. Abra a raiz do repositório no seu assistente de programação. Se ele não carregar [AGENTS.md](AGENTS.md) automaticamente, peça que leia o arquivo antes de editar.
2. Consulte o [roteiro](ROADMAP.md) e escolha o objetivo da sessão.
3. Descreva o resultado esperado, os limites de acesso e como verificar a entrega.

## Abrir o laboratório no Streamlit

Após instalar as dependências, execute na raiz do projeto com Python 3.12.

```bash
.venv/bin/streamlit run app.py --server.address 127.0.0.1
```

- **Pesquisa** — Defina título, pergunta, período, meta de artigos e orçamento planejado. Salve uma versão na aba Memória ou exporte o protocolo com as consultas em JSON. Esses campos servem ao planejamento e não alteram os limites do controlador.
- **Fontes científicas** — Selecione uma base ou um PDF autorizado, consulte os registros e clique em “Anexar consulta ao protocolo”. As quatro bases dependem das [permissões de rede](docs/INTEGRACOES.md). O PDF é processado no servidor em arquivo temporário. O limite é de 20 MiB e cinco páginas por consulta.
- **Simulação e histórico** — Execute o caso fictício F1/F2, altere o limite de tentativas e confira os pareceres por versão. Exporte o histórico em JSON. O simulador não interpreta a pergunta do protocolo nem os anexos.

- **Memória** — Salve o projeto após anexar as consultas. Pesquise termos presentes nos resumos ou páginas, confira referências e registre pareceres. Consulte o [guia de memória](docs/MEMORIA.md).

Use em ambiente privado de operador único. Sem autenticação, todos os usuários da mesma instância veem o histórico de simulações. Rascunhos não salvos ficam na sessão. O arquivo memoria.sqlite3 guarda projetos salvos. Os bancos painel.sqlite3 e fontes.sqlite3 guardam simulações e auditoria local em .otavio ou no diretório definido em OTAVIO_PAINEL_DIR. O painel não ativa pagamentos.

## Executar a demonstração

Após a instalação, escolha um cenário na raiz.

| Comando | Resultado esperado |
| --- | --- |
| `.venv/bin/python -m otavio` | Três entregas aprovadas, seis chamadas e síntese final |
| `.venv/bin/python -m otavio --cenario correcao` | O Revisor devolve a generalização incorreta. O Pesquisador corrige antes da edição. Oito chamadas |
| `.venv/bin/python -m otavio --cenario bloqueio` | Plano bloqueado, duas chamadas e nenhuma síntese final. Código de saída 2 |

O identificador exibido corresponde à coluna tarefa em `.otavio/demo.sqlite3`. A tabela execucoes contém a entrada, o estado serializado e o saldo. A tabela eventos registra chamadas, versões, respostas e situação. Para consultar a última execução com SQLite, use a consulta abaixo.

```sql
SELECT agente, versao, situacao FROM eventos
WHERE tarefa = (SELECT tarefa FROM execucoes ORDER BY rowid DESC LIMIT 1)
ORDER BY numero
```

O simulador usa respostas previamente definidas. A correção testa o encaminhamento da crítica. A detecção autônoma de erros ainda precisa de avaliação. O banco local contém texto integral sem criptografia. Use apenas dados fictícios. Consulte a [arquitetura](ARCHITECTURE.md) para limites e decisões pendentes.

## Onde encontrar cada informação

| Pergunta | Documento |
| --- | --- |
| Como os quatro agentes dividem o trabalho? | [Perfis científicos do MVP](docs/PERFIS_CIENTIFICOS.md) |
| O que o sistema deve fazer e como avaliar o resultado? | [Requisitos](REQUIREMENTS.md) |
| Como uma tarefa poderia ser processada? | [Arquitetura](ARCHITECTURE.md) |
| Quais acessos são permitidos? | [Segurança](SECURITY.md) |
| Por que uma decisão foi tomada? | [Registros de decisão](docs/adr/README.md) |
| O que já mudou? | [Histórico](CHANGELOG.md) |

## Integrações científicas e orçamento

Consulte o [guia da versão 0.2](docs/INTEGRACOES.md) para pesquisar em quatro bases públicas, ler PDFs locais, configurar permissões e inspecionar reservas e consumo. A demonstração permanece sem consultas externas.
