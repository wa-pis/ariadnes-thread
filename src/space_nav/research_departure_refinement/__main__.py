"""Check, refine or independently audit the ADR0418 offline diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any
from zipfile import BadZipFile

from .evidence import RETAINED_PINS, SCHEMA, admit, digest, equal, qualify, read, regular, require


def _write(path: Path, value: dict[str, Any]) -> None:
    with path.open('x') as out:
        json.dump(value,out,sort_keys=True,allow_nan=False)
        out.write('\n')


def main(argv: list[str] | None = None) -> int:
    """Bound comparison and separate audit; check never imports the calculation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('check','refine','audit'))
    parser.add_argument('--outcome', required=True, type=Path)
    parser.add_argument('--capsule', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--artificial-pins', nargs=2, metavar=('OUTCOME_SHA256','CAPSULE_SHA256'))
    parser.add_argument('--witness', type=Path)
    parser.add_argument('--authorize-retained', action='store_true')
    parser.add_argument('--qualification', type=Path)
    parser.add_argument('--qualification-sha256')
    args = parser.parse_args(argv)
    retained = args.artificial_pins is None
    pins = RETAINED_PINS if retained else (args.artificial_pins[0],args.artificial_pins[1])
    try:
        require(not args.output.exists() and not args.output.is_symlink(),'fresh output required')
        require((args.witness is not None)==(args.command=='audit'),'audit requires exactly one witness')
        if retained and args.command!='check':
            require(args.authorize_retained and args.qualification is not None and args.qualification_sha256 is not None,
                    'retained refinement requires separate E29.53 authorization and full qualification')
            qualify(args.qualification,args.qualification_sha256)
        else:
            require(not args.authorize_retained and args.qualification is None and args.qualification_sha256 is None,
                    'retained authorization options apply only to retained refinement or audit')
        grid, admission = admit(args.outcome,args.capsule,pins,retained=retained)
        if args.command=='check':
            value = {'schema':SCHEMA+'admission-v1','admission':admission,'refined':False}
        elif args.command=='refine':
            from .producer import refine

            value = {'schema':SCHEMA+'refinement-v1','admission':admission,'refinement':refine(grid)}
        else:
            from .auditor import audit

            raw = regular(args.witness)
            saved = read(raw)
            require(set(saved)=={'schema','admission','refinement'} and saved['schema']==SCHEMA+'refinement-v1'
                    and equal(saved['admission'],admission), 'witness admission metadata differs from saved evidence')
            value = {'schema':SCHEMA+'audit-v1','admission':admission,'witness_sha256':digest(raw),
                     'audit':audit(grid,saved['refinement'])}
        _write(args.output,value)
    except (OSError,ValueError,TypeError,KeyError,IndexError,ArithmeticError,BadZipFile) as exc:
        print(f'departure-directional-screen: {exc}',file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
