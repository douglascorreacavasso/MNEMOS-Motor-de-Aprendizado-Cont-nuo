# MNEMOS — Motor de Aprendizado Contínuo | 0.5.0

Infraestrutura local experimental de aprendizado incremental, memória e retenção, para integrar os programas do ecossistema sem substituir suas memórias individuais.

![Ícone MNEMOS](assets/mnemos.svg)

## Executar o núcleo publicado
Python 3.10+. Na raiz:

```sh
python -m pip install -e ".[test]"
python -m mnemos --db ./demo.sqlite demo
python -m mnemos --db ./demo.sqlite stats
python -m pytest -q
```

Motores opcionais: `python -m pip install -e ".[river,sklearn,test]"`. Não exige API de terceiros. O SDK usa `from mnemos import Engine`.

## Desenvolvimento
- Núcleo SQLite, aprendizado incremental, retenção, snapshots, recuperação, auditoria, replay e transferência com passaportes.
- V0.5: quarentena manual, revisão explícita, recuperação normalizada.
- O pacote local completo preserva 14 bancadas do Studio, API e instalador em preparação; a sincronização desses componentes gráficos neste repositório é uma etapa separada. O instalador ainda não foi compilado.
- River e ADWIN não foram executados no ambiente local por falta da dependência. Os resultados de demonstração são sintéticos.

## Documentação
- [Arquitetura](docs/ARQUITETURA.md)
- [Plano mestre](docs/PLANO-MESTRE.md)
- [Pesquisa ampliada](docs/PESQUISA-AMPLIADA.md)
- [Integração tecnológica](docs/LEVANTAMENTO-INTEGRACAO-V3.md)
- [Fluxograma](docs/FLUXOGRAMA.svg)
- [Rodada 04](docs/RODADA-V4.md)
- [Rodada 05](docs/RODADA-V5.md)
- [Documentação consolidada](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/tree/main/MNEMOS)

Autor: Douglas Corrêa Cavasso. Protótipo experimental, não versão de produção. Licenciamento próprio e auditoria de dependências ainda a definir.
