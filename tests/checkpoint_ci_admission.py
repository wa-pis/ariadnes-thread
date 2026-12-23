"""Authenticated checkpoint operands, separate from absolute-prefix admission."""

from __future__ import annotations

from hashlib import sha256
import io
from pathlib import Path
import subprocess
import tarfile
from typing import Any

from native_epoch_clock_contract import Refusal, assert_exact_refusal
from space_nav.research_native_epoch import inputs, ladder_contract as contract, ladder_workflow

CONTROL_PATH = 'docs/adr/experiments/0450-checkpoint-controlled-inputs-v3.json'
CONTROL_SHA = '84688bee159fc9ba83f6850a92559a421bcc17302e9842a6bc9b342588fd0d67'


def static_checkpoint_bundle(repo: Path) -> dict[str, Any]:
    """Authenticate saved bytes/history and constructors without reading an installed prefix.

    historical_clock describes the retained capsule only. This bundle must not
    serve as real CaptureSession qualification or native execution authority.
    """
    def checked(root: Path, name: str, expected: str) -> Path:
        path = contract._safe_file(root, name)
        assert sha256(path.read_bytes()).hexdigest() == expected, name
        return path

    design = contract._read_json(checked(repo, contract.DESIGN_PATH, contract.DESIGN_SHA256))
    assert design['schema'] == 'ariadna-e44-exact-hour-coast-design-v1'
    assert design['base_revision'] == contract.BASE_REVISION and design['method_id'] == contract.METHOD_ID
    assert design['retained_inputs_sha256'][contract.TRIAL_PATH] == contract.TRIAL_SHA256
    for name, pin in design['retained_inputs_sha256'].items():
        checked(repo, name, pin)
    for name, pin in design['source_review_sha256'].items():
        checked(repo / 'docs/adr/experiments/0450-design', name, pin)
    raw = subprocess.check_output(['git', '-C', str(repo), 'archive', contract.BASE_REVISION, 'src/space_nav'])
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        historical = {member.name: sha256(archive.extractfile(member).read()).hexdigest()
                      for member in archive.getmembers() if member.isfile()}
    assert all(historical.get(name) == pin for name, pin in design['base_source_sha256'].items())
    trial = contract._read_json(contract._safe_file(repo, contract.TRIAL_PATH))
    recipe = contract.plan(trial)
    assert recipe['profiles'] == design['profiles']
    assert contract._frozen()['coast_stops'] == design['schedule']['coast_stops']
    retained = repo / 'docs/adr/experiments/0449/run'
    base = contract._read_json(contract._safe_file(retained, 'base.json'))
    burn = contract._read_json(contract._safe_file(retained, 'flight/arc-0.json.gz'), compressed=True)
    capsule = contract._read_json(contract._safe_file(retained, 'epoch-capture/terminal-capsule-00000000.json'))
    qualification = contract._read_json(contract._safe_file(
        repo, 'docs/adr/experiments/0448-native-terminal-qualification.json'))
    assert burn['complete'] is True and capsule['capture']['status'] == 'complete'
    assert capsule['epoch_witness']['verdict'] == 'passed' and capsule['clock'] == qualification['clock']
    controls = contract._read_json(checked(repo, CONTROL_PATH, CONTROL_SHA))
    old, selected = qualification['terminal_installed_sha256'], design['installed_source_binary_sha256']
    assert all(old.get(key, value) == value for key, value in selected.items())
    dependencies = controls['installed_dependency_sha256']
    assert type(dependencies) is dict and len(dependencies) == 8
    assert all((old | selected).get(key, value) == value for key, value in dependencies.items())
    return {'design': design, 'design_sha256': contract.DESIGN_SHA256, 'trial': trial, 'plan': recipe,
            'original_base': base, 'burn': burn, 'historical_clock': capsule['clock'],
            'prior_E43_qualification': qualification,
            'source_receipts': {contract.DESIGN_PATH: contract.DESIGN_SHA256,
                                **design['retained_inputs_sha256'],
                                **{f'docs/adr/experiments/0450-design/{name}': pin
                                   for name, pin in design['source_review_sha256'].items()}},
            'retained_inputs_sha256': design['retained_inputs_sha256'],
            'base_source_sha256': design['base_source_sha256'],
            'installed_source_binary_sha256': selected,
            'source_review_sha256': design['source_review_sha256'],
            'native_control_inputs': controls, 'native_control_inputs_sha256': CONTROL_SHA,
            'native_control_installed_sha256': old | selected | dependencies}


def checkpoint_installed_refusal(bundle: dict[str, Any], *, controlled: bool = False) -> Refusal | None:
    """Predict the real first absolute-prefix guard, without rebasing any path."""
    prefix = Path(bundle['design']['installed_prefix'])
    for name, pin in bundle['installed_source_binary_sha256'].items():
        try:
            path = contract._safe_file(prefix, name)
        except contract.CheckpointContractError as error:
            return Refusal(type(error), str(error))
        try:
            raw = path.read_bytes()
        except OSError as error:
            return Refusal(type(error), str(error))
        if sha256(raw).hexdigest() != pin:
            return Refusal(contract.CheckpointContractError, f'E44: installed source/binary changed: {name}')
    if controlled:
        for name, pin in bundle['native_control_installed_sha256'].items():
            try:
                path = inputs.safe_file(prefix, name)
            except ValueError as error:
                return Refusal(type(error), str(error))
            try:
                raw = path.read_bytes()
            except OSError as error:
                return Refusal(type(error), str(error))
            if sha256(raw).hexdigest() != pin:
                return Refusal(ValueError, 'E37: E44 controlled native source/binary changed')
    return None


def checkpoint_operands(repo: Path, *, controlled: bool = False) -> dict[str, Any]:
    """Require genuine saved admission or its exact refusal; return static operands only."""
    bundle = static_checkpoint_bundle(repo)
    refusal = checkpoint_installed_refusal(bundle, controlled=controlled)
    invoke = (lambda: ladder_workflow.NativeBoundary.saved(repo)) if controlled else (lambda: contract.admit_static(repo))
    if refusal is not None:
        assert_exact_refusal(invoke, refusal)
    else:
        admitted = invoke()
        assert admitted['plan'] == bundle['plan'] and admitted['clock'] == bundle['historical_clock']
    return bundle


def control_source_refusal(bundle: dict[str, Any], prefix: Path) -> Refusal | None:
    """Predict the test collector's original current-prefix byte assertion."""
    for name, pin in bundle['native_control_installed_sha256'].items():
        try:
            raw = (prefix / name).read_bytes()
        except OSError as error:
            return Refusal(type(error), str(error))
        if sha256(raw).hexdigest() != pin:
            return Refusal(AssertionError, name)
    return None


def exception_line(refusal: Refusal) -> str:
    """Render the exact final Python traceback line for a predicted exception."""
    kind = refusal.error_type
    name = kind.__qualname__ if kind.__module__ == 'builtins' else f'{kind.__module__}.{kind.__qualname__}'
    return f'{name}: {refusal.message}'
