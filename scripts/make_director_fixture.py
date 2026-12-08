"""Eight-table illustrative discussion for the director overview. No models called."""
import json
from pathlib import Path
rows=[]
roster={'session':'DIRECTOR-DEMO','tables':[{'table':f'T{i:02}','topic':'OPEX' if i<=3 else 'Workforce' if i<=6 else 'PPP'} for i in range(1,9)]}
def add(table,text,path,stance='proposal',rnd='1',source='audio'):
    n=len(rows)+1; topic=next(r['topic'] for r in roster['tables'] if r['table']==table)
    e={'id':f'director-demo-{n:03}','session':'DIRECTOR-DEMO','table':table,'topic':topic,'round':rnd,
       'question':'Illustrative workshop question; final themes pending','speaker':'unknown' if source=='audio' else 'unattributed',
       'text':text,'source':source,'start':n*18,'end':n*18+14,'attribution':'scripted, not recognized'}
    a={'ideas':[{'summary':text,'quote':text,'path':path,'stance':stance,'concepts':[]}]}
    rows.append({'event':e,'analysis':a})
add('T01','Protect independent safety judgment while simplifying procurement for low-risk work.','Protect')
add('T01','Redirect duplicate reporting effort into maintenance training and supervised practice.','Halt')
add('T01','Shared instrumentation needs clear facility access and trained operators.','Transform')
add('T02','Adapt procurement so low-risk purchases move faster with independent cost verification.','Adapt')
add('T02','Halt duplicate reports, but retain the evidence needed for accountability.','Halt')
add('T02','Shared instrumentation could improve access without duplicating equipment.','Adapt')
add('T03','Transform work planning to align maintenance schedules and workforce availability.','Transform')
add('T03','I worry that removing safety reviews would weaken independent judgment.','Unresolved','concern')
add('T03','Shared instrumentation requires a funded maintenance and recovery plan.','Protect')
add('T04','Protect supervised practice and mentorship as automation changes early-career learning.','Protect')
add('T04','Create shared apprenticeships with industry and provide funded training time.','Adapt')
add('T04','I disagree with treating automation as a substitute for developing expert judgment.','Unresolved','disagreement')
add('T05','Preserve institutional knowledge by funding overlap before experts retire.','Protect')
add('T05','Shared instrumentation should include training access for technicians across laboratories.','Adapt')
add('T05','Workforce exchanges need continuity plans for institutional knowledge.','Adapt')
add('T06','Scale apprenticeships and supervised practice for mission-critical technical roles.','Adapt')
add('T06','I worry that staff exchanges will fail unless mentorship time is explicitly funded.','Unresolved','concern')
add('T06','Automation should release time for learning rather than remove entry-level practice.','Transform')
add('T07','Partnerships need continuity plans that preserve public expertise when a company exits.','Transform')
add('T07','Use a short mission and complementarity screen before choosing an agreement.','Transform')
add('T07','Shared instrumentation can connect workforce training with access to public capabilities.','Adapt')
add('T08','Protect independent technical judgment even when a partner funds the work.','Protect')
add('T08','I worry that a new partnership screen could become another approval layer.','Unresolved','concern')
add('T08','Workforce exchanges with partners need a plan to retain institutional knowledge.','Adapt')
add('T04','Fund mentorship and training time rather than measuring participation alone.','Adapt',source='sticky')
add('T07','Require a continuity plan for critical public capabilities.','Transform',source='sticky')
add('T02','Do not halt safety reviews. Target redundant reporting instead.','Protect','disagreement',rnd='2')
add('T06','Protect institutional knowledge while expanding workforce exchanges.','Protect',rnd='2')
Path('examples/demo-eight-tables.json').write_text(json.dumps(rows,indent=2)+'\n')
Path('examples/demo-eight-roster.json').write_text(json.dumps(roster,indent=2)+'\n')
roster={'session':'OSELP-LIVE','tables':[{'table':row['table']} for row in roster['tables']]}
Path('examples/workshop-eight-tables.json').write_text(json.dumps(roster,indent=2)+'\n')
