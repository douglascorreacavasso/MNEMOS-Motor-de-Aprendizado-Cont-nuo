# MNEMOS — aprendizagem neural contextual e arquitetura de crescimento limitado
Candidata de laboratório. Base MNEMOS ce9a297. Não modifica o grafo comum, pesos de produção ou versão instalada.

## Arquitetura
O grafo padrão registra estado, ação, resultado e contexto. O novo adaptador `grafo_contextual.importar_contexto` coleta apenas características numéricas autorizadas em passaporte específico do projeto, define grupos de treino/retenção/recente antes da avaliação, bloqueia características idênticas entre partições, reimportação idempotente, não usa destino/identidade do modelo/resposta como característica. O grafo é memória; os pesos do motor neural são parâmetros aprendidos, separados por projeto/tarefa/esquema.

`mlp-reference`: 12 neurônios tanh, saída logística, backpropagation supervisionado, inicialização determinística. `mlp-dynamic-reference`: 8 neurônios iniciais, crescimento em incrementos de 4 até 32. Resíduo pré-atualização em 64 observações: após o período de proteção, se o erro quadrático permanece acima de .20 e não melhora 3%, amplia a capacidade. Novos pesos de saída começam em zero: expansão preserva a função imediatamente. Entrada/esquema limitado; sem explosão automática. O modelo é reconstituído pelo manifesto de eventos sem pickle. Aprendizado e crescimento não usam partições de validação. Evidência: reprodução determinística; teste XOR e teste de crescimento/limite.
Novos backends disponíveis no núcleo via `Engine.train(...,backend='mlp-dynamic-reference')` ou `mlp-reference`. Ambos são experimentais e registram `validation_passed`, **nunca ativam automaticamente**, mesmo se o gate básico passa. Critérios específicos, comparação com baseline forte e validação independente serão necessários. Os backends atuais continuam intactos.

## Experimento real (escopo virtual, não fabricação)
A prova usa os modelos do ORIGAMI em c6d26d7, o validador nativo P.soltas e a proposta de triagem do MRC. 264 casos de 23 famílias de mecanismos originais e âncoras perturbadas, sem imagens privadas. O grafo SQLite comum registra as experiências; o MNEMOS importa o contexto. Divisão por família fixada antes da avaliação: 120 treino, 32 retenção, 72 recente, 40 reserva cega sequer importados. A validação nativa não equivale a colagem física.
Na reserva, regra MRC 34/40 (85%); MLP fixa 25/40 (62,5%); dinâmica 23/40 (57,5%). Rede cresceu de 8 para 12 neurônios na observação 64. Ambas as redes falharam os portões de validação; não promover. O valor aqui é provar mecanismo de crescimento, proteção de independência e registro negativo, não afirmar que neural sempre vence a regra.

## Repetir
Na raiz do MNEMOS:
```sh
node experiments/extraer_popup.cjs /caminho/ORIGAMI > experiments/popup-dados.json
python -m pytest -q
PYTHONPATH=. python experiments/testar_popup_contextual.py experiments/popup-dados.json --grafo /caminho/DOCUMENTA-O-BASE/grafo-aprendizado/grafo_aprendizado.py --out experiments/popup-resultado.json
```
Windows/GUI/instalador ainda não homologados nesta candidata. Base anterior preservada.
