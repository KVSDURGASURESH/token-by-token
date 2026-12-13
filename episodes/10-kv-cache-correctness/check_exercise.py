"""Read-only exact checker; missing planned cases remain in the denominator."""
import json,pathlib,re,sys
P=pathlib.Path(__file__).resolve().parent
actual=json.loads(pathlib.Path(sys.argv[1]).read_text());gold=json.loads((P/'exercise-oracle.json').read_text())['expected']
if set(actual)-set(gold):raise ValueError('unknown case IDs')
result=[]
for cid,expected in gold.items():
 offered=cid in actual;v=actual.get(cid);formatted=isinstance(v,list) and all(isinstance(s,str) and re.fullmatch('[0-9a-f]{8}',s) for s in v);cardinality=formatted and len(v)==len(expected)
 result.append(dict(id=cid,provided=offered,format_valid=bool(formatted),cardinality_valid=bool(cardinality),semantic_exact=offered and v==expected))
print(json.dumps(dict(evidence_class='reader_exercise_only_not_benchmark',planned=len(gold),provided=len(actual),cases=result),indent=2))
