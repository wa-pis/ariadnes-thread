"""Read the latest complete passive observation, including terminal empty ps."""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    root = args.output_root
    paths = [path for path in sorted(root.glob('observation-*.json'))
        if (root / path.name.replace('observation-', 'resources-')).is_file()]
    if not paths:
        print(json.dumps({'status': 'NO_COMPLETE_OBSERVATION', 'admission_or_pass_issued': False}))
        return
    spec = importlib.util.spec_from_file_location('passive_full06_summary', Path(__file__).with_name('observe-full06.py'))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    path = paths[-1]
    record = json.loads(path.read_bytes())
    resource_record = json.loads((root / path.name.replace('observation-', 'resources-')).read_bytes())
    result = module.summary(record, resource_record)
    result['observation'] = str(path)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
