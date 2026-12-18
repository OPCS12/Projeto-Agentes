# Memória científica local

1. Na aba **Pesquisa**, preencha título e pergunta. Em **Fontes científicas**, consulte uma base ou leia um PDF autorizado e anexe o resultado. O protocolo mantém as consultas e os metadados originais.
2. Em **Memória**, clique em **Salvar projeto**. Após uma alteração, salve uma nova versão. Ao voltar, escolha o projeto e clique em **Abrir última versão**. Salve antes de trocar de projeto. A troca substitui o rascunho da sessão.
3. Confira os registros da biblioteca. Para uma fonte com DOI, use **Conferir DOI e título no Crossref**. A operação envia o DOI ao Crossref e registra a resposta. Compare também autores, datas, retratações e o texto original. A correspondência do título e DOI não valida conclusões.
4. Use palavras do idioma do documento em **Recuperar evidências**. A síntese reúne até cinco trechos literais, ordenados por relevância textual, com fonte e posição no texto armazenado. Exemplo reproduzível no PubMed com a consulta `42284220[PMID]` e a busca local `research`. Metadados sem resumo não produzem citações. Resumos e páginas podem estar abreviados pelo gateway.
5. Registre hipóteses, lacunas, decisões, experimentos e evidências no diário. Evidências exigem uma citação literal de uma fonte da versão. Verifique manualmente a relação entre a citação e a interpretação. O parecer humano identifica o rascunho e mantém a justificativa. A versão original continua disponível.
6. Para documentar um teste do laboratório, selecione uma execução em **Simulação e histórico** e use **Arquivar simulação selecionada e custos** em Memória. O registro preserva versões, pareceres e custos por agente do exemplo fictício. As simulações não entram no índice científico.
7. Use **Exportar memória completa** para baixar as versões, fontes e registros em JSON. O arquivo contém texto dos documentos consultados. Proteja-o como material de pesquisa.

## Armazenamento e limites

O SQLite com FTS5 armazena o histórico em `.otavio/memoria.sqlite3` ou em OTAVIO_PAINEL_DIR. A persistência vale enquanto o diretório existir. Faça backup com o aplicativo parado antes de substituir o ambiente. A exportação JSON serve para consulta e não há importação automática. PDFs originais não são copiados para o banco.

O aplicativo pressupõe um único operador. O banco não possui criptografia própria nem autenticação. As consultas são filtradas por projeto e versão. O operador pode abrir todos os projetos locais. Não use dados sensíveis em instâncias compartilhadas.
