import json,hashlib
from pathlib import Path
p=Path(__file__).resolve().parent
for x in json.loads((p/'validity-manifest.json').read_text())['files']:
    assert Path(x['file']).name==x['file'] and not (p/x['file']).is_symlink()
    assert hashlib.sha256((p/x['file']).read_bytes()).hexdigest()==x['sha256']
d=json.loads((p/'publication-validity.json').read_text())
a=d['oracle_contract_audit'];b=d['baseline_failures'];t=d['template_context_budget']
assert a['unique_primary_items']==a['reconstructed_agree']==a['lookup_items']+a['sort_items']==64
assert a['unique_primary_items']*a['arms_per_item']==a['arm_requests_covered']==256 and a['mismatches']==0
assert 0<t['canonical_answer_tokens_min']<=t['canonical_answer_tokens_max']<t['measured_output_cap']
assert max(t['context_tokens'])+t['measured_output_cap']<=t['context_window']
assert b['total_failed']==b['uncapped_wrong_lookup']+b['uncapped_wrong_sort']+b['capped_sort']==42
assert b['exact_correct']+b['total_failed']==b['offered']==64
assert b['uncapped_wrong_parse_as_json_strings']==b['uncapped_wrong_lookup']+b['uncapped_wrong_sort']==38
for s in b['strata']:
    assert s['correct']+s['caps']+s['uncapped_wrong']==s['offered']==16
assert sum(s['correct'] for s in b['strata'])==22
assert b['sorting_patterns']['pattern_counts_overlap'] is True
assert all(0<=b['sorting_patterns'][k]<=28 for k in ('wrong_cardinality','contains_ranks_instead_of_codes','duplicates'))
assert list(d['four_arm_exact_correct_per_64'].values())==[22,23,23,22]
assert d['cost']['resource_upper_usd_rounded_up']==16.1016
print('PASS: supplemental counts, population/budget limits and file integrity only; no private oracle reconstruction or native replay.')
