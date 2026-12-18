# Roteiro de desenvolvimento

## Preparação

- [x] **1. Documentar a base do projeto.** O [README](README.md) permite localizar orientações e decisões.
- [x] **2. Especificar o primeiro caso de uso.** Os [requisitos](REQUIREMENTS.md) registram a proposta de síntese, entradas, saída, recusa e revisão. O exemplo foi exercitado com respostas simuladas.
- [x] **3. Detalhar a arquitetura mínima.** [Contratos, transições, armazenamento e consumo](ARCHITECTURE.md) especificados. Modelo de referência com [testes locais](README.md).

## Implementação conforme a seção 12 das [definições do projeto](docs/OTAVIO.md)

- [x] **Fase 1 — MVP local simulado.** [Executar os três cenários](README.md) com quatro agentes, revisão obrigatória, saídas estruturadas e registro SQLite. A validação científica com modelos reais permanece pendente.
- [x] **Fase 2 — Conhecimento científico local.** [Memória versionada](docs/MEMORIA.md), validação bibliográfica, recuperação textual e síntese extrativa com citações. Busca vetorial e geração GPT permanecem fora da versão local.
- [ ] **Fase 3 — Ampliação da equipe.** Incorporar Metodologista, Analista e Redator. Demonstrar execução isolada, experimentos reproduzíveis e revisão de tarefas paralelas antes da consolidação.
- [ ] **Fase 4 — Aperfeiçoamento.** Investigar Jev, criar interface de gestão, melhorar intervenção humana e monitorar desempenho e custos. Comparar versões pelos critérios da seção 13, incluindo fidelidade das citações, detecção de erros, alucinações, reprodutibilidade, tokens e tempo.
