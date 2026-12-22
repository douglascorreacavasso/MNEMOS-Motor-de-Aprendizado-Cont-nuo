"""Lê eventos do grafo de aprendizado padrão (schema grafo-transicao-v1) exportados pelos programas.

O programa exporta texto ("origem", "acao", "destino"); o MNEMOS só aprende com números e só aceita
identificadores simples. Aqui cada texto vira uma característica 0/1. O destino fica de fora do aprendizado
de propósito: ele já conta o resultado e faria o modelo acertar olhando a resposta.
"""
import hashlib, re, unicodedata

SCHEMA='grafo-transicao-v1'

def nome(texto,limite=80):
    """Identificador aceito pelo MNEMOS. Se perder informação, ganha um resumo no fim para não misturar nomes."""
    texto=str(texto); limpo=unicodedata.normalize('NFD',texto).encode('ascii','ignore').decode()
    limpo=re.sub(r'[^A-Za-z0-9_.-]+','_',limpo).strip('_') or 'x'
    if limpo==texto and len(limpo)<=limite: return limpo
    return limpo[:limite-9]+'-'+hashlib.sha256(texto.encode()).hexdigest()[:8]

def converter(evento):
    if evento.get('schema_id')!=SCHEMA: raise ValueError('Evento não é do grafo de aprendizado padrão')
    x=evento['x']; o,a=x['origem'],x['acao']
    if evento['y'] not in (0,1): raise ValueError('Rótulo inválido')
    return (nome(evento['project']),nome(evento['task']),SCHEMA),{'id':nome(evento['event_id']),'y':int(evento['y']),
        'x':{nome('origem.'+o):1.0,nome('acao.'+a):1.0,nome('par.'+o+'>'+a):1.0}}

def importar(engine,dados):
    """Aceita a lista de exportar_mnemos() ou o objeto de exportar_json(). Repetir não duplica."""
    if isinstance(dados,dict): dados=dados.get('eventos')
    if not isinstance(dados,list) or not dados: raise ValueError('Nenhum evento para importar')
    grupos={}
    for e in dados:
        escopo,linha=converter(e); grupos.setdefault(escopo,[]).append(linha)
    total={'processados':0,'inseridos':0,'duplicados':0,'escopos':['/'.join(g) for g in grupos]}
    for escopo,linhas in grupos.items():
        for i in range(0,len(linhas),5000):
            r=engine.import_batch(*escopo,linhas[i:i+5000])
            for k in ('processados','inseridos','duplicados'): total[k]+=r[k]
    return total
