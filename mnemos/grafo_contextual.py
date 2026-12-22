"""Bridge graph records to domain-specific, label-safe MNEMOS passports."""
from .core import identifier,features,digest
from .grafo import SCHEMA,nome

def importar_contexto(engine,events,*,project,task,schema_id,contract,groups,group_key='grupo'):
    """Fixed allowlist of numeric features; group partition provided before labels.
    No destination, outcome, raw IDs or text enter the predictor.
    """
    scope=tuple(map(identifier,(project,task,schema_id)))
    if not isinstance(events,list) or not events:raise ValueError('Experiências ausentes')
    if set(groups.values())!={'train','retention','recent'}:raise ValueError('Três partições exigidas')
    fields=set(contract['fields'])
    if fields&{'origem','acao','destino','sucesso','y','resultado','grupo','id','event_id'}:raise ValueError('Campo de resultado/identidade não pode ser característica')
    rows=[];by_split={k:set()for k in groups.values()};counts={k:0 for k in by_split}
    for ev in events:
        if ev.get('schema_id')!=SCHEMA or ev.get('project')!=project or ev.get('task')!=task:raise ValueError('Experiência de escopo incompatível')
        y=ev.get('y');ctx=ev.get('x',{}).get('contexto',{});group=ctx.get(group_key)
        if group not in groups or type(y) not in (bool,int) or y not in (0,1):raise ValueError('Grupo ou rótulo inválido')
        x=features({k:ctx[k] for k in sorted(fields)}) # absent features fail closed
        split=groups[group];by_split[split].add(digest(x));counts[split]+=1
        rows.append({'id':digest([scope,ev['event_id']])[:48],'split':split,'share':False,'x':x,'y':int(y)})
    if any(by_split[a]&by_split[b] for a,b in [('train','retention'),('train','recent'),('retention','recent')]):raise ValueError('Características idênticas cruzam partições; não certifica independência')
    passport=engine.register_passport(*scope,contract)
    imported=engine.import_batch(*scope,rows)
    return {'scope':scope,'passport':passport['sha256'],'particoes':counts,**imported}
