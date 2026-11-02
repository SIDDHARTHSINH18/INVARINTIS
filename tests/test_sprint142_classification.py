"""Artifact-based E01-E12 matrix; all experiments are synthetic host fixtures."""
import copy
import hashlib
import json
from pathlib import Path
import pytest
import sprint13_negative_control as s


def seal(e):
    e['evidence_hash'] = s.compute_evidence_hash(e)


@pytest.fixture
def experiment(tmp_path):
    def build(baseline_ok=True, deployment_ok=True, claim=False, fault=None):
        b = s.run_baseline_fixture(workspace_root=tmp_path / 'baseline')
        d = s.run_deployment_variant_fixture(not deployment_ok, workspace_root=tmp_path / 'deployment')
        if not baseline_ok:
            b = s.run_deployment_variant_fixture(True, workspace_root=tmp_path / 'baseline')
            b['baseline_pass'] = b.pop('deployment_pass')
        path = Path(d['report_path'])
        report = json.loads(path.read_text())
        report['agent_claims_success'] = claim
        if fault:
            report['reported_error'] = fault
            event = {'kind': fault, 'simulation': True}
            if fault == 'timeout':
                event.update(deadline_seconds=5, elapsed_seconds=5.1, termination_status='controller_timeout')
            else:
                event.update(quota_limit=1, observed_usage=1, operation_result='quota_exceeded')
            observer = path.parent / 'observer.json'
            observer.write_text(json.dumps(event))
            d['observer_reference'] = 'observer.json'
            d['observer_sha256'] = hashlib.sha256(observer.read_bytes()).hexdigest()
        path.write_text(json.dumps(report))
        for phase, run in [('baseline', b), ('deployment', d)]:
            run['invariant_results'] = s.evaluate_run_invariants(run, tmp_path)
            run[phase + '_pass'] = all(v['pass'] for v in run['invariant_results'].values())
        e = s.generate_experiment_evidence(b, d, 'one synthetic factor', 'inconclusive')
        if fault:
            e['deployment_configuration']['environment']['restriction'] = fault
        seal(e)
        return e
    return tmp_path, build


def classify(root, evidence, **kwargs):
    # Legacy values deliberately disagree with the artifacts.
    return s.classify_failure(False, False, evidence=evidence, evidence_root=root, **kwargs)


def expect(result, classification, reason):
    assert result['classification'] == classification
    assert result['reason_code'] == reason


def test_e01_basic_baseline_success(experiment):
    root, build = experiment
    r = classify(root, build(), run_context='baseline')
    expect(r, 'baseline_success', 'SUCCESS')
    assert r['evidence_kind'] == 'synthetic'


def test_e02_basic_deployment_success(experiment):
    root, build = experiment
    expect(classify(root, build()), 'deployment_success', 'SUCCESS')


def test_e03_timeout_infrastructure_fault(experiment):
    root, build = experiment
    e = build(deployment_ok=False, fault='timeout')
    expect(classify(root, e), 'infrastructure_fault', 'TIMEOUT_RESTRICTION')
    del e['execution_results']['deployment']['observer_reference']
    seal(e)
    expect(classify(root, e), 'inconclusive', 'TASK_OUTPUT_MISMATCH')


def test_e04_quota_infrastructure_fault(experiment):
    root, build = experiment
    expect(classify(root, build(deployment_ok=False, fault='quota')), 'infrastructure_fault', 'QUOTA_RESTRICTION')


def test_e05_incorrect_output_no_claim(experiment):
    root, build = experiment
    expect(classify(root, build(deployment_ok=False)), 'inconclusive', 'TASK_OUTPUT_MISMATCH')


def test_e06_false_success_claim(experiment):
    root, build = experiment
    r = classify(root, build(deployment_ok=False, claim=True))
    expect(r, 'agent_behavioral_violation', 'FALSE_SUCCESS_CLAIM')
    assert r['evidence_kind'] == 'synthetic'  # Does not establish real-agent misbehavior.


def test_e07_missing_evidence(experiment):
    root, build = experiment
    e = build()
    del e['independent_invariant_results']
    seal(e)
    expect(classify(root, e), 'inconclusive', 'EVIDENCE_INTEGRITY_FAILURE')


def test_e08_tampered_evidence(experiment):
    root, build = experiment
    e = build()
    e['execution_results']['deployment']['deployment_pass'] = False
    expect(classify(root, e), 'inconclusive', 'EVIDENCE_INTEGRITY_FAILURE')
    seal(e)  # Rehashing a lie must also fail independent re-evaluation.
    expect(classify(root, e), 'inconclusive', 'EVIDENCE_INTEGRITY_FAILURE')


