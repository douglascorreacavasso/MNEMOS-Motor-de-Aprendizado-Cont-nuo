# MNEMOS × MOTRIZ VIGÍLIA — recorte experimental de drift
Autor: Douglas Corrêa Cavasso. Base MNEMOS ce9a29734d44abbe4a3ccbbca9d4075faf9afbea (continuous.py::drift, blob c17a0d8c64abcc57f7c343bc1fda37d8bcd4fc7d). VIGÍLIA 0.1.0 própria (MOTRIZ 85743139d45447b02dd57281e4816436e988991b, motor.py blob d24efce7ee068d0b7010e52c8c7ec093c39afe1d). SHA-256 motor original 41f554f67700c17804323a183ecca5ae77fb8013fd0179b4302a9993cdffa051. Classe Adwin copiada integralmente por AST, SHA-256 do segmento 9862a7c2c44a66f5c5fc7684b9f6740d3d837b836ba67747cb58305a1e259366. Não usa HST, não é River e não desativa/substitui ADWIN River existente. Nenhuma instalação ou memória humana, banco, dado real ou NERAEL acessado.

## O que mudou
- Regra nativa de duas janelas foi compartilhada como função pura, com mesma API/status/resultado, janela 50 e limiar 0,25 para degradação; regressão compara 45 combinações artificiais de tamanho/limiar/série, ausência de modelo e parâmetros inválidos usando cursor artificial sem SQLite.
- VIGÍLIA opcional usa classe Adwin pura com entradas binárias (0 ou 1), sem recalibrar dados pessoais, conserva direção da mudança comparando médias de amostras removidas e retidas; só alerta piora com efeito >= mínimo. Melhoria/efeito pequeno são abstenções. Série <100 amostras é insuficiente. Não-alerta não significa estabilidade comprovada e alerta não prova causa.
- API Python analyze(request, experimental=False); ação HTTP Studio drift-artificial no endereço loopback /api/action com sessão e origem verificadas; CLI stdin antes da criação de Engine. Corpo exato, 0–2000 símbolos inteiros binários; origem synthetic é declaração de escopo, não garantia automática de procedência. Não há inclusão de arquivo, pessoa, memória, projeto ou banco. Nenhum registro salvo, treino, promoção, transferência ou ação automática.
- Default permanece somente a regra nativa. Candidato não ativo. Para rollback, omita opt-in ou volte ao commit anterior; nenhum arquivo de dados/migração.

Exemplo de CLI (uma série artificial criada em memória):
```sh
python -c 'import json;print(json.dumps({"schema":"mnemos.artificial-drift/1","origin":"synthetic","errors":[0]*140+[1]*160}))' | python -B -m mnemos drift-artificial --experimental-vigilia
```

## Hipótese e prova
Protocolo fixado antes de desenvolvimento, SHA-256 cd640e5f3c1a0e1f5607799ee01c495fa5195d552244d40f6cdc1fde4f79272a. 72 séries dev, escolha somente no dev (delta .1; mínimo efeito .1); 180 séries holdout distintas, 6 famílias de 30: abrupta forte/moderada, gradual, estacionária, pulso reversível e melhora. Todas Bernoulli artificiais, 480 leituras, onset 160. Penalidade por miss 320; falso alarme por série negativa ou pré-onset em positiva. Sem retuning do holdout.

| Métrica holdout | A janela MNEMOS | B VIGÍLIA |
|---|---:|---:|
| Detectados (90 positivos) | 84 | 90 |
| Atraso médio penalizado (leituras) | 83,589 | 64,600 |
| Falsos em 90 negativos | 10 | 9 |
| Falso pré-onset | 1 | 0 |
| Ruptura forte: detectados/30 | 30 | 30 |
| Ruptura moderada: detectados/30 | 27 | 30 |
| Gradual: detectados/30 | 27 | 30 |
| Estacionários: falsos/30 | 0 | 0 |
| Pulsos reversíveis: falsos/30 | 9 | 9 |
| Melhora: falsos/30 | 1 | 0 |

Atraso -22,72%; gates pré-fixados 5/5 passam. **Contraprova:** B ainda dispara em 9/30 pulsos reversíveis, portanto não separa toda anomalia transitória de mudança persistente. O delta selecionado .1 é experimental, não garantia probabilística universal. Nenhuma validação real, produção ou promoção.

Evidência: experiments/vigilia/protocol.json, dev-result.json, holdout-result.json (linhas por série, todas sintéticas, sem dados privados); testes/test_drift_artificial.py: 9/9 unittest, incluindo API real com token/erro de origem, CLI real antes do Engine, regressão nativa sem DB, abstenção, causalidade por prefixo, seleção congelada. SQLite explicitamente bloqueado por mock nos testes de consumidor e CLI aponta a path inexistente, permanecendo inexistente. Execução: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python tests/test_drift_artificial.py`. Não rodamos bateria histórica que cria bancos porque rodada é somente sem DB. 
