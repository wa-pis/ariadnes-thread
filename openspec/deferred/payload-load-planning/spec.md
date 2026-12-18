# Payload load planning — M3.5 business requirements

Draft requested on 2026-12-15. Assigned on 2026-12-18 to
[M3.5](../../ROADMAP.md#m35-payload-load-planning), after M3 archival and
before M4. The requirements remain in the deferred area until M3 is archived.
Implementation requires a separate OpenSpec proposal, specification, design
and tasks with verification criteria.

## Purpose

Help a mission planner decide which instruments, containers and supplies to
carry in a limited payload bay. Show what fits, what the probe can actually use
at each phase, and what must change to carry another item. A carrier may carry
propellant for a probe without being able to consume it.

## Reference case

All values below are synthetic acceptance data. After allocating the probe and
its fixed equipment, the carrier has 100 kg of payload allowance left. A
separate module has a 15 kg tare including its mount, 0.100 m³ usable internal
capacity and a fixed 0.120 m³ external envelope. The example fluid has a
constant density of 800 kg/m³ throughout this example. The module
and either instrument package fit in separate approved positions unless a
scenario changes those constraints. The example assumes a compatible,
lossless handover to the probe with sufficient receiving capacity.

| Alternative | Fluid volume (m³) | Fluid (kg) | Tare (kg) | Instruments (kg) | Added load (kg) | Margin (kg) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 0.1000 | 80 | 15 | 0 | 95 | 5 |
| B | 0.0875 | 70 | 15 | 15 | 100 | 0 |
| C | 0.0625 | 50 | 15 | 35 | 100 | 0 |

## Requirements

### Requirement: Count nested loads once
The planner SHALL identify the carrier, bay, probe, containers and contents,
their physical parent at each phase, and each resource's intended consumer.
It SHALL count each mass once, including tare and mounts. Only an item's
outer envelope occupies space in its parent. Filling an existing tank SHALL
use its internal capacity without allocating the tank again.

#### Scenario: Load a separate module
- **WHEN** the planner adds the full module in A beside the probe
- **THEN** the bay gains one 0.120 m³ envelope and 95 kg of load, the mass margin is 5 kg and the carrier gains 0 kg of usable propellant

#### Scenario: Use a tank already inside the probe
- **WHEN** an empty tank and mount are already included in the probe mass and envelope and 70 kg of fluid fits inside the tank
- **THEN** the carrier load increases by 70 kg and the probe occupies zero additional bay volume

### Requirement: Reconcile material properties and capacity
The planner SHALL use explicit units and storage conditions, report mass in kg,
volume in m³ and density in kg/m³, and reconcile mass = density × volume for
the declared state. It SHALL identify missing, nonpositive or inconsistent
density, invalid quantities and capacity violations before ranking a plan.

#### Scenario: Reduce the fill without shrinking the module
- **WHEN** the planner reduces the fluid load from 80 kg to 70 kg
- **THEN** occupied internal volume falls to 0.0875 m³, free internal capacity is 0.0125 m³ and external occupancy stays at 0.120 m³

#### Scenario: Reject an inconsistent or oversized fill
- **WHEN** a request specifies 81 kg in 0.100 m³ at 800 kg/m³
- **THEN** the planner reports an 80 kg capacity and a 1 kg excess and excludes this fill from feasible plans

### Requirement: Verify physical placement
The planner SHALL check the declared usable 3D envelope, allowed orientations,
clearances, mounts, non-overlap, material compatibility and center-of-mass
limits for each required configuration. It SHALL show each placement in the
declared local frame with origin, axes and distances in metres. A missing
required check SHALL leave feasibility unverified.

#### Scenario: Sufficient total volume but no valid placement
- **WHEN** a rigid 1.2 × 0.5 × 0.2 m module must lie along a 1.0 m bay axis in a 1.0 × 0.6 × 0.3 m bay
- **THEN** the planner reports a 0.2 m overrun and rejects the placement despite 0.180 m³ of bay volume for 0.120 m³ of cargo

#### Scenario: A placement violates a declared balance limit
- **WHEN** the combined center of mass is at local x = 0.06 m with allowed |x| ≤ 0.05 m
- **THEN** the planner reports the affected phase and a 0.01 m violation and excludes the placement

### Requirement: Track usable resources by mission phase
The planner SHALL distinguish carried, reserved, transferred, consumed and
lost quantities. Separation alone SHALL NOT make disconnected cargo usable.
A transfer requires an explicit event, compatible connection, sufficient
source inventory and receiving capacity. Inventory changes SHALL conserve
mass across the declared system, including any recorded losses or outflows.

#### Scenario: Transfer a probe reserve once
- **WHEN** B carries 70 kg for the probe, 60 kg is handed over without loss and the module stays with the carrier
- **THEN** the module retains 10 kg of fluid and 15 kg of hardware, the probe gains 60 kg, the carrier gains no usable propellant and total mass is unchanged

#### Scenario: Separation without handover
- **WHEN** the module in B stays on the carrier and the probe separates without a connection or transfer
- **THEN** the probe gains 0 kg from the module, 70 kg remains on the carrier and the planner reports the unmet delivery

#### Scenario: The probe takes the module with it
- **WHEN** the module in B separates with the probe and its supply becomes available only at a declared activation event
- **THEN** 85 kg travels with the probe in addition to its original mass, the module contributes 0 kg of usable fluid before activation and 70 kg afterwards, and activation adds no mass

### Requirement: Compare plans against mission priorities
The planner SHALL preserve mandatory items and minimum reserves before ranking
alternatives. It SHALL support explicit objectives for occupied volume, delivered
resource mass and instrument priority, and show non-dominated trade-offs.
Autonomy, scientific value and cost require explicit mission models or scores.
The report SHALL identify selected and omitted items, placements, margins,
binding constraints and the effect of adding a requested item.

#### Scenario: Combine compatible items to use the available volume
- **WHEN** the only feasible choices for a 0.160 m³ bay are one 0.120 m³ item or two items of 0.075 m³ and 0.065 m³ together, with equal mission priority
- **THEN** maximizing occupied volume selects the pair, reports 0.140 m³ occupied and 0.020 m³ free, and shows 87.5% utilization

#### Scenario: Trade reserve for instruments
- **WHEN** a planner requires the 15 kg package and maximizes delivered fluid from the reference module
- **THEN** B delivers 70 kg and uses 100 kg, and the report explains that retaining 80 kg would exceed the allowance by 10 kg

#### Scenario: Change the mission objective
- **WHEN** A, B and C are compared for maximum delivered fluid, then for highest instrument score with a 50 kg reserve and explicit scores A = 0, B = 2, C = 5
- **THEN** A wins the first comparison and C wins the second, with all three trade-offs visible

#### Scenario: Preserve conflicting mandatory constraints
- **WHEN** both the 35 kg package and at least 60 kg of fluid in the separate module are mandatory
- **THEN** the minimum load is 110 kg and the planner reports a 10 kg shortfall without dropping the package or reducing the reserve

### Requirement: Report the limits of the planning result
The planner SHALL record the inputs, assumptions, objective, search scope and
completion status. Equal normalized inputs and fixed search settings SHALL
give reproducible rankings. A bounded search SHALL distinguish the best plan
found from a proven optimum and incomplete coverage from infeasibility.

#### Scenario: Search stops early
- **WHEN** only B and C have been checked for maximum delivered fluid from the three alternatives
- **THEN** B is reported as the best of two examined plans, one remains unchecked and no global optimum is claimed

## Scope and decisions before implementation

This is ground-based planning. The draft leaves the current
[mission scenario](../../specs/mission-scenario/spec.md), trajectory inputs,
scientific gates and runtime unchanged. It confers no flight qualification.

Before promotion, select the supported shapes and material states, sources of
physical limits, transfer and loss model, objective and tie rules, numerical
tolerances, search budget and independent acceptance fixtures. Decide how to
review placements in 3D and how a selected phase inventory can inform a new
trajectory scenario without changing an existing result.
