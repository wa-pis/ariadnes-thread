"""Independent, standard-library audit of lossless native Time observations.

The qualified clock represents TDB seconds since J2000 as full hours and a
binary64 within-hour member. Mathematical totals, componentwise native
comparison, and separately rounded native arithmetic are distinct witnesses.
This module never imports a native binding, scientific engine or optimizer.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
import json
from math import isfinite
import struct
from typing import Any, Mapping


_RECORD_SCHEMA = "ariadna-native-epoch-check-v1"
_CLOCK = {
    "tudatpy": "1.0.0", "build": "py312h2196d89_3", "subdir": "osx-arm64",
    "package_sha256": "fd5a9c1a98723cbf7af202352990e189c296b46d4b0adabe29344e7565925e01",
    "long_double_mantissa_bits": 53, "long_double_max_exponent": 1024,
    "time_header_sha256": "215ef2ee0856a6d476580ec5a4c447a4403a4d51d11bde4cbdc410e423a316d6",
    "modulo_header_sha256": "68b0d86c0a5d0c2eeadba6ed90b88db7098e7d5cc0eda0a7013b0cd2bc8f685d",
    "floor_header_sha256": "453747db3b4a758ee74917ffbea2edf4e20261636a32256409da35e72f9851f3",
    "kernel_sha256": "4b36447713fef9a6ec23a73bd5642833381a0645ee573573144ed492f88b1f12",
    "period_s": 3600, "same_period_radius_s": "1/562949953421312",
    "rollover_radius_s": "1/68719476736", "maximum_absolute_epoch_s": 2**42,
    "binding_source_sha256": "a70324509ecaec7359de2db3b9c888859a5230ee6aa0fb7c2b54495abb5287a3",
}
_NATIVE_TYPES = {"tudatpy.kernel.astro.time_representation.Time",
                 "tudatpy.astro.time_representation.Time"}
_INT_MIN, _INT_MAX = -(2**31), 2**31 - 1


class CaptureAuditError(ValueError):
    """The serialized diagnostic cannot establish its claimed witness."""


@dataclass(frozen=True, slots=True)
class _Binary64:
    exact: Fraction
    word: str

    @property
    def negative_zero(self) -> bool:
        return self.exact == 0 and self.word.startswith("-")


@dataclass(frozen=True, slots=True)
class _Split:
    periods: int
    seconds: _Binary64

    @property
    def total(self) -> Fraction:
        return Fraction(self.periods * 3600) + self.seconds.exact


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise CaptureAuditError(message)


def _map(value: Any, field: str, keys: set[str] | None = None) -> dict[str, Any]:
    _require(type(value) is dict, f"{field}: expected a JSON object")
    _require(all(type(key) is str for key in value), f"{field}: non-string key")
    if keys is not None:
        _require(set(value) == keys, f"{field}: missing or unexpected fields")
    return value


def _json_value(value: Any, field: str) -> None:
    if value is None or type(value) in (str, bool, int):
        return
    if type(value) is float:
        _require(isfinite(value), f"{field}: nonfinite JSON number")
        return
    if type(value) is list:
        for index, item in enumerate(value):
            _json_value(item, f"{field}[{index}]")
        return
    if type(value) is dict:
        for key, item in _map(value, field).items():
            _json_value(item, f"{field}.{key}")
        return
    raise CaptureAuditError(f"{field}: not a JSON scalar/container")


def _same_json(left: Any, right: Any) -> bool:
    """JSON identity preserves bool/int and int/float distinctions."""
    return json.dumps(left, sort_keys=True, separators=(",", ":"), allow_nan=False) == json.dumps(
        right, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _integer(value: Any, field: str, *, minimum: int = _INT_MIN,
             maximum: int = _INT_MAX) -> int:
    _require(type(value) is int and minimum <= value <= maximum,
             f"{field}: integer outside qualified range")
    return value


def _word(value: Any, field: str) -> _Binary64:
    _require(type(value) is str, f"{field}: expected binary64 hex word")
    try:
        parsed = float.fromhex(value)
    except (ValueError, OverflowError) as error:
        raise CaptureAuditError(f"{field}: invalid binary64 word") from error
    _require(isfinite(parsed) and parsed.hex() == value,
             f"{field}: nonfinite or noncanonical binary64 word")
    return _Binary64(Fraction(parsed), value)


def _nearest_integer(value: Fraction) -> int:
    quotient, remainder = divmod(value.numerator, value.denominator)
    twice = 2 * remainder
    return quotient + int(twice > value.denominator
                          or (twice == value.denominator and quotient % 2 == 1))


def _round(value: Fraction, *, negative_zero: bool = False) -> _Binary64:
    """Round an exact rational to IEEE binary64, nearest/ties-to-even.

    Integer significand rounding is independent of Python's float conversion
    and arithmetic. struct only renders the resulting explicitly chosen bits.
    """
    sign = value < 0 or (value == 0 and negative_zero)
    absolute = abs(value)
    if absolute == 0:
        bits = int(sign) << 63
    else:
        exponent = absolute.numerator.bit_length() - absolute.denominator.bit_length()
        power = Fraction(2**exponent) if exponent >= 0 else Fraction(1, 2**-exponent)
        if absolute < power:
            exponent -= 1
        quantum_exponent = max(exponent - 52, -1074)
        quantum = (Fraction(2**quantum_exponent) if quantum_exponent >= 0
                   else Fraction(1, 2**-quantum_exponent))
        significand = _nearest_integer(absolute / quantum)
        if significand == 0:
            bits = int(sign) << 63
        elif quantum_exponent == -1074 and significand < 2**52:
            bits = (int(sign) << 63) | significand
        else:
            if significand == 2**53:
                significand //= 2
                quantum_exponent += 1
            exponent = quantum_exponent + 52
            _require(-1022 <= exponent <= 1023, "binary64 oracle: arithmetic overflow")
            bits = (int(sign) << 63) | ((exponent + 1023) << 52) | (significand - 2**52)
    parsed = struct.unpack(">d", bits.to_bytes(8, "big"))[0]
    return _Binary64(Fraction(parsed), parsed.hex())


def _subtract(left: _Binary64, right: _Binary64) -> _Binary64:
    return _round(left.exact - right.exact,
                  negative_zero=left.negative_zero and right.exact == 0
                  and not right.negative_zero)


def _normalize(periods: int, seconds: _Binary64) -> _Split:
    """Replay the pinned C++ constructor, including each rounded operation."""
    _integer(periods, "native arithmetic full periods")
    if seconds.exact < 0 or seconds.exact >= 3600:
        quotient = _round(seconds.exact / 3600).exact
        shift = _integer(quotient.numerator // quotient.denominator,
                         "native normalization quotient")
        product = _round(Fraction(3600 * shift))
        seconds = _subtract(seconds, product)
        periods = _integer(periods + shift, "native normalized full periods")
    return _Split(periods, seconds)


def _difference(left: _Split, right: _Split) -> _Split:
    """Replay native subtraction and the pinned binding's returned Time copy.

    timeType.h operator- constructs the first normalized Time. The binding's
    py::self - py::self returns it through type_caster_base<Time>'s move
    constructor; Time has only its explicit copy constructor, which normalizes
    again (timeType.h:111). The pinned kernel's 0xd75a0 caster confirms that
    second normalization. It matters when the first remainder rounds to 3600.
    This is exactly one return-copy operation, not normalization to convergence.
    """
    constructed = _normalize(left.periods - right.periods,
                             _subtract(left.seconds, right.seconds))
    return _normalize(constructed.periods, constructed.seconds)


def _projection(value: _Split) -> _Binary64:
    product = _round(Fraction(value.periods * 3600))
    return _round(product.exact + value.seconds.exact,
                  negative_zero=product.negative_zero and value.seconds.negative_zero)


def _equal(left: _Split, right: _Split) -> bool:
    return left.periods == right.periods and left.seconds.exact == right.seconds.exact


def _split_record(value: _Split) -> dict[str, Any]:
    return {"full_periods": value.periods, "seconds_into_period_hex": value.seconds.word,
            "total_s_rational": str(value.total)}


def _scalar(value: Any, field: str) -> Any:
    item = _map(value, field)
    _require(type(item.get("type")) is str and bool(item["type"]), f"{field}: missing type")
    status = item.get("status")
    if status == "finite":
        _map(item, field, {"type", "status", "hex"})
        _require(item["type"] == "builtins.float", f"{field}: finite scalar is not Python float")
        return float.fromhex(_word(item["hex"], field).word)
    if status == "value":
        _map(item, field, {"type", "status", "value"})
        types = {"builtins.bool": bool, "builtins.int": int, "builtins.str": str,
                 "builtins.NoneType": type(None)}
        _require(item["type"] in types and type(item["value"]) is types[item["type"]],
                 f"{field}: scalar type/value disagree")
        return item["value"]
    if status == "nonfinite":
        _map(item, field, {"type", "status", "value"})
        _require(item["type"] == "builtins.float" and item["value"] in ("nan", "+inf", "-inf"),
                 f"{field}: invalid nonfinite scalar")
        return float({"nan": "nan", "+inf": "inf", "-inf": "-inf"}[item["value"]])
    raise CaptureAuditError(f"{field}: missing or unsupported scalar")


def _error(value: Any, field: str) -> dict[str, str]:
    item = _map(value, field, {"type", "message"})
    _require(all(type(item[key]) is str for key in item) and bool(item["type"]),
             f"{field}: invalid error type/message")
    return item


def _snapshot(value: Any, field: str) -> _Split:
    item = _map(value, field)
    _require(item.get("status") == "exact", f"{field}: missing, unavailable or lossy native components")
    _map(item, field, {"type", "status", "full_periods", "seconds_into_period_hex", "roundtrip"})
    _require(item["type"] in _NATIVE_TYPES, f"{field}: unsupported native type")
    split = _Split(_integer(item["full_periods"], f"{field}.full_periods"),
                   _word(item["seconds_into_period_hex"], f"{field}.seconds_into_period_hex"))
    _require(0 <= split.seconds.exact < 3600, f"{field}: unnormalized native remainder")
    proof = _map(item["roundtrip"], f"{field}.roundtrip",
                 {"equal", "zero_native_equal", "zero_projected"})
    for key in ("equal", "zero_native_equal"):
        _require(_scalar(proof[key], f"{field}.roundtrip.{key}") is True,
                 f"{field}: round trip is not literally True")
    projected_zero = _scalar(proof["zero_projected"], f"{field}.roundtrip.zero_projected")
    _require(type(projected_zero) is float and projected_zero == 0.0,
             f"{field}: round-trip difference does not project to zero")
    reconstructed = _normalize(split.periods, split.seconds)
    _require(_equal(reconstructed, split), f"{field}: components do not survive source constructor")
    zero = _difference(reconstructed, split)
    _require(_equal(zero, _Split(0, _round(Fraction(0))))
             and _projection(zero).word == projected_zero.hex(),
             f"{field}: reconstructed native zero projection disagrees")
    return split


def _scope(value: Any) -> dict[str, Any]:
    item = _map(value, "scope", {"arc", "arc_ordinal", "incoming", "origin", "metadata", "boundary"})
    _require(type(item["arc"]) is str and bool(item["arc"]), "scope.arc: missing arc")
    _integer(item["arc_ordinal"], "scope.arc_ordinal", minimum=0)
    _require(item["boundary"] in ("start", "end", "unspecified"), "scope.boundary: unsupported role")
    for name, length in (("incoming", 7), ("origin", 3)):
        if name == "origin" and item[name] is None:
            continue
        _require(type(item[name]) is list and len(item[name]) == length, f"scope.{name}: invalid shape")
        for index, word in enumerate(item[name]):
            _word(word, f"scope.{name}[{index}]")
    metadata = _map(item["metadata"], "scope.metadata")
    for key in ("start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex"):
        _word(metadata.get(key), f"scope.metadata.{key}")
    return item


def _check_results(record: dict[str, Any], witnesses: dict[str, Any]) -> bool | None:
    kind, stages = record["kind"], record["stages"]
    results = _map(record["results"], "results", {"equal", "not_equal", "offset", "projected"})
    operands = _map(record["operands"], "operands", {"actual", "expected", "difference"})
    predicates = _map(record["predicates"], "predicates")
    full = (["constructor", "equality", "subtraction", "offset", "projection", "predicates"]
            if kind == "exact-receipt" else ["history", "constructor", "inequality", "predicates"])
    empty = kind == "native-start" and predicates.get("native_history_empty") is not None and (
        _scalar(predicates["native_history_empty"], "predicates.native_history_empty") is True)
    if empty:
        _require(stages == ["history", "predicates"] and record["operation_stage"] == "predicates",
                 "stages: empty history sequence disagrees")
        _require(all(value is None for value in operands.values())
                 and all(value is None for value in results.values())
                 and set(predicates) == {"native_history_empty"}, "empty history: synthesized operands/results")
        witnesses["native_history_empty"] = True
        return None
    _require(type(stages) is list and all(type(stage) is str for stage in stages)
             and stages == full[:len(stages)], "stages: not an original-operation prefix")
    operation_error = record["verdict"] == "operation-error"
    if operation_error:
        _require(len(stages) < len(full) and record["operation_stage"] == full[len(stages)],
                 "operation_stage: does not follow completed stages")
    else:
        _require(stages == full and record["operation_stage"] == "predicates",
                 "stages: gate verdict requires all original stages")
    actual = _snapshot(operands["actual"], "operands.actual")
    witnesses["actual"] = _split_record(actual)
    expected: _Split | None = None
    if "constructor" in stages:
        expected = _snapshot(operands["expected"], "operands.expected")
        _require(operands["expected"]["type"] == operands["actual"]["type"],
                 "operands.expected: constructor native type differs from actual")
        scheduled = _word(record["scheduled"]["hex"], "scheduled")
        expected_oracle = _normalize(0, scheduled)
        _require(_equal(expected, expected_oracle) and expected.seconds.word == expected_oracle.seconds.word,
                 "operands.expected: differs from independently rounded scheduled constructor")
        witnesses["expected"] = _split_record(expected)
        witnesses["componentwise_native_equal"] = _equal(actual, expected)
        witnesses["mathematical_actual_minus_expected_s"] = str(actual.total - expected.total)
    else:
        _require(operands["expected"] is None, "operands.expected: unreached constructor has an operand")
    if kind == "native-start":
        _require(operands["difference"] is None and all(results[key] is None
                 for key in ("equal", "offset", "projected")), "native-start: synthesized original operations")
        _require(_scalar(predicates.get("native_history_empty"), "predicates.native_history_empty") is False,
                 "native-start: missing nonempty history witness")
        if "inequality" in stages:
            unequal = _scalar(results["not_equal"], "results.not_equal")
            _require(type(unequal) is bool and unequal == (not _equal(actual, expected)),
                     "results.not_equal: disagrees with pinned componentwise inequality")
            _require(predicates == {"native_history_empty": predicates["native_history_empty"],
                                    "native_start_differs": results["not_equal"]},
                     "predicates: native-start differs from original inequality")
            return not unequal
        _require(results["not_equal"] is None and set(predicates) == {"native_history_empty"},
                 "native-start: unreached inequality has a result")
        return None
    _require(results["not_equal"] is None, "results.not_equal: not an exact-receipt operation")
    values: dict[str, Any] = {}
    for stage, name in (("equality", "equal"), ("offset", "offset"), ("projection", "projected")):
        if stage in stages:
            values[name] = _scalar(results[name], f"results.{name}")
        else:
            _require(results[name] is None, f"results.{name}: unreached result")
    if "equality" in stages:
        witnesses["equal_is_literal_true"] = values["equal"] is True
        _require(type(values["equal"]) is bool and values["equal"] == _equal(actual, expected),
                 "results.equal: disagrees with pinned componentwise equality/type")
    if "subtraction" in stages:
        difference = _snapshot(operands["difference"], "operands.difference")
        _require(operands["difference"]["type"] == operands["actual"]["type"],
                 "operands.difference: native subtraction type differs from actual")
        oracle = _difference(actual, expected)
        witnesses["native_difference"] = _split_record(difference)
        witnesses["independent_native_difference"] = _split_record(oracle)
        witnesses["native_rounding_error_s"] = str(difference.total - (actual.total - expected.total))
        _require(difference.periods == oracle.periods and difference.seconds.word == oracle.seconds.word,
                 "operands.difference: differs from independently rounded native subtraction")
        if "offset" in stages:
            _require(type(values["offset"]) is float and isfinite(values["offset"])
                     and values["offset"].hex() == _projection(difference).word,
                     "results.offset: differs from native-difference float projection")
    else:
        _require(operands["difference"] is None, "operands.difference: unreached subtraction")
    if "projection" in stages:
        _require(type(values["projected"]) is float and isfinite(values["projected"])
                 and values["projected"].hex() == _projection(actual).word,
                 "results.projected: differs from original actual float projection")
    if "predicates" not in stages:
        _require(not predicates, "predicates: original gate was not reached")
        return None
    checks = (("equal_is_not_true", values["equal"] is not True),
              ("offset_is_not_zero", values["offset"] != 0.0),
              ("projected_not_float", type(values["projected"]) is not float),
              ("projected_word_differs", values["projected"].hex() != record["scheduled"]["hex"]))
    reached: dict[str, Any] = {}
    gate = True
    for name, outcome in checks:
        _require(_scalar(predicates.get(name), f"predicates.{name}") is outcome,
                 f"predicates.{name}: differs from original typed predicate")
        reached[name] = predicates[name]
        if outcome:
            gate = False
            witnesses["failed_predicate"] = name
            break
    _require(predicates == reached, "predicates: contains operations beyond original short circuit")
    return gate


def _partial_scalar(value: Any, field: str) -> bool:
    """Validate a lossy scalar snapshot; return whether arithmetic is available."""
    if type(value) is dict and value.get("status") == "unsupported":
        _map(value, field, {"type", "status"})
        _require(type(value["type"]) is str and bool(value["type"]), f"{field}: missing unsupported type")
        return False
    parsed = _scalar(value, field)
    return not (type(parsed) is float and not isfinite(parsed))


def _incomplete_receipt(record: dict[str, Any]) -> None:
    """Validate an honest partial observation without certifying lost operands."""
    capture = record["capture"]
    errors = capture["errors"]
    _require(type(errors) is list and bool(errors), "capture: incomplete status lacks a recorded error")
    for index, value in enumerate(errors):
        error = _map(value, f"capture.errors[{index}]", {"stage", "type", "message"})
        _require(type(error["stage"]) is str and bool(error["stage"]), "capture error: missing stage")
        _error({"type": error["type"], "message": error["message"]}, "capture error")
    operands = _map(record["operands"], "operands", {"actual", "expected", "difference"})
    unavailable = False
    for name, value in operands.items():
        if value is None:
            continue
        item = _map(value, f"operands.{name}")
        if item.get("status") == "exact":
            _snapshot(item, f"operands.{name}")
            continue
        unavailable = True
        _require(item.get("status") == "unavailable"
                 and set(item) in ({"type", "status", "error"}, {"type", "status", "error", "state"})
                 and type(item["type"]) is str and bool(item["type"]),
                 f"operands.{name}: malformed unavailable snapshot")
        _error(item["error"], f"operands.{name}.error")
        state = item.get("state")
        _require(state is None or type(state) is list, f"operands.{name}.state: invalid shape")
        if state is not None:
            for index, component in enumerate(state):
                field = f"operands.{name}.state[{index}]"
                _partial_scalar(component, field)
    results = _map(record["results"], "results", {"equal", "not_equal", "offset", "projected"})
    for name, value in results.items():
        if value is not None and not _partial_scalar(value, f"results.{name}"):
            unavailable = True
    for name, value in _map(record["predicates"], "predicates").items():
        if not _partial_scalar(value, f"predicates.{name}"):
            unavailable = True
    if operands["actual"] is None:
        _require(any(error["stage"] == "snapshot:actual" and error["type"] == "capture.missing"
                     for error in errors), "capture: missing actual lacks its capture error")
        empty = (record["kind"] == "native-start"
                 and record["predicates"].get("native_history_empty") is not None
                 and _scalar(record["predicates"]["native_history_empty"],
                             "predicates.native_history_empty") is True)
        if empty:
            _check_results(record, {})
            return
        _require(record["verdict"] == "operation-error" and record["stages"] == []
                 and record["operation_stage"] == ("constructor" if record["kind"] == "exact-receipt" else "history")
                 and operands["expected"] is None and operands["difference"] is None
                 and all(value is None for value in results.values()),
                 "capture: missing actual disagrees with original operation stage")
        if record["kind"] == "exact-receipt":
            _require(record["predicates"] == {}, "capture: constructor failure has reached predicates")
        else:
            _require(set(record["predicates"]) <= {"native_history_empty"},
                     "capture: missing history actual has reached inequality")
            if record["predicates"]:
                _require(_scalar(record["predicates"]["native_history_empty"],
                                 "predicates.native_history_empty") is False,
                         "capture: missing history actual has inconsistent empty predicate")
        return
    if not unavailable:
        # Publication failures can leave every operand present. Audit those
        # operands normally so an incomplete flag cannot hide numeric tampering.
        _check_results(record, {})
    else:
        full = (["constructor", "equality", "subtraction", "offset", "projection", "predicates"]
                if record["kind"] == "exact-receipt" else
                ["history", "constructor", "inequality", "predicates"])
        stages = record["stages"]
        _require(type(stages) is list and stages == full[:len(stages)],
                 "stages: incomplete capture is not an original-operation prefix")
        if record["verdict"] == "operation-error":
            _require(len(stages) < len(full) and record["operation_stage"] == full[len(stages)],
                     "operation_stage: incomplete capture disagrees with original failure")
        else:
            _require(stages == full and record["operation_stage"] == "predicates",
                     "stages: incomplete capture disagrees with completed original gate")


def audit_capture(record: Any, *, expected_scope: Mapping[str, Any] | None = None,
                  expected_identity: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Audit one scalar-only receipt without native imports or scientific work.

    Expected scope/identity must be supplied by an authenticated outer manifest
    to establish external custody. A valid artifact may document a refused gate
    or an operation error; it never converts that outcome into epoch acceptance.
    """
    report: dict[str, Any] = {
        "schema": "ariadna-native-epoch-audit-v1", "artifact_valid": False,
        "epoch_gate_passed": None, "first_error": None, "errors": [], "witnesses": {},
        "receipt_valid": False, "capture_complete": False, "exact_witness_valid": False,
        "classification": "invalid-receipt",
        "identity_bound": expected_identity is not None, "scope_bound": expected_scope is not None,
        "canonical_record_sha256": None,
    }
    try:
        _json_value(record, "record")
        item = _map(record, "record", {"schema", "identity", "clock", "ordinal", "scope", "kind",
                                       "scheduled", "stages", "operation_stage", "operands", "results",
                                       "predicates", "verdict", "original_error", "capture"})
        report["canonical_record_sha256"] = sha256(json.dumps(
            item, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
        _require(item["schema"] == _RECORD_SCHEMA, "schema: unsupported capture")
        identity = _map(item["identity"], "identity")
        _require(bool(identity), "identity: empty invocation identity")
        scope = _scope(item["scope"])
        if expected_identity is not None:
            _json_value(dict(expected_identity), "expected_identity")
            _require(_same_json(identity, dict(expected_identity)), "identity: differs from authenticated invocation")
        if expected_scope is not None:
            _json_value(dict(expected_scope), "expected_scope")
            _require(_same_json(scope, dict(expected_scope)), "scope: differs from authenticated boundary")
        _require(_same_json(item["clock"], _CLOCK), "clock: unqualified ABI/source/binary identity")
        _integer(item["ordinal"], "ordinal", minimum=0)
        _require(item["kind"] in ("exact-receipt", "native-start"), "kind: unsupported original check")
        scheduled = _scalar(item["scheduled"], "scheduled")
        _require(type(scheduled) is float and isfinite(scheduled)
                 and abs(Fraction(scheduled)) <= 2**42, "scheduled: outside qualified finite epoch domain")
        _require(item["verdict"] in ("passed", "refused", "operation-error"), "verdict: unsupported outcome")
        if scope["boundary"] != "unspecified":
            _require(scheduled.hex() == scope["metadata"][f"{scope['boundary']}_epoch_tdb_s_hex"],
                     "scope: scheduled word differs from declared arc boundary")
            if item["kind"] == "native-start":
                _require(scope["boundary"] == "start", "scope: native-start is not a start boundary")
        capture = _map(item["capture"], "capture", {"status", "errors"})
        _require(capture["status"] in ("complete", "incomplete"), "capture: invalid completion status")
        original_error = item["original_error"]
        if original_error is not None:
            report["first_error"] = _error(original_error, "original_error")
        if item["verdict"] == "passed":
            _require(original_error is None, "original_error: passing gate contains an original error")
        elif item["verdict"] == "refused":
            expected_message = ("actual native boundary differs from the scheduled constructor"
                                if item["kind"] == "exact-receipt" else
                                f"native {scope['arc']} start differs from the common constructor epoch")
            _require(original_error == {"type": "builtins.ValueError", "message": expected_message},
                     "original_error: differs from unchanged original refusal")
        else:
            _require(original_error is not None, "original_error: original operation error is absent")
        if capture["status"] == "incomplete":
            _incomplete_receipt(item)
            _require((item["verdict"] == "passed") == (original_error is None),
                     "original_error: disagrees with recorded original verdict")
            report.update(artifact_valid=True, receipt_valid=True, classification="capture-incomplete")
            if report["first_error"] is None:
                report["first_error"] = dict(capture["errors"][0])
            return report
        _require(capture["errors"] == [], "capture: complete status contains capture errors")
        _require(scope["boundary"] != "unspecified", "capture: complete status has an ambiguous boundary")
        _require(_map(item["operands"], "operands").get("actual") is not None,
                 "capture: complete status lacks an actual native operand")
        gate = _check_results(item, report["witnesses"])
        report["epoch_gate_passed"] = gate
        if item["verdict"] == "passed":
            _require(gate is True and original_error is None, "verdict: passed disagrees with original gate/error")
        elif item["verdict"] == "refused":
            _require(gate is not True and original_error is not None, "verdict: refused lacks original failure")
        else:
            _require(gate is None and original_error is not None, "verdict: operation error lacks original exception")
        report.update(artifact_valid=True, receipt_valid=True, capture_complete=True,
                      exact_witness_valid=gate is not None, classification=("operation-error"
                      if item["verdict"] == "operation-error" else "epoch-passed"
                      if gate is True else "epoch-refused"))
    except (CaptureAuditError, KeyError, TypeError, ValueError, OverflowError) as error:
        detail = {"type": "CaptureAuditError", "message": str(error)}
        report["errors"].append(detail)
        if report["first_error"] is None:
            report["first_error"] = detail
    return report
