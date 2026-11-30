"""Synthetic workshop evidence and expected digests. No model is called here."""
import json
from pathlib import Path
rows=[]
def add(table,topic,speaker,start,text,path,stance,concepts,source='audio',rnd='1'):
    n=len(rows)+1
    event=dict(id=f'demo-{n:03}',session='DEMONSTRATION',table=table,topic=topic,round=rnd,
               question='Illustrative only: what should we protect, adapt, transform, or halt?',speaker=speaker,
               text=text,source=source,start=start,end=start+18,attribution='scripted')
    if source=='sticky': event['speaker']='unattributed'
    analysis={'ideas':[{'summary':text,'quote':text,'path':path,'stance':stance,'concepts':concepts}]}
    rows.append({'event':event,'analysis':analysis})
add('Table 1','OPEX','S01',12,'Protect independent safety judgment while we streamline low-risk work.','Protect','proposal',['safety','independent judgment'])
add('Table 1','OPEX','S02',40,'I support faster procurement only if we retain independent cost verification.','Adapt','support',['procurement','independent judgment'])
add('Table 2','Workforce','S01',25,'Protect supervised practice so automation does not erase early-career learning.','Protect','proposal',['training','workforce'])
add('Table 3','PPP','S01',20,'Partnerships need continuity plans that preserve public expertise when a company exits.','Transform','proposal',['continuity','workforce'])
add('Table 2','Workforce','S02',65,'I disagree with replacing all junior work with automation; mentorship takes funded time.','Unresolved','disagreement',['training','automation'])
add('Table 1','OPEX','S03',85,'Halt duplicate monthly reports and put the released staff time into maintenance training.','Halt','proposal',['training','reporting'])
add('Table 3','PPP','S02',80,'I worry that a new partnership screen will become another approval layer.','Unresolved','concern',['procurement','partnership review'])
add('Table 3','PPP','unattributed',95,'Use a short mission, complementarity, continuity screen before choosing an agreement.','Transform','proposal',['continuity','partnership review'],'sticky')
add('Table 2','Workforce','S03',100,'Create shared apprenticeships across laboratories and industry.','Transform','proposal',['training','workforce'],'sticky')
add('Table 1','OPEX','S01',120,'A shared work-planning system could coordinate facility access with workforce availability.','Transform','proposal',['workforce','work planning'])
add('Table 3','PPP','S03',130,'Protect independent technical judgment even when a partner funds the work.','Protect','proposal',['independent judgment','continuity'])
add('Table 2','Workforce','S02',140,'Staff exchanges need a plan to retain institutional knowledge after people leave.','Adapt','concern',['continuity','workforce'])
# New round: not pooled with round 1, even when labels recur.
add('Table 1','OPEX','S01',10,'Do not halt safety reviews. Target redundant reporting instead.','Protect','disagreement',['safety','reporting'],rnd='2')
Path('examples/demo.json').write_text(json.dumps(rows,indent=2)+'\n')
Path('examples/observations.jsonl').write_text(''.join(json.dumps(r['event'])+'\n' for r in rows))
