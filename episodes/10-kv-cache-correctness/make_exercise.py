"""Deterministic instructional fixtures only; teacher gold is not model evidence."""
import hashlib,json,pathlib,random
P=pathlib.Path(__file__).resolve().parent
rng=random.Random('EP10-fresh-reader-exercise-r4-v1')
cases=[];gold={}
for family in ['lookup','sort']:
 for j in range(2):
  cid=family+'-'+str(j+1);codes=[]
  while len(codes)<(48 if family=='lookup' else 32):
   s=f'{rng.getrandbits(32):08x}'
   if s not in codes:codes.append(s)
  if family=='lookup':
   records=[dict(key='key'+str(i),value=c) for i,c in enumerate(codes)];rng.shuffle(records);keys=rng.sample([r['key'] for r in records],16);lookup={r['key']:r['value'] for r in records};inp=dict(records=records,requested_keys=keys);expected=[lookup[k] for k in keys];n=16
  else:inp=dict(codes=codes);expected=sorted(codes);n=32
  cases.append(dict(id=cid,evidence_class='instructional_fixture_no_model_outputs',family=family,input=inp,schema=dict(type='array',minItems=n,maxItems=n,items=dict(type='string',pattern='^[0-9a-f]{8}$'))));gold[cid]=expected
(P/'exercise-cases.json').write_text(json.dumps(cases,indent=2)+'\n');(P/'exercise-oracle.json').write_text(json.dumps(dict(evidence_class='teacher_computed_not_model_evidence',expected=gold),indent=2)+'\n')
