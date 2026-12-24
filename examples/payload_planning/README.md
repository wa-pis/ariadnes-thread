# Payload load planning experiment

Run from the repository root in the pinned space-nav environment.

```sh
conda run --no-capture-output -n space-nav python -m streamlit run examples/payload_planning/app.py --server.address=127.0.0.1 --server.headless=true --server.port=8535
conda run -n space-nav python -m pytest --offline -q tests/test_payload_planning.py
```

This standalone example explores the [M3.5 requirements](../../openspec/deferred/payload-load-planning/spec.md)
while M3 remains active. All inputs in [reference.json](reference.json) are
synthetic. The volume is the remaining rectangular bay after reserving the
probe and its fixed equipment. No native solver or flight scenario is touched.

## Try it

With a 100 kg allowance and 50 kg minimum reserve, maximize instrument score
to select C (35 kg spectrometer, 15 kg module, 50 kg fluid). Maximize probe
reserve to select A (80 kg fluid, 5 kg margin). Require the camera for B
(70 kg fluid). For B, set transfer mode, enable the connection and request
60 kg. With zero losses and use, 10 kg remains in the carrier module.

The JSON editor accepts named items, mass including mounts, dimensions, score,
and allowed lower corners in the local bay frame (+X length, +Y width, +Z
height, origin at the minimum corner). Optional orientations_m lists permitted
permutations of size_m. The original orientation is always allowed.
clearance_m is the minimum pairwise gap along at least one axis. offset_limit_m
bounds the combined extra load's centroid relative to bay center along each
axis at launch, assuming uniform boxes. All units are SI. Absolute boundary
tolerance is 1e-9 in the corresponding unit.

## Search and reporting

Use search(data, objective, limit) from examples.payload_planning.planner.
The objectives are reserve, science and volume. Search visits manifests by name
and returns the first valid combination of approved mounts for each. Optional
subset generation replaces manifests with all subsets of up to 12 instruments,
each with the same mandatory external tank. The UI examines up to 10,000
manifests. Each permits at most 100,000 combinations of mounts and orientations.
A fill_kg value of "max" uses the smaller of the remaining mass budget and
capacity times density. Explicit fills allow comparing partial loads. The
search does not vary fill continuously to satisfy balance. The Pareto set
compares usable probe reserve and instrument score. The JSON download includes
the effective inputs, evaluated plans and rejected alternatives.

The event represents one snapshot. Separate leaves the tank on the carrier,
attached carries the tank without activation, activated enables its contents,
and transfer delivers transfer_kg net of separately declared loss_kg. Consumption
is charged to accessible fluid. Carrier propulsion never draws from this cargo.

This prototype covers one material at a fixed density, one external tank,
rigid cuboids and supplied constraints. Internal tanks, arbitrary nesting,
dynamic balance, material thermodynamics, vehicle loads, trajectory comparison
and flight qualification remain outside this example. An accepted M3.5 change
and independent verification are still required.
