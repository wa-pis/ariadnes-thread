"""Real cold-process qualification for E22; no SPICE or scientific campaign."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

import pytest
from space_nav import research_sensitivity_cli as cli

FACTORY = Path(__file__).parent / 'fixtures/e22_evaluator.py'


def manufactured(**kwargs: Any) -> dict[str, Any]:
    spec = importlib.util.spec_from_file_location('e22_fixture_data', FACTORY)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.inputs(**kwargs)


def invoke(*args: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable,'-I','-B','-m','space_nav.research_sensitivity_cli',
                           *map(str,args)],text=True,capture_output=True,timeout=30)


def packet(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())


def launch(tmp_path: Path, **options: Any) -> tuple[Path, subprocess.CompletedProcess[str]]:
    data = tmp_path/'input.json'
    data.write_text(json.dumps(manufactured(**options)))
    output = tmp_path/'episode'
    return output, invoke('run',data,output,'--evaluator',FACTORY)


@pytest.mark.parametrize('variant',['affine','zero','quadratic'])
def test_full_cold_chain_and_independent_audit(tmp_path: Path, variant: str) -> None:
    trace = tmp_path/'evaluations.jsonl'
    output, process = launch(tmp_path,variant=variant,trace_path=str(trace))
    assert process.returncode==0,process.stderr
    raw=packet(output/'raw.json')
    assert (raw['objective_calls'],raw['attempted_arcs'],raw['completed_arcs'])==(52,156,156)
    assert len(trace.read_text().splitlines())==52
    assert {r['profile'] for r in raw['rows']}=={'nominal','tighter'}
    history = raw['inputs']['historical_nominal']
    assert len(history) == 3 and history[0] == history[2]
    assert history[1]['controls_hex'] == raw['rows'][1]['controls_hex']
    expected_probe_x_m = {'affine': 1010.0, 'zero': 0.0, 'quadratic': 1010.1}[variant]
    assert history[1]['final_state_si'][0] == expected_probe_x_m
    assert raw['rows'][1]['final_state_si'][0] == pytest.approx(expected_probe_x_m, rel=0, abs=1e-10)
    for records in (raw['plan'], raw['rows']):
        assert [row['historical_matches'] for row in records] == [
            [0, 2] if i in (0, 25) else [1] if i == 1 else [] for i in range(52)]
    before=trace.read_bytes()
    audit=invoke('audit',output)
    assert audit.returncode==0,audit.stderr+(output/'audit.stderr.log').read_text()
    report=packet(output/'audit.json')
    assert report['status']=='passed-comparison-evidence-only'
    assert report['scientific_acceptance'] is False
    assert report['model_adopted'] is False
    assert report['process_succeeded'] is True
    assert trace.read_bytes()==before
    assert invoke('audit',output).returncode==2
    assert invoke('run',tmp_path/'input.json',output,'--evaluator',FACTORY).returncode==2
    assert trace.read_bytes()==before


def test_real_cold_missing_dependency_keeps_first_error(tmp_path: Path) -> None:
    output,process=launch(tmp_path,missing_import=True)
    assert process.returncode==2
    failure=packet(output/'worker-error.json')
    assert 'ModuleNotFoundError' in failure['first_error']
    assert 'e22_deliberately_absent_dependency' in (output/'stderr.log').read_text()
    assert not (output/'collection-start.json').exists()
    assert not (output/'raw.json').exists()


def test_invalid_grid_never_loads_evaluator(tmp_path: Path) -> None:
    data=manufactured(missing_import=True)
    data['model']['h_hex'][0]=(10.0).hex()
    out=tmp_path/'invalid'
    receipt=cli.run(data,out,evaluator=FACTORY)
    assert receipt['process_succeeded'] is False
    failure=packet(out/'worker-error.json')
    assert 'ModuleNotFoundError' not in failure['first_error']
    assert not (out/'collection-start.json').exists()


def test_partial_second_arc_stops_once(tmp_path: Path) -> None:
    output,process=launch(tmp_path,fail_row=2)
    assert process.returncode==2
    raw=packet(output/'raw.json')
    assert raw['status']=='partial-failed'
    assert (raw['objective_calls'],raw['attempted_arcs'],raw['completed_arcs'])==(3,8,7)
    assert 'manufactured second-arc failure' in raw['first_error']
    assert invoke('audit',output).returncode==2
    assert not (output/'audit.json').exists()


def test_actual_watchdog_terminates_stalled_worker(tmp_path: Path) -> None:
    out=tmp_path/'timed'
    try:
        receipt=cli.run(manufactured(sleep_s=5),out,evaluator=FACTORY,limits={'native':0.4})
    except TimeoutError:
        receipt=packet(out/'parent.json')
    assert receipt['process_succeeded'] is False
    assert receipt['first_error']
    assert not (out/'worker-completion.json').exists()


def test_post_save_parent_failure_recovery_without_reexecution(tmp_path: Path) -> None:
    trace=tmp_path/'evaluations.jsonl'
    output,process=launch(tmp_path,parent_collision=str(tmp_path/'episode/parent.json'),trace_path=str(trace))
    assert process.returncode==2
    parent=packet(output/'parent-error.json')
    assert parent['process_succeeded'] is False
    assert 'FileExistsError' in parent['first_error']
    original=(output/'parent.json').read_bytes()
    before=trace.read_bytes()
    assert invoke('audit',output).returncode==0
    report=packet(output/'audit.json')
    assert report['recovered_artifact'] is True
    assert report['process_succeeded'] is False
    assert (output/'parent.json').read_bytes()==original and trace.read_bytes()==before


@pytest.mark.parametrize('damage',['raw','completion','source','late'])
def test_corrupt_or_late_evidence_cannot_recover(tmp_path: Path, damage: str) -> None:
    out,process=launch(tmp_path)
    assert process.returncode==0
    if damage=='raw':
        raw=packet(out/'raw.json')
        raw['rows'][3]['final_mass_kg']+=1
        (out/'raw.json').write_text(json.dumps(raw))
    elif damage=='completion':
        (out/'worker-completion.json').unlink()
    elif damage=='source':
        request=packet(out/'request.json')
        request['evaluator_sha256']='0'*64
        (out/'request.json').write_text(json.dumps(request))
    else:
        (out/'parent-late.json').write_text('{"observed_s":999}\n')
    assert invoke('audit',out).returncode==2
    assert not (out/'audit.json').exists()


def test_native_authorization_refuses_before_import_or_namespace(tmp_path: Path) -> None:
    path=tmp_path/'input.json'
    path.write_text(json.dumps(manufactured()))
    response=invoke('run',path,tmp_path/'native')
    assert response.returncode==2 and 'explicit authorization' in response.stderr
    assert not (tmp_path/'native').exists()


def test_limits_can_only_shorten_and_request_is_pinned(tmp_path: Path) -> None:
    with pytest.raises(ValueError,match='shorten'):
        cli.run(manufactured(),tmp_path/'large',evaluator=FACTORY,limits={'native':1321})
    assert not (tmp_path/'large').exists()
    out,process=launch(tmp_path)
    assert process.returncode==0
    request=packet(out/'request.json')
    claim=packet(out/'claim.json')
    assert request['evaluator_kind']=='injected' and request['native_authorized'] is False
    assert claim['request_sha256']==hashlib.sha256((out/'request.json').read_bytes()).hexdigest()


def test_parent_write_failure_preserves_earlier_watchdog_error(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    original_write = cli._write

    def fail_parent_write(path: Path, value: object) -> None:
        if path.name == "parent.json":
            raise OSError("manufactured parent finalization failure")
        original_write(path, value)

    monkeypatch.setattr(cli, "_write", fail_parent_write)
    output = tmp_path / "timed-parent-failure"
    try:
        receipt = cli.run(manufactured(sleep_s=5), output, evaluator=FACTORY,
                          limits={"native": 0.4})
    except TimeoutError:
        receipt = packet(output / "parent-error.json")
    assert receipt["process_succeeded"] is False
    assert receipt["first_error"]
    assert receipt["first_error"] != receipt["finalization_error"]
    assert "manufactured parent finalization failure" in receipt["finalization_error"]
    assert packet(output / "parent-error.json")["first_error"] == receipt["first_error"]
    assert not (output / "worker-completion.json").exists()


@pytest.mark.parametrize('phase', ['prepare', 'physical', 'total'])
def test_original_phase_caps_stop_stalled_cold_worker(tmp_path: Path, phase: str) -> None:
    import time

    options = {'prepare_sleep_s': 5} if phase == 'prepare' else {'sleep_s': 5}
    out = tmp_path / phase
    started = time.monotonic()
    with pytest.raises(TimeoutError):
        cli.run(manufactured(**options), out, evaluator=FACTORY, limits={phase: 0.4})
    assert time.monotonic() - started < 3.0
    assert packet(out / 'parent.json')['process_succeeded'] is False
    assert not (out / 'worker-completion.json').exists()
    assert (out / 'parent-late.json').exists()


@pytest.mark.parametrize('recovered,field,value', [
    (True, 'process_succeeded', True), (True, 'process_succeeded', 1),
    (True, 'finalization_error', None), (True, 'first_error', None),
    (False, 'process_succeeded', False), (False, 'process_succeeded', 1),
    (False, 'first_error', 'concealed failure'), (False, 'exit_code', False),
])
def test_receipt_classification_cannot_promote_failure(
    tmp_path: Path, recovered: bool, field: str, value: Any,
) -> None:
    options = {'parent_collision': str(tmp_path / 'episode/parent.json')} if recovered else {}
    out, process = launch(tmp_path, **options)
    assert process.returncode == (2 if recovered else 0)
    path = out / ('parent-error.json' if recovered else 'parent.json')
    receipt = packet(path)
    receipt[field] = value
    path.write_text(json.dumps(receipt))
    assert invoke('audit', out).returncode == 2
    assert not (out / 'audit.json').exists()


def test_signed_zero_input_identity_cannot_change_during_recovery(tmp_path: Path) -> None:
    out, process = launch(tmp_path)
    assert process.returncode == 0
    raw = packet(out / 'raw.json')
    raw['inputs']['target_state_si'][0] = -0.0
    (out / 'raw.json').write_text(json.dumps(raw))
    pin = hashlib.sha256((out / 'raw.json').read_bytes()).hexdigest()
    for name in ('worker-completion.json', 'parent.json'):
        record = packet(out / name)
        record['raw_sha256'] = pin
        (out / name).write_text(json.dumps(record))
    assert invoke('audit', out).returncode == 2
    assert 'raw input/clock identity changed' in (out / 'audit.stderr.log').read_text()


def test_large_close_secants_pass_actual_cold_chain_with_history(tmp_path: Path) -> None:
    trace = tmp_path / "evaluations.jsonl"
    output, process = launch(tmp_path, variant="cancellation", trace_path=str(trace))
    assert process.returncode == 0, process.stderr
    raw = packet(output / "raw.json")
    assert (raw["objective_calls"], raw["attempted_arcs"], raw["completed_arcs"]) == (52, 156, 156)
    assert len(trace.read_text().splitlines()) == 52
    history = raw["inputs"]["historical_nominal"]
    assert len(history) == 3 and history[0] == history[2]
    for records in (raw["plan"], raw["rows"]):
        assert [row["historical_matches"] for row in records] == [
            [0, 2] if i in (0, 25) else [1] if i == 1 else [] for i in range(52)]
    assert raw["rows"][1]["final_state_si"] == history[1]["final_state_si"]
    before = trace.read_bytes()
    audit = invoke("audit", output)
    assert audit.returncode == 0, audit.stderr + (output / "audit.stderr.log").read_text()
    report = packet(output / "audit.json")
    assert (report["rows_checked"], report["attempted_arcs_checked"], report["columns_checked"]) == (52, 156, 24)
    assert report["arithmetic"] == "exact-rational-from-binary64"
    assert report["scientific_acceptance"] is report["model_adopted"] is False
    assert trace.read_bytes() == before
