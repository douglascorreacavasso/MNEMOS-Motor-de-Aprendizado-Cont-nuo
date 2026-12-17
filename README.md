# MNEMOS — Motor de Aprendizado Contínuo | 0.4.0

Protótipo de classificação binária numérica. Histórico local v0.1–0.4 preservado. Este primeiro commit publica documentação e evidências textuais; a distribuição completa do Studio ainda precisa ser sincronizada. Os comandos abaixo referem-se ao pacote local v0.4.0.

## Executar localmente
Python 3.10+; na raiz extraída:

```sh
python -m mnemos --db ./demo.sqlite demo
python -m mnemos --db ./demo.sqlite studio
python -m mnemos --db ./demo.sqlite stats
python -m pytest -q
```
No Windows, `ABRIR-MNEMOS.bat` inicia a interface local. O servidor fica restrito a 127.0.0.1; encerre o processo para desligar. O Studio clássico permanece disponível (`python -m mnemos classic`). O núcleo de referência não exige dependências; para os motores adicionais: `python -m pip install -e ".[river,sklearn,test]"`. O instalador Windows ainda não foi compilado. O script em installer exige Inno Setup.

## SDK e nova política de transferência
```python
from mnemos import Engine
m=Engine('memory.sqlite')
contract={'fields':{'roughness':{'unit':'adimensional','min':0,'max':1}},'label_meaning':{'0':'reprovado','1':'aprovado'},'license':'uso interno'}
for p in ('PLAYER','STUDIO'):
    m.register_passport(p,'material','numeric-v1',contract)
m.add('PLAYER','material','numeric-v1',{'roughness':0.4},1,share=True,event_id='example-001')
m.grant('PLAYER','STUDIO','material','numeric-v1')
m.transfer('PLAYER','STUDIO','material','numeric-v1')
```
Passaportes são imutáveis e verificados contra registros existentes. A transferência exige contratos idênticos, autorização explícita e marca de compartilhamento. **Mudança de compatibilidade:** escopos antigos continuam utilizáveis localmente sem passaporte, mas não podem transferir até registrar contratos nos dois lados. A licença declarada não é validação jurídica. Revogar bloqueia novas cópias, não apaga as anteriores. Use apenas `mnemos.Engine` para integrações novas; classes antigas permanecem para compatibilidade de testes. Importação em lote via Studio v4 é atômica, com contagem de inserções e duplicados.

## Evidências e limitações
Veja `docs/RODADA-V4.md`, `evidence/tests-v4.txt`, `evidence/replay-v4.json`, `evidence/ui-v4.json`, `evidence/screens-v4/`. As telas foram renderizadas em Chromium offline com respostas reais da API coletadas separadamente; conexão direta bloqueada. River indisponível: adaptador de aprendizado e ADWIN não testados. O laboratório replay não promove modelos. Dados sintéticos não representam a precisão geral. Sem autenticação multiusuário, criptografia, federação, integração real com programas, redes neurais de produção, instalador compilado, ou certificação PTSA integral. A recuperação vetorial ainda é distância euclidiana numérica sem normalização. Snapshots JSON com checksum detectam corrupção acidental, não autenticidade. Scikit-learn e River reconstroem por manifesto, não por snapshot persistente. O detector de janelas é heurístico. Benchmarks reutilizam partições: ainda é necessário teste final cego independente.
