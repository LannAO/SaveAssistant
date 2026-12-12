# Relatório de implementação — Save Assistant (12/12/2026)

## 1. Resumo

O repositório estava vazio. Agora ele contém uma aplicação completa e testada:
backend em Python (FastAPI + SQLite), frontend em React, motor analítico
determinístico, memória de decisões e um assistente de IA ("Diretor Esportivo")
que só usa ferramentas e nunca age no jogo.

**Nenhum dado fictício foi criado**, conforme pedido. Todos os testes usam
tokens abstratos (`T1`, `C1`, valores como `1`, `2`) que não imitam jogadores,
clubes nem colunas do FM. Por isso **o sistema ainda não processou nenhum CSV real
do FM27**. Esse é o próximo passo, e depende dos seus arquivos.

## 2. O que foi construído

### Backend (`backend/save_assistant/`)
| Módulo | O que faz |
|---|---|
| `core` | Configuração por variáveis de ambiente, banco, migrações automáticas, erros de domínio |
| `persistence` | 20 tabelas (saves, importações, jogadores, snapshots, decisões, prioridades, conversas…) |
| `ingestion` | Importação em duas etapas: 1) receber e perfilar qualquer CSV (detecção de codificação e delimitador, problemas de formato); 2) aplicar um *mapeamento* versionado escrito a partir do arquivo real |
| `identity` | Identificação de jogadores por ID do jogo ou por chave composta; casos ambíguos vão para uma fila de revisão manual (nunca só pelo nome) |
| `analytics` | Por 90 minutos, percentis, faixas de confiabilidade por minutos, confiança pelo fator mais fraco, aderência a perfis de função definidos por você, evolução entre snapshots |
| `intelligence` | Visão do elenco, profundidade por posição, contratos, folha salarial, desempenho, recrutamento, comparação de competição, análise tática e "e se" |
| `memory` | Documentos versionados (identidade, plano estratégico, requisitos, tática), ciclo de vida das decisões (Diagnóstico → … → Aprendizado, origens A/B/C), recomendações, prioridades, monitoramento e recuperação de memória |
| `assistant` | Interface de provedores (Claude via SDK da Anthropic, mais um provedor roteirizado para testes), 19 ferramentas restritas ao save, validação de números citados sem fonte, histórico completo das chamadas de ferramenta |
| `api` | 54 endpoints REST (`docs/architecture/api.md`) |
| `cli` | `profile` (gera o esquema de um CSV real) e `serve` |

### Frontend (`frontend/`)
React 19 + TypeScript + Tailwind. As páginas são: Saves, Painel, Importações
(upload, perfil, rascunho de mapeamento, aplicação, erros, revisão de identidade),
Elenco, Desempenho, Jogador, Recrutamento, Clube, Tática, Prioridades, Decisões e
Assistente. Valores ausentes aparecem como "—", nunca como 0.

### Documentação (`docs/`)
Auditoria, arquitetura, API, requisitos de dados, guia de importação CSV,
metodologia das métricas, assistente de IA, modelo de memória, testes,
limitações, plano com status e 7 ADRs.

## 3. Princípios respeitados
- **Sem dados inventados**: nenhum esquema do FM27 foi escrito no código. Não há
  coeficientes de liga, conhecimento embutido de funções nem notas compostas.
- **Ausente ≠ zero**: os valores ausentes são tratados de forma explícita em toda a cadeia.
- **Nada é descartado em silêncio**: cada linha termina como importada, rejeitada
  (com o motivo) ou enviada para revisão. A linha original fica guardada.
- **Isolamento por save** e **histórico só de acréscimos** (eventos e versões).
- **Cálculo determinístico separado da IA**: a IA só lê os resultados das ferramentas.
- **Confiança sem números falsos**: os níveis são qualitativos e cada um vem com a justificativa.

## 4. Verificações executadas
| Verificação | Resultado |
|---|---|
| pytest do backend | 70 passaram, 1 pulado (o teste de CSV real, que roda quando houver arquivos) |
| ruff | sem erros |
| Migrações: upgrade e downgrade | OK |
| `tsc` + build do Vite | OK (só um aviso de tamanho do bundle) |
| vitest do frontend | 5 passaram |
| Navegação ponta a ponta (Playwright, manual) | Todas as páginas renderizaram com dados-token |

A navegação revelou um bug: contratos com vencimento anterior à data da
exportação apareciam como "−916 dias" e eram tratados como urgentes. Corrigi:
agora eles aparecem como problema de dados, com aviso na interface e uma
prioridade do tipo `data_quality`.

## 5. Limitações conhecidas (detalhes em `docs/known-limitations.md`)
- O formato real dos CSVs do FM27 não foi verificado. O primeiro arquivo vai
  precisar de um mapeamento.
- O parser de posições (por exemplo, "D/M (RL)") segue a convenção histórica do
  FM e **não foi verificado no FM27**.
- Exportações em HTML ou texto não são suportadas (são detectadas e recusadas com uma mensagem).
- O assistente de IA foi testado com o provedor roteirizado e com um cliente
  simulado. **Nenhuma chamada real à API da Anthropic foi feita.**
- Os limiares (450/1350 minutos, janela de contratos de 365/180 dias etc.) são
  padrões configuráveis e não foram validados.
- O monitoramento roda sob demanda. Não há agendamento.

## 6. Próximos passos, quando chegarem os CSVs reais
1. Rodar `python -m save_assistant.cli profile arquivo.csv --out perfil.md`.
2. Escrever o mapeamento a partir do perfil (guia em `docs/data/csv-import.md`;
   a tela de Importações gera um rascunho).
3. Colocar o CSV e o `.mapping.json` em `backend/tests/fixtures/real/`. Os
   testes reais passam a rodar sozinhos.
4. Validar o parser de posições e a estratégia de identidade com os dados reais.
5. Configurar a chave da IA (`ant auth login` ou `ANTHROPIC_API_KEY`) e testar o assistente.

## 7. Como executar
Veja o `README.md` na raiz: `pip install -e "backend[anthropic,dev]"`, depois o
build do frontend e por fim `python -m save_assistant.cli serve`.

## 8. Adendo — segunda rodada (mesmo dia)
Itens que puderam ser feitos sem os CSVs reais:

| Item | O que mudou | Verificação |
|---|---|---|
| Monitoramento automático | Roda sozinho após importar, após resolver uma revisão de identidade e após salvar uma nova versão dos requisitos do elenco ou do plano estratégico. A resposta inclui um resumo (novas, atualizadas, sem mudança). A tela de Importações mostra esse resumo. Pode ser desligado com `SAVE_ASSISTANT_AUTO_MONITOR=0`. | 2 novos testes de API (incluindo o desligamento) e o e2e |
| Divisão do frontend | Cada página é carregada sob demanda. O pacote inicial caiu de cerca de 680 kB (um único arquivo) para 230 kB; a biblioteca de gráficos só carrega na página Elenco. O aviso de tamanho desapareceu. | build + vitest |
| Testes ponta a ponta automáticos | `npm run e2e` (Playwright) sobe o backend real com um banco temporário e percorre todas as páginas: importação, resumo do monitoramento, prioridades de contrato, jogador e recusa de HTML. Falha se houver erro no navegador. | 2 testes passando |
| Integração contínua | `.github/workflows/ci.yml` roda ruff, pytest, vitest e o e2e a cada push e pull request. | Ver o resultado no GitHub |

Por que não há monitoramento por relógio: as conclusões só mudam quando os
dados ou a configuração mudam, e esses eventos agora disparam o monitoramento.
Um agendador só repetiria a mesma análise.
