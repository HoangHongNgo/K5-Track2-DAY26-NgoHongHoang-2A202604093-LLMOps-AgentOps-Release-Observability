from copy import deepcopy
import json
import pytest
from lab.bundle import compute_digest
from lab.gate import decide, REQUIRED_METRICS
from lab.release import AUDIT_FIELDS
from lab.drift import psi
from test_public import BUNDLE, FakeRegistry, FakeBundle


def test_digest_nested_order_and_metadata():
    a = deepcopy(BUNDLE)
    a['params'] = dict(reversed(list(a['params'].items())))
    a['commit_message'] = 'metadata only'
    assert compute_digest(a) == compute_digest(BUNDLE)


@pytest.mark.parametrize('key', ['model', 'prompt', 'params', 'tools'])
def test_digest_each_pinned_field(key):
    a = deepcopy(BUNDLE)
    a[key] = None
    assert compute_digest(a) != compute_digest(BUNDLE)


@pytest.mark.parametrize('side', ['baseline', 'candidate'])
@pytest.mark.parametrize('key', REQUIRED_METRICS)
@pytest.mark.parametrize('missing', [True, False])
def test_gate_missing_evidence_overrides_bad_quality(policy, metrics, side, key, missing):
    b, c = metrics(), metrics(json_valid_rate=0)
    target = b if side == 'baseline' else c
    if missing:
        target.pop(key)
    else:
        target[key] = None
    result = decide(b, c, policy)
    assert result['decision'] == 'INCONCLUSIVE'
    assert any(side in r and key in r for r in result['reasons'])


@pytest.mark.parametrize('side', [0, 1])
def test_gate_low_baseline_or_candidate_coverage(policy, metrics, side):
    args = [metrics(), metrics()]
    args[side]['judge_coverage'] = 0.89
    assert decide(*args, policy)['decision'] == 'INCONCLUSIVE'


@pytest.mark.parametrize('key', ['p95_latency_ms', 'cost_per_item_usd'])
@pytest.mark.parametrize('value', [0, -1])
def test_gate_nonpositive_denominator(policy, metrics, key, value):
    assert decide(metrics(**{key: value}), metrics(), policy)['decision'] == 'INCONCLUSIVE'


def test_gate_relative_regression_and_all_checks(policy, metrics):
    g = decide(metrics(score=.95), metrics(score=.92, json_valid_rate=.5,
               tool_error_rate=.9, p95_latency_ms=10000, cost_per_item_usd=1), policy)
    assert g['decision'] == 'FAIL'
    assert len(g['checks']) == len(g['reasons']) == 5


def test_gate_inclusive_boundaries(policy, metrics):
    b = metrics()
    c = metrics(n=policy['min_samples'], judge_coverage=policy['min_judge_coverage'],
                score=b['score']-.02, json_valid_rate=.95, tool_error_rate=.05,
                p95_latency_ms=b['p95_latency_ms']*1.3,
                cost_per_item_usd=b['cost_per_item_usd']*2)
    assert decide(b, c, policy)['decision'] == 'PASS'


@pytest.mark.parametrize('decision,action', [('PASS','promoted'), ('FAIL','blocked'), ('INCONCLUSIVE','paused')])
def test_release_complete_audit(tmp_path, policy, decision, action):
    from lab.release import decide_and_record
    reg = FakeRegistry()
    audit = tmp_path/'audit.jsonl'
    record = decide_and_record(release_id='rel-edge', gate_result={'decision':decision},
        candidate=FakeBundle(), baseline_entry=reg.by_label(), registry=reg, audit_path=audit,
        policy=policy, dataset_version='ds', evidence={'gate':'report.json'}, actor='test')
    assert record['action'] == action
    assert set(record) == set(AUDIT_FIELDS)
    assert json.loads(audit.read_text()) == record
    assert reg.by_label()['version'] == (2 if decision == 'PASS' else 1)


@pytest.mark.parametrize('decision', ['PASS', 'FAIL', 'INCONCLUSIVE'])
@pytest.mark.parametrize('override', [
    {}, {'name':'unknown','reason':'urgent','ticket':'INC-1'},
    {'name':'emergency-promotion-v1','reason':'  ','ticket':'INC-1'},
    {'name':'emergency-promotion-v1','reason':'urgent','ticket':None}])
def test_invalid_override_has_no_audit_or_promotion(tmp_path, policy, decision, override):
    from lab.release import decide_and_record
    reg = FakeRegistry()
    audit = tmp_path/'audit.jsonl'
    with pytest.raises(ValueError):
        decide_and_record(release_id='rel-edge', gate_result={'decision':decision},
            candidate=FakeBundle(), baseline_entry=reg.by_label(), registry=reg, audit_path=audit,
            policy=policy, dataset_version='ds', evidence={}, actor='test', override=override)
    assert not audit.exists()
    assert reg.by_label()['version'] == 1


@pytest.mark.parametrize('decision', ['FAIL', 'INCONCLUSIVE'])
def test_emergency_override_preserves_original_decision(tmp_path, policy, decision):
    from lab.release import decide_and_record
    reg = FakeRegistry()
    override = {'name':'emergency-promotion-v1','reason':'emergency drill','ticket':'INC-26'}
    record = decide_and_record(release_id='rel-edge', gate_result={'decision':decision},
        candidate=FakeBundle(), baseline_entry=reg.by_label(), registry=reg, audit_path=tmp_path/'audit',
        policy=policy, dataset_version='ds', evidence={}, actor='test', override=override)
    assert record['action'] == 'override-promoted'
    assert record['decision'] == decision
    assert record['override'] == override
    assert reg.by_label()['version'] == 2


def test_psi_union_zero_and_identity():
    assert psi({'a':1}, {'a':1}) == 0
    value = psi({'a':1}, {'b':1})
    assert value > .2
    assert value == pytest.approx(psi({'b':1}, {'a':1}))


def test_evidence_coverage_cannot_round_up_to_minimum(policy, metrics):
    result = decide(metrics(), metrics(judge_coverage=policy["min_judge_coverage"] - 1e-10), policy)
    assert result["decision"] == "INCONCLUSIVE"
