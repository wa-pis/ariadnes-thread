"""Independent exact-source review, using stdlib/Git reads only.

No project imports, tests, native libraries, scientific entry/admission/audit or
claims execute here. The dataclasses experiment mirrors inspected declarations
without evaluating any project source. Outputs are exclusive and external.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from dataclasses import asdict, make_dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

REPO = Path('/Users/agrudin/dev/my/ariadna')
OUT = Path(__file__).resolve().parent
BASE = '604e155adc3dd5a4b22b68d849668072650c402c'
REVIEWED_HEAD = '7ba3fdf2145e83bf0a859254b1b78f0e7b2d3ac9'
INVENTORY = OUT / 'e45-recovery-inventory.json'
Q_PATH = 'docs/adr/experiments/0453-integrated-ignition-qualification.json'
Q_SHA = 'bee4c0399c2dca8c9d1ee38b062f4ebf01fa22c9d84275beef3352187079271c'
PRIOR44 = 'docs/adr/experiments/0450-checkpoint-qualification.json'
PRIOR44_SHA = 'c33a1904efc14dbe060de83678040a8ad159400986cd932ea01d9fdd9f3fba21'
REFERENCE = 'docs/adr/experiments/0445/campaign/observations/case-00000030/context.json'
AUDIT = 'src/space_nav/research_native_epoch/ignition_audit.py'
ENTRY = 'src/space_nav/research_native_epoch/ignition_entry.py'
CHECKS = []


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError('duplicate JSON key ' + k)
        result[k] = v
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def git(*args):
    return subprocess.check_output(['git', '-C', str(REPO), *args], env=os.environ | {'GIT_OPTIONAL_LOCKS': '0'})


def blob(path):
    return git('show', BASE + ':' + path)


def check(name, passed, detail=None):
    value = {'name': name, 'passed': bool(passed)}
    if detail is not None:
        value['detail'] = detail
    CHECKS.append(value)


def dump(node):
    return ast.dump(node, include_attributes=False)


def sources():
    return {p.relative_to(REPO).as_posix(): sha(p.read_bytes())
            for p in sorted((REPO / 'src/space_nav').rglob('*.py'))}


def derived_compatibility(current, previous, historical):
    changed = {p: {'old': h, 'new': current[p]} for p, h in previous.items() if current[p] != h}
    new = {p: h for p, h in current.items() if p not in previous}
    allowed = {'src/space_nav/research_propagation.py',
               'src/space_nav/research_native_epoch/capture.py',
               'src/space_nav/research_native_epoch/terminal.py',
               'src/space_nav/research_native_epoch/__main__.py'}
    descriptor = {'old_sources_sha256': sha(encode(previous)),
                  'new_sources_sha256': sha(encode(current)),
                  'historical_case_sources_sha256': sha(encode(historical)),
                  'changed': changed, 'new': new, 'review_required': True}
    if set(changed) - allowed:
        descriptor['ci_profile'] = 'ariadna-e45-ci-integration-0e860d8-v1'
    return descriptor


def main():
    check('isolated_pinned_stdlib_review', sys.flags.isolated and sys.flags.dont_write_bytecode
          and sys.version_info[:3] == (3, 12, 14))
    head = git('rev-parse', 'HEAD').decode().strip()
    check('reviewed_exact_current_HEAD', head == REVIEWED_HEAD)
    check('actual_HEAD_preserves_previous_HEAD_as_direct_parent',
          git('rev-parse', REVIEWED_HEAD + '^').decode().strip() == '7d86f9e96c331580a5687e642dc7e3c1f5247818')
    check('intervening_commit_changes_exactly_two_retained_HTTP_documents_only',
          set(git('diff-tree', '--no-commit-id', '--name-only', '-r', REVIEWED_HEAD).decode().splitlines())
          == {'docs/adr/experiments/0455/execution/freshness-20261225T123240.863651Z/github-commit.http',
              'docs/adr/experiments/0455/execution/freshness-20261225T123240.863651Z/github-compare.http'})
    current = sources()
    old_q_raw = (REPO / Q_PATH).read_bytes()
    old_q, inventory, reference = read(REPO / Q_PATH), read(INVENTORY), read(REPO / REFERENCE)
    check('immutable_original_Q_authentic', sha(old_q_raw) == Q_SHA and old_q_raw == blob(Q_PATH))
    check('exact164_source_paths_preserved', len(current) == 164 and set(current) == set(old_q['inputs']['sources']))
    baseline = {p: sha(blob(p)) for p in current}
    changed = {p: {'old': baseline[p], 'new': current[p]} for p in current if baseline[p] != current[p]}
    check('exactly_two_production_sources_changed_against_recorded604', set(changed) == {AUDIT, ENTRY})
    check('other162_production_sources_byte_identical', sum(current[p] == baseline[p] for p in current) == 162)
    git_changed = set(git('diff', '--name-only', BASE, '--', 'src').decode().splitlines())
    check('Git_production_delta_exactly_same_two_no_other_source_data_edits', git_changed == {AUDIT, ENTRY})
    check('maintained_saved_inventory_exactly_matches_all_current164_source_bytes', inventory['inputs']['sources'] == current)
    check('maintained_inventory_runtime_unchanged_from_original_Q', inventory['inputs']['runtime'] == old_q['inputs']['runtime'])
    fixed_inventory = {k: v for k, v in inventory.items() if k not in {'inputs', 'source_compatibility'}}
    check('every_other_inventory_field_matches_original_authority',
          all(old_q.get(k) == v for k, v in fixed_inventory.items()), sorted(fixed_inventory))
    collectors = {p: sha((REPO / p).read_bytes()) for p in old_q['collector_source_sha256']}
    check('both_collector_sources_unchanged', len(collectors) == 2
          and collectors == old_q['collector_source_sha256'] == inventory['collector_source_sha256'])
    retained_pins = {p: sha((REPO / p).read_bytes()) for p in old_q['retained_inputs_sha256']}
    check('all33_retained_plan_design_historical_input_pins_unchanged',
          len(retained_pins) == 33 and retained_pins == old_q['retained_inputs_sha256'])
    prior_raw = (REPO / PRIOR44).read_bytes()
    prior = read(REPO / PRIOR44)
    check('prior_E44_qualification_identity_unchanged', sha(prior_raw) == PRIOR44_SHA)
    compatibility = derived_compatibility(current, prior['inputs']['sources'], reference['manifest']['sources'])
    check('independent_full_compatibility_equals_actual_maintained_inventory',
          compatibility == inventory['source_compatibility'])
    old_compatibility = old_q['source_compatibility']
    check('compatibility_only_updates_the_two_existing_new_source_pins_and_fullmap_digest',
          compatibility['changed'] == old_compatibility['changed']
          and {k: v for k, v in compatibility.items() if k not in {'new', 'new_sources_sha256'}}
          == {k: v for k, v in old_compatibility.items() if k not in {'new', 'new_sources_sha256'}}
          and set(compatibility['new']) == set(old_compatibility['new'])
          and {p for p in compatibility['new'] if compatibility['new'][p] != old_compatibility['new'][p]}
          == {AUDIT, ENTRY})

    # Remove exactly the proposed syntactic changes, then compare whole modules.
    audit_before = ast.parse(blob(AUDIT))
    audit_after = ast.parse((REPO / AUDIT).read_bytes())
    encoded_patterns = {
        dump(ast.parse('encode({k: v for k, v in ' + name + '["manifest"].items() '
                       'if k not in {"head", "sources", "qualification_sha256"}})', mode='eval').body)
        for name in ('base', 'old')}

    class RemoveOnlyManifestEncoding(ast.NodeTransformer):
        count = 0
        def visit_Call(self, node):
            if dump(node) in encoded_patterns:
                self.count += 1
                return node.args[0]
            return self.generic_visit(node)

    normalizer = RemoveOnlyManifestEncoding()
    normalized_audit = normalizer.visit(deepcopy(audit_after))
    check('whole_audit_AST_diff_is_only_two_exact_filtered_manifest_encode_wrappers',
          normalizer.count == 2 and dump(normalized_audit) == dump(audit_before))
    entry_before = ast.parse(blob(ENTRY))
    entry_after = ast.parse((REPO / ENTRY).read_bytes())
    admit_pattern = dump(ast.parse('workflow.admit(base, bundle, reviewed)').body[0])
    preflight_nodes = [n for n in ast.walk(entry_after) if isinstance(n, ast.If)
                       and dump(n.test) == dump(ast.parse('args.mode == "preflight"', mode='eval').body)]
    check('one_actual_preflight_branch_contains_admit_after_verify_before_write',
          len(preflight_nodes) == 1 and len(preflight_nodes[0].body) == 5
          and isinstance(preflight_nodes[0].body[0], ast.Assign)
          and dump(preflight_nodes[0].body[2]) == admit_pattern
          and isinstance(preflight_nodes[0].body[1], ast.Expr)
          and isinstance(preflight_nodes[0].body[1].value, ast.Call)
          and isinstance(preflight_nodes[0].body[1].value.func, ast.Name)
          and preflight_nodes[0].body[1].value.func.id == 'verify_context'
          and isinstance(preflight_nodes[0].body[3], ast.Expr)
          and isinstance(preflight_nodes[0].body[3].value, ast.Call)
          and isinstance(preflight_nodes[0].body[3].value.func, ast.Name)
          and preflight_nodes[0].body[3].value.func.id == 'write')
    normalized_entry = deepcopy(entry_after)
    normalized_branches = [n for n in ast.walk(normalized_entry) if isinstance(n, ast.If)
                           and dump(n.test) == dump(ast.parse('args.mode == "preflight"', mode='eval').body)]
    if len(normalized_branches) == 1:
        normalized_branches[0].body = [n for n in normalized_branches[0].body if dump(n) != admit_pattern]
    check('whole_entry_AST_diff_is_only_one_added_existing_admit_call_in_preflight',
          dump(normalized_entry) == dump(entry_before))
    for path, before, after in ((AUDIT, audit_before, audit_after), (ENTRY, entry_before, entry_after)):
        constants = lambda tree: [(type(n.value).__name__, repr(n.value)) for n in ast.walk(tree)
                                  if isinstance(n, ast.Constant) and isinstance(n.value, (int, float, bool))]
        check('numeric_and_boolean_constants_unchanged:' + path, constants(before) == constants(after))
    contract_raw = (REPO / 'src/space_nav/research_e31/tnw_refusal_contract.py').read_bytes()
    check('canonical_encoder_itself_byte_unchanged',
          contract_raw == blob('src/space_nav/research_e31/tnw_refusal_contract.py'))
    encoder_tree = ast.parse(contract_raw)
    encoder_fn = next(n for n in encoder_tree.body if isinstance(n, ast.FunctionDef) and n.name == 'encode')
    expected_encoder = ast.parse('def encode(data: object) -> bytes:\n'
                                '    """Encode canonical ASCII JSON and refuse JSON NaN/Infinity."""\n'
                                '    return (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\\n").encode("ascii")\n').body[0]
    check('independent_encoder_spelling_matches_actual_maintained_AST', dump(encoder_fn) == dump(expected_encoder))

    # Source-shaped dataclass instances, made only through Python's stdlib.
    trajectory = ast.parse((REPO / 'src/space_nav/trajectory.py').read_bytes())
    fields = {}
    for node in trajectory.body:
        if isinstance(node, ast.ClassDef) and node.name in {
                '_SolarRadiationPressureResource', '_CollisionSurfaceResource', '_CollisionResource'}:
            fields[node.name] = [(n.target.id, ast.unparse(n.annotation)) for n in node.body
                                 if isinstance(n, ast.AnnAssign)]
    check('source_declares_exact_three_relevant_tuple_fields',
          dict(fields['_SolarRadiationPressureResource'])['occulting_bodies'] == 'tuple[str, ...]'
          and dict(fields['_CollisionResource'])['surfaces'] == 'tuple[_CollisionSurfaceResource, ...]'
          and all(dict(fields['_CollisionSurfaceResource'])[k] == 'tuple[float, float, float]'
                  for k in ('expected_radius_vector_m', 'actual_radius_vector_m')))
    cls = {name: make_dataclass(name, declarations, frozen=True, slots=True)
           for name, declarations in fields.items()}
    archived_forces = deepcopy(reference['manifest']['forces'])
    srp_args = deepcopy(archived_forces['srp'])
    srp_args['occulting_bodies'] = tuple(srp_args['occulting_bodies'])
    srp = cls['_SolarRadiationPressureResource'](**srp_args)
    collision_args = deepcopy(archived_forces['collision'])
    surfaces = []
    for row in collision_args['surfaces']:
        for k in ('expected_radius_vector_m', 'actual_radius_vector_m'):
            row[k] = tuple(row[k])
        surfaces.append(cls['_CollisionSurfaceResource'](**row))
    collision_args['surfaces'] = tuple(surfaces)
    collision = cls['_CollisionResource'](**collision_args)
    fresh_forces = deepcopy(archived_forces)
    fresh_forces.update(srp=asdict(srp), collision=asdict(collision))
    check('stdlib_asdict_mirror_reproduces_18_source_declared_tuple_paths',
          len(surfaces) == 8 and isinstance(fresh_forces['srp']['occulting_bodies'], tuple)
          and isinstance(fresh_forces['collision']['surfaces'], tuple)
          and all(isinstance(s[k], tuple) for s in fresh_forces['collision']['surfaces']
                  for k in ('expected_radius_vector_m', 'actual_radius_vector_m')))
    check('source_shaped_raw_manifest_forces_refuse_while_canonical_bytes_match',
          fresh_forces != archived_forces and encode(fresh_forces) == encode(archived_forces))
    semantics = {
        'tuple_list_same_serialized_array': encode({'a': (1, 2)}) == encode({'a': [1, 2]}),
        'dictionary_insertion_order_canonicalized': encode({'b': 2, 'a': 1}) == encode({'a': 1, 'b': 2}),
        'array_order_preserved': encode(['Moon', 'Earth']) != encode(['Earth', 'Moon']),
        'signed_float_zero_preserved': encode(-0.0) != encode(0.0),
        'integer_float_distinguished': encode(1) != encode(1.0),
        'boolean_integer_distinguished': encode(True) != encode(1),
        'adjacent_binary64_values_distinguished': encode(1.0) != encode(math.nextafter(1.0, math.inf)),
        'missing_vs_extra_field_distinguished': encode({'a': 1}) != encode({'a': 1, 'b': None}),
        'string_vs_numeric_value_distinguished': encode('1') != encode(1),
    }
    for value in (float('nan'), float('inf'), -float('inf')):
        try:
            encode(value)
        except ValueError:
            semantics['nonfinite_' + str(value) + '_refused'] = True
        else:
            semantics['nonfinite_' + str(value) + '_refused'] = False
    check('canonical_serialization_preserves_all_required_order_numeric_and_presence_distinctions',
          all(semantics.values()), semantics)
    check('all164_reviewed_source_bytes_still_frozen_at_end', current == sources())
    check('inventory_bytes_still_exact_at_end', encode(inventory) == INVENTORY.read_bytes())
    passing = all(row['passed'] for row in CHECKS)
    report = {
        'schema': 'ariadna-e45-source-api-review-v1',
        'reviewed': passing, 'passed': passing,
        'scientific_helpers_settings_and_gates_unchanged': passing,
        'compatibility': compatibility,
        'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'reviewed_head': head, 'base_revision': BASE,
        'script_sha256': sha(Path(__file__).read_bytes()),
        'Git_read_environment': {'GIT_OPTIONAL_LOCKS': '0'},
        'review_attempt_history': 'Initial source reader preserved27/28: old expectedHEAD7d86 had advanced to docs-only7ba. This v2 pins7ba and proves its exact two-HTTP-document delta; physical/source criteria unchanged.',
        'inventory_descriptor': {'path': str(INVENTORY), 'sha256': sha(INVENTORY.read_bytes())},
        'production_source_sha256': current, 'production_changes': changed,
        'collector_source_sha256': collectors,
        'retained_inputs_sha256': retained_pins,
        'checks': CHECKS, 'check_count': len(CHECKS),
        'passed_count': sum(row['passed'] for row in CHECKS),
        'narrow_compatibility_findings': [
            'Exactly two of164 production files changed from recorded604; all162 other modules and both native collectors are byte-identical.',
            'The audit whole-module AST differs only by encode wrapping the same two filtered manifests. Original seed/resource/manifest exclusion keys, source compatibility gates, required fields and numeric thresholds are unchanged.',
            'Canonical encoding preserves all physical values, array order, signed float zero, int/float and bool/number distinctions and field presence; tuple/list share the intended JSON array representation. NaN/Infinity still refuse.',
            'The entry whole-module AST differs only by invoking existing workflow.admit after verify_context and before preflight writes success; no evaluator or claim is added to preflight.',
            'The unchanged native.prepare uses asdict on tuple-bearing SRP/collision dataclasses. Stdlib dataclass mirrors from the actual source declarations reproduce18tuple-bearing paths and byte-equal canonical JSON. This is a source-derived demonstration, not captured runtime evidence from the consumed process.',
            'The independently derived descriptor exactly matches maintained current inventory; unchanged E44 compatibility restrictions accept the updated hashes of two existing new ignition modules without whitelist widening.',
        ],
        'source_scope': 'Production diff only. Tests and full-suite outcomes are separate engineering evidence and are not certified by this review.',
        'full_qualification_observation': {'status': 'pending', 'success_claimed': False},
        'physical_validation': False, 'target_closure': False,
        'direct_internal_observation': False,
        'limitations': [
            'This is source/API compatibility acceptance for exact pinned bytes, not completed full Make, native qualification, a new Q, numerical baseline or retained recovery execution.',
            'Root-provided maintained saved-only inventory was read, not executed or replayed by this reviewer. No project imports, tests, native/SPICE, preflight/run/audit or claims were invoked.',
            'Full frozen portable/live qualification, fresh controlled package, final snapshot comparison and separate guarded Q replay remain mandatory. Any production byte change invalidates this exact review until independently reviewed again.',
            'Consumed E45.3 failure/Q/claims remain immutable. A distinct authorized E45.4 requires freshly committed Q and exclusive new output/claims before native arc dispatch.',
        ],
    }
    target = OUT / 'e45-recovery-source-api-review-v2.json'
    with target.open('xb') as stream:
        stream.write(encode(report))
    print(json.dumps({'report': str(target), 'sha256': sha(target.read_bytes()),
                      'checks': len(CHECKS), 'passed': report['passed_count'], 'ok': passing,
                      'failed': [row['name'] for row in CHECKS if not row['passed']]}, sort_keys=True))
    return 0 if passing else 1


if __name__ == '__main__':
    raise SystemExit(main())
