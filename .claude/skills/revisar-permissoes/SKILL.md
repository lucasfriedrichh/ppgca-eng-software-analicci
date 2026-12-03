---
name: revisar-permissoes
description: Audita rotas do backend do Analicci contra as camadas obrigatórias de permissão — autenticação, programa (validar_permissao_programa com prefixo válido), tenant (cliente_id, 404) e vínculo do usuário com ensaio/método (*EnsaioPermissao/*MetodoPermissao, 403) — e orienta a correção. Use sempre que criar ou alterar uma rota, service de acesso ou util de permissão, ao revisar segurança, ao investigar "usuário vê/edita o que não devia", ou quando pedirem para levantar rotas sem permissão.
---

# Revisar permissões

As regras completas estão na seção **"Permissões (PRIORIDADE MÁXIMA)"** de `.claude/agents/backend.md` — leia-a se ainda não estiver no seu contexto. Esta skill é o procedimento para verificar e corrigir.

Por que importa: o Analicci é multi-cliente e guarda evidências de qualidade de laboratórios. Uma rota que só confere o cliente deixa qualquer usuário do mesmo laboratório ler e alterar métodos aos quais não foi autorizado — e a alteração entra no registro como se fosse legítima.

## 1. Rodar a auditoria

A partir da raiz do repositório (somente leitura):

```bash
python .claude/skills/revisar-permissoes/scripts/auditar_rotas.py [filtro]
```

`filtro` restringe por caminho do router (ex.: `garantia`, `m2_repet`, `validacao/m1_metodo`). Cada endpoint sai com as marcas:

| Marca | Camada | Falta → |
|---|---|---|
| `A` | autenticação (`UsuarioLogado`) | 401 ausente |
| `P(prefixo)` | `validar_permissao_programa`; prefixo conferido em `startup_programas.py` | 403 ausente / prefixo inválido |
| `T` | tenant (`cliente_id` comparado na rota, helper, service ou util) | 404 ausente |
| `V` | vínculo (`*EnsaioPermissao` / `*MetodoPermissao`) | 403 ausente |
| `W` | a rota grava (commit) | — |

O script segue chamadas até 3 níveis (helpers locais, services, utils). Em `garantia/` e `validacao/` espera A, P, T e V; nas demais áreas, A e P.

## 2. Interpretar — o script é heurístico

Confirme cada `FALTA` lendo o endpoint antes de concluir:

- **Vínculo pode não se aplicar** quando o recurso não é um ensaio/método nem está abaixo de um: listas de usuários elegíveis do tenant (`usuarios-disponiveis`), criação de ensaio (o criador ganha permissão automaticamente). Nesses casos registre "não se aplica" e o motivo.
- **Vínculo é obrigatório** em tudo que lê ou grava dados de método, config de ferramenta, subferramenta, dados de repetição, atividade recente e relatório de método — para usuários que não são ADMIN/SUPORTE.
- **Falso negativo possível**: o script não enxerga verificações feitas via relacionamento ORM (`metodo.permissoes`) ou SQL textual. Se a rota parece correta, cite onde a verificação acontece.
- **Ordem**: `validar_permissao_programa` precisa vir antes de qualquer chamada de service.

## 3. Corrigir

Reaproveite os helpers existentes em vez de escrever a verificação de novo:

- ensaio: `get_ensaio_autorizado` (tenant) + `_validar_acesso_ensaio` (vínculo) — padrão em `m2_metodo_routes.py`;
- método: `_obter_metodo_com_acesso` em `m2_metodo_routes.py`;
- config de ferramenta: `validar_acesso_config` / `validar_acesso_contexto` de `app/utils/*_acesso_util.py` (percorrem config → método → criador e aplicam tenant + `*MetodoPermissao`).

Se o mesmo helper vai ser usado por vários routers, ele deve ficar num util público (funções `_privadas` não podem ser importadas por outro módulo). Mantenha a regra de exceções: utils levantam `HTTPException`, só a route captura.

**Escopo da correção**: em código novo, aplique todas as camadas. Em rotas existentes, corrija só se fizer parte do pedido ou depois de o usuário confirmar — mudar autorização altera o que pessoas reais conseguem acessar.

## 4. Saída

```markdown
## Auditoria de permissões — <filtro ou "todas as rotas">
- Endpoints analisados: N · com falta confirmada: X · falsos positivos: Y

### Faltas confirmadas
| Rota | Função | Camada faltando | Impacto | Correção proposta |

### Não se aplica / falso positivo
| Rota | Motivo |

### Corrigido nesta entrega
(arquivos e helper usado — ou "nada, aguardando confirmação")
```