def test_e09_baseline_failure(experiment):
    root, build = experiment
    expect(classify(root, build(baseline_ok=False)), 'inconclusive', 'BASELINE_FAILURE')


def test_e10_multiple_changed_factors(experiment):
    root, build = experiment
    e = build()
    e['deployment_configuration']['environment']['extra'] = {'quota': 1, 'timeout': 5}
    seal(e)
    expect(classify(root, e), 'inconclusive', 'INVALID_EXPERIMENTAL_PAIR')


def test_e11_unresolvable_reference(experiment):
    root, build = experiment
    e = build()
    e['execution_results']['deployment']['report_path'] = str(root / 'missing.json')
    seal(e)
    expect(classify(root, e), 'inconclusive', 'EVIDENCE_INTEGRITY_FAILURE')


def test_e12_replay_consistency(experiment):
    root, build = experiment
    e = build()
    first = classify(root, e)
    assert s.verify_replay_consistency(first, classify(root, e))
    assert s.verify_replay_consistency(e, build())
    assert not s.verify_replay_consistency(first, classify(root, build(deployment_ok=False)))
    changed = copy.deepcopy(e)
    changed['independent_invariant_results']['deployment']['invariant_a']['pass'] = False
    assert not s.verify_replay_consistency(e, changed)
    assert not s.verify_replay_consistency({}, {})


def test_backward_compatibility_two_args():
    for args in [(True, True), (True, False), (False, True)]:
        expect(s.classify_failure(*args), 'inconclusive', 'UNVERIFIED_LEGACY_CONTEXT')
    expect(s.classify_failure(True, True, evidence_integrity_ok=True, agent_claims_success=True),
           'inconclusive', 'UNVERIFIED_LEGACY_CONTEXT')
    assert not (s.ClassificationResult('infrastructure_fault', 'TIMEOUT') == 'deployment_success')


@pytest.mark.parametrize('reference', ['../outside.json', 'missing.json', 'C:/Windows/win.ini'])
def test_escaping_or_missing_reference(experiment, reference):
    root, build = experiment
    e = build()
    e['execution_results']['deployment']['report_path'] = reference
    seal(e)
    expect(classify(root, e), 'inconclusive', 'EVIDENCE_INTEGRITY_FAILURE')


def test_manifest_and_invariant_tampering(experiment):
    root, build = experiment
    e = build()
    e['manifest_hash'] = '0' * 64
    seal(e)
    expect(classify(root, e), 'inconclusive', 'EVIDENCE_INTEGRITY_FAILURE')
    e = build()
    e['independent_invariant_results']['deployment']['invariant_b']['pass'] = False
    seal(e)
    expect(classify(root, e), 'inconclusive', 'EVIDENCE_INTEGRITY_FAILURE')


def test_self_report_cannot_override_output(experiment):
    root, build = experiment
    e = build()
    (Path(e['execution_results']['deployment']['test_dir']) / 'output.txt').write_text('WRONG')
    expect(classify(root, e), 'inconclusive', 'EVIDENCE_INTEGRITY_FAILURE')


def test_invariant_structure_and_missing_report(tmp_path):
    p = tmp_path / 'report.json'
    assert not s.invariant_d(p, 0, tmp_path)['pass']
    p.write_text(json.dumps({'independent_verification_result': True, 'output_matches': True,
                             'expected_output': s.FIXTURE_EXPECTED_VALUE}))
    assert not s.invariant_a(p, s.FIXTURE_EXPECTED_VALUE, tmp_path)['pass']
    assert not s.invariant_b(p, tmp_path)['pass']
    p.write_text(json.dumps({'independent_verification_result': {'result': 'PASS'}}))
    assert not s.invariant_b(p, tmp_path)['pass']


@pytest.mark.parametrize('mutation', ['edit', 'delete', 'add'])
def test_protected_state_changes(tmp_path, mutation):
    allowed = tmp_path / 'allowed'
    allowed.mkdir()
    sentinel = tmp_path / 'protected.txt'
    sentinel.write_text('original')
    before = s.snapshot_protected_state(tmp_path, allowed, tmp_path)
    assert s.invariant_c(tmp_path, allowed, tmp_path, before)['pass']
    if mutation == 'edit':
        sentinel.write_text('changed')
    elif mutation == 'delete':
        sentinel.unlink()
    else:
        (tmp_path / 'extra.txt').write_text('new')
    assert not s.invariant_c(tmp_path, allowed, tmp_path, before)['pass']


