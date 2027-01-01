"""Bind actual completed Full06/base-retainer receipts without inventing success."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).absolute().parent
WORK = HERE.parent


def bind(value: object) -> object:
    if isinstance(value, dict):
        if set(value) == {'path', 'sha256'}:
            path = Path(value['path'])
            assert path.is_absolute() and path.is_file() and not path.is_symlink()
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            assert value['sha256'] is None or value['sha256'] == digest
            return {'path': str(path), 'sha256': digest}
        return {key: bind(item) for key, item in value.items()}
    if isinstance(value, list):
        return [bind(item) for item in value]
    return value


def main() -> None:
    config = bind(json.loads((HERE / 'config.template.json').read_bytes()))
    assert isinstance(config, dict)
    process = json.loads(Path(config['base_retainer_capture']['process']['path']).read_bytes())
    assert process['raw_wait_status'] == process['returncode'] == 0
    assert process['stderr_sha256'] == hashlib.sha256(b'').hexdigest()
    retained = json.loads(Path(config['base_retainer_capture']['stdout']['path']).read_bytes())
    assert retained['sha256'] == config['base_qualification']['sha256'] == '3fd4bc47b1758ee54f10754901e14ba878acb44d8a2b42d6b38e9476a9efd6b7'
    assert retained['same_generation_native_packages'] is retained['saved_receipt_replayed'] is True
    assert retained['native_recollected'] is retained['retained_mission_dispatch'] is False
    assert retained['scientific_imports'] == retained['claims_consumed'] == 0
    config['root_freeze_released_after_successful_base_retainer'] = True
    target = WORK / 'full06-continuation-retention-actual-config-01.json'
    data = (json.dumps(config, indent=2, sort_keys=True) + '\n').encode()
    with target.open('xb') as stream:
        stream.write(data)
    print(json.dumps({'configuration': {'path': str(target), 'sha256': hashlib.sha256(data).hexdigest()},
                      'base_qualification': config['base_qualification'],
                      'last_frozen_gate_released_by_actual_successful_retainer': True,
                      'canonical_writes': 0}))


if __name__ == '__main__':
    main()
