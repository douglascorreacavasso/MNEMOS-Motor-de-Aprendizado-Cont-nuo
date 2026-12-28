<!-- PLANO-MELHORIAS-2026-12-21 -->
# STATUS — MNEMOS

**Status oficial:** ATIVO
**Atualizado em:** 21/12/2026 (plano de melhorias consolidado)

**Prioridade no plano:** Grafo

## Checklist (lista fechada — sem feature nova no meio)

- [ ] Persistir revisão humana
- [ ] Eventos mínimos: decisão, origem, confiança, data
- [ ] Snapshot do grafo atual antes de qualquer migração

## Por quê

Schema enxuto adota mais rápido e evolui sem quebrar clientes.

<!-- EXECUCAO-2026-12-21 -->
## Execução 21/12/2026

- Auditado (corrigido 22/12): já coberto, só que em inglês — `source` (origem), `created` (data), quarentena com `state`/`reviewed`/`decision_note` (decisão) e `metrics` das versões (confiança). Nenhum código alterado.

---
Plano mestre: `DOCUMENTA-O-BASE/PLANO-MELHORIAS-2026-12.md`

## 28/12/2026 — candidato CAIN R24 0.7.0
Replay nativo com fallback, receitas e MLP cold-start separados. Provas no documento CAIN-R24.md. Sem promoção automática e nenhuma instalação registrada alterada.