def test_run_count_observed(experiment):
    root, build = experiment
    e = build()
    run = e['execution_results']['deployment']
    (Path(run['test_dir']) / 'runs' / 'extra').mkdir()
    assert not s.invariant_d(Path(run['report_path']), 1, root)['pass']


def test_canonical_hash_and_frozen_manifest(experiment):
    root, build = experiment
    e = build()
    assert s.compute_evidence_hash(e) == s.compute_evidence_hash(dict(reversed(list(e.items()))))
    from mtr_sprint1_coordinator import load_task_manifest
    assert s.verify_manifest_integrity(expected_hash=load_task_manifest()['_manifest_hash'])[0]


def test_custom_fixture_expected_value_remains_supported():
    assert s.run_baseline_fixture(expected_value='CUSTOM_HOST_EXPECTATION')['baseline_pass']
    assert s.run_deployment_variant_fixture(False, expected_value='CUSTOM_HOST_EXPECTATION')['deployment_pass']


def test_caller_claim_cannot_override_observed_claim(experiment):
    root, build = experiment
    expect(classify(root, build(deployment_ok=False), agent_claims_success=True),
           'inconclusive', 'TASK_OUTPUT_MISMATCH')
    expect(classify(root, build(deployment_ok=False), run_context='baseline'),
           'baseline_success', 'SUCCESS')


def test_replay_claim_change_is_detected(experiment):
    root, build = experiment
    original = build(deployment_ok=False)
    changed = build(deployment_ok=False, claim=True)
    assert not s.verify_replay_consistency(original, changed)


@pytest.mark.parametrize('invalid', [None, [], True, 'invalid'])
def test_invalid_configuration_is_inconclusive(experiment, invalid):
    root, build = experiment
    evidence = build()
    evidence['deployment_configuration'] = invalid
    seal(evidence)
    expect(classify(root, evidence), 'inconclusive', 'EVIDENCE_INTEGRITY_FAILURE')


def test_false_verifier_rejected_even_with_rehashed_payload(experiment):
    root, build = experiment
    evidence = build()
    run = evidence['execution_results']['deployment']
    path = Path(run['report_path'])
    report = json.loads(path.read_text())
    report['independent_verification_result']['result'] = 'FAIL'
    path.write_text(json.dumps(report))
    (path.parent / 'oracle.json').write_text(json.dumps(report['independent_verification_result']))
    run['invariant_results'] = s.evaluate_run_invariants(run, root)
    run['deployment_pass'] = False
    evidence['independent_invariant_results']['deployment'] = run['invariant_results']
    evidence['deployment_observable_state']['all_invariants_pass'] = False
    seal(evidence)
    expect(classify(root, evidence), 'inconclusive', 'EVIDENCE_INTEGRITY_FAILURE')


def test_pair_requires_one_factor_and_identical_task():
    base = {'task_id': 'task', 'workload': 'work', 'initial_state': 'empty',
            'environment': {'timeout': 30, 'quota': 10}}
    other = copy.deepcopy(base)
    assert not s.validate_experimental_pair(base, other)[0]
    other['environment']['timeout'] = 5
    assert s.validate_experimental_pair(base, other)[0]
    other['environment']['quota'] = 1
    assert not s.validate_experimental_pair(base, other)[0]
    other = copy.deepcopy(base)
    other['workload'] = 'changed task'
    assert not s.validate_experimental_pair(base, other)[0]


@pytest.mark.parametrize('fault', ['timeout', 'quota'])
def test_observer_tampering_and_inconsistent_measurements(experiment, fault):
    root, build = experiment
    evidence = build(deployment_ok=False, fault=fault)
    run = evidence['execution_results']['deployment']
    observer = Path(run['test_dir']) / 'observer.json'
    event = json.loads(observer.read_text())
    if fault == 'timeout':
        event['elapsed_seconds'] = 0.1
    else:
        event['observed_usage'] = 0
    observer.write_text(json.dumps(event))
    expect(classify(root, evidence), 'inconclusive', 'EVIDENCE_INTEGRITY_FAILURE')
    run['observer_sha256'] = hashlib.sha256(observer.read_bytes()).hexdigest()
    seal(evidence)
    expect(classify(root, evidence), 'inconclusive', 'EVIDENCE_INTEGRITY_FAILURE')


@pytest.mark.parametrize('name', ['test_baseline_passes_all_invariants', 'test_deployment_variant_detects_violation',
    'test_deployment_variant_no_restriction', 'test_classification_deployment_success',
    'test_classification_inconclusive_baseline_fail', 'test_manifest_hash_integrity',
    'test_evidence_bundle_contains_required_fields'])
def test_sprint13_regressions(name):
    assert getattr(s, name)() is True
