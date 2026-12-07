"""Offline arithmetic and file-integrity verification, not inference replay."""
import hashlib,json,math
from pathlib import Path
p=Path(__file__).resolve().parent
manifest=json.loads((p/'evidence-manifest.json').read_text())
for item in manifest['files']:
    name=item['file']
    assert Path(name).name==name and not (p/name).is_symlink()
    assert hashlib.sha256((p/name).read_bytes()).hexdigest()==item['sha256']
d=json.loads((p/'primary-32b-aggregate.json').read_text())
assert d['collection']['fresh_primary']==256
assert sum(d['collection'][k] for k in ('unscored_warmup','screen','probe','fresh_primary'))==380
assert d['cost']['cumulative_resource_upper_usd_rounded_up']==16.1016
expected={'A':(22,4),'B':(23,7),'C':(23,5),'D':(22,4)}
for arm,x in d['arms'].items():
    c=x['counts'];correct,caps=expected[arm]
    assert c['scheduled_n']==c['offered_n']==x['stream_valid_n']==c['usage']['present_valid']==64
    assert c['strict_correct_n']==correct and x['caps']==caps
    assert c['protocol']['complete_valid']+caps==64
    assert x['transport_or_deadline_failures']==0
    assert math.isclose(x['correct_requests_per_second'],correct/x['window_seconds_sum'])
    assert math.isclose(x['output_tokens_per_second'],x['output_tokens']/x['window_seconds_sum'])
    assert len(x['blocks'])==4 and sum(b['offered'] for b in x['blocks'])==64
    assert sum(b['correct'] for b in x['blocks'])==correct
    assert math.isclose(sum(b['window_seconds'] for b in x['blocks']),x['window_seconds_sum'])
    for b in x['blocks']:
        assert math.isclose(b['correct_requests_per_second'],b['correct']/b['window_seconds'])
    for metric in ('ttft','tpot'):
        assert c['latency_seconds']['all_offered'][metric]['eligible_n']==64
    assert c['latency_seconds']['all_offered']['e2e_complete']['excluded_n']==caps
for name,x in d['contrasts'].items():
    numerator,denominator=name.split('/')
    a,b=d['arms'][numerator],d['arms'][denominator]
    assert math.isclose(x['aggregate_metrics']['correct_requests_per_second']['ratio'],a['correct_requests_per_second']/b['correct_requests_per_second'])
    assert len(x['paired_block_goodput'])==4
assert sum(a['caps'] for a in d['arms'].values())==20
assert d['interpretation']['quality_preserving_benefit_established'] is False
assert d['interpretation']['reliable_speedup_established'] is False
assert hashlib.sha256((p/'original-8b-aggregate.json').read_bytes()).hexdigest()=='2a7d18b2f64515e1bb0ae90e511b3d8ea442aef3ffda23baa7aea1a46f4a8053'
print('PASS: allowlist hashes, aggregate arithmetic, four-block counts/rates, population limits, original 8B identity. No inference replay.')
