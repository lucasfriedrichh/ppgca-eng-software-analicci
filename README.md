# Trabalho final — Engenharia de Software

Este repositório reúne o trabalho final da disciplina de Engenharia de Software. O foco é a organização do trabalho com agentes de inteligência artificial, **skills**, **intents** e **specs**, usando como contexto o Analicci, uma aplicação para laboratórios acompanharem a validade de resultados de ensaio conforme a ISO/IEC 17025:2017.

O trabalho apresenta instruções para dividir responsabilidades, orientar tarefas e transformar necessidades de negócio em especificações técnicas. Os exemplos tratam de funcionalidades do módulo de validação do Analicci.

> **Escopo do repositório:** os códigos da aplicação Analicci — backend, frontend e wiki — ficaram fora deste trabalho. Os caminhos, comandos e trechos de código citados nos documentos descrevem o projeto de referência ou uma implementação proposta; eles não significam que a aplicação esteja disponível aqui. O repositório inclui, porém, scripts auxiliares de verificação associados a algumas skills, que dependem dos arquivos da aplicação para realizar suas análises completas.

## Como os elementos se relacionam

- **Agentes** são definidos para atuar em áreas específicas, com responsabilidades e limites próprios. A sessão principal coordena o trabalho e encaminha pedidos entre eles quando uma tarefa envolve mais de uma área.
- **Skills** são roteiros reutilizáveis que orientam tarefas recorrentes, com procedimentos, critérios e, em alguns casos, scripts de apoio. Uma skill pode ser usada por um agente ou pela sessão principal.
- **Intent** registra a intenção de uma funcionalidade: o problema, sua finalidade, as regras de negócio, os critérios, as decisões e o que está fora do escopo. Neste trabalho, também pode conter fórmulas e exemplos de referência.
- **Spec**, ou especificação técnica, detalha como atender ao intent: alterações previstas em cada camada, estruturas de dados, contratos, permissões, dependências e critérios de aceite. Ela se apoia no intent, sem precisar repetir todas as regras de negócio.

O fluxo proposto parte da necessidade documentada no intent, detalha a solução na spec e distribui o trabalho entre os agentes, que utilizam as skills adequadas. Os documentos são orientações e propostas; sua presença, por si só, não comprova que as funcionalidades foram implementadas.

## Agentes

As definições estão em [`.claude/agents/`](.claude/agents/). Cada agente tem um escopo próprio e pode solicitar à sessão principal o encaminhamento de atividades a outro agente.

| Agente | Responsabilidade |
| --- | --- |
| [backend](.claude/agents/backend.md) | Cuida da API em FastAPI, rotas, serviços, schemas Pydantic, cálculos, autenticação, permissões e registros de auditoria. |
| [database](.claude/agents/database.md) | Cuida da modelagem do banco, relacionamentos, restrições, índices e migrations. Também é responsável pelas consultas SQL dos relatórios. |
| [frontend](.claude/agents/frontend.md) | Cuida da interface em React e TypeScript, incluindo páginas, componentes, gráficos, navegação, chamadas à API, tipos e validações de formulário. |
| [reports](.claude/agents/reports.md) | Cuida dos relatórios PDF com JasperReports: modelos JRXML, layout, parâmetros, catálogo e geração. As consultas SQL são responsabilidade do agente de banco de dados. |
| [wiki](.claude/agents/wiki.md) | Cuida da documentação para usuários finais, incluindo páginas de funcionalidades, relatórios e administração, em linguagem adequada a analistas e gestores de laboratório. |

## Skills

As skills estão em [`.claude/skills/`](.claude/skills/), cada uma com seu arquivo `SKILL.md`.

| Skill | Finalidade |
| --- | --- |
| [nova-ferramenta](.claude/skills/nova-ferramenta/SKILL.md) | Orienta a sessão principal na criação de uma ferramenta ou subferramenta, coordenando as etapas entre banco, backend, frontend, relatórios e wiki. |
| [revisar-permissoes](.claude/skills/revisar-permissoes/SKILL.md) | Orienta a auditoria das camadas de acesso das rotas, incluindo autenticação, permissão por programa, cliente e vínculo com ensaio ou método. |
| [contrato-api](.claude/skills/contrato-api/SKILL.md) | Verifica a correspondência entre os tipos utilizados pelo frontend e os schemas Pydantic da API, para manter nomes e tipos de campos coerentes. |
| [espelho-calculo](.claude/skills/espelho-calculo/SKILL.md) | Orienta a comparação de limites, constantes e cálculos espelhados no backend e no frontend, evitando resultados ou validações divergentes. |
| [nova-migration](.claude/skills/nova-migration/SKILL.md) | Define o fluxo de criação e revisão de migrations Alembic, incluindo a cadeia de versões, reversão e impactos em consultas de relatórios. |
| [relatorio-jasper](.claude/skills/relatorio-jasper/SKILL.md) | Orienta a criação ou alteração de relatórios Jasper, incluindo modelos, parâmetros, catálogo e verificações dos arquivos JRXML. |
| [pagina-wiki](.claude/skills/pagina-wiki/SKILL.md) | Orienta a criação ou atualização de páginas da wiki, com atenção ao comportamento da aplicação, à navegação, aos links e às imagens. |

## Intents e specs do módulo de validação

| Funcionalidade | Objetivo | Documentos |
| --- | --- | --- |
| Linearidade | Avaliar a relação entre a concentração do analito e a resposta do instrumento na faixa de trabalho. | [Intent](docs/modulo-1/linearidade/intent.md) · [Spec](docs/modulo-1/linearidade/spec.md) |
| Efeito Matriz | Avaliar se componentes da matriz da amostra suprimem ou realçam o sinal, comparando curvas em matriz e em solvente. A proposta depende da Linearidade. | [Intent](docs/modulo-1/efeito-matriz/intent.md) · [Spec](docs/modulo-1/efeito-matriz/spec.md) |
| Limite de Quantificação | Determinar e confirmar a menor concentração quantificável com precisão e exatidão aceitáveis. A proposta pode consultar a Linearidade quando ela existir. | [Intent](docs/modulo-1/limite-quantifica%C3%A7%C3%A3o/intent.md) · [Spec](docs/modulo-1/limite-quantifica%C3%A7%C3%A3o/spec.md) |

## Organização

```text
.
├── .claude/
│   ├── agents/          # Definições dos agentes
│   └── skills/          # Skills e scripts auxiliares
├── docs/modulo-1/       # Intents e specs das funcionalidades
├── CLAUDE.md            # Contexto e orientações para o trabalho com agentes
└── README.md
```

O arquivo [CLAUDE.md](CLAUDE.md) descreve o contexto e as convenções do projeto de referência. Algumas instruções nele pressupõem acesso ao código da aplicação, que não está incluído neste repositório.
