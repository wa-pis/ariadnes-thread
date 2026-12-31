def _assert_diagonal_analytic_certificate(proposal: dict[str, Any]) -> None:
    """Check this exact fixture independently of optimizer arithmetic."""
    z = tuple(Fraction(float.fromhex(word)) for word in proposal["offset_hex"])
    assert len(z) == 7 and all(abs(value) <= 1 for value in z)
    # Throughout this box the manufactured Domain has durations10..30s,
    # strictly ordered epochs, elevation<=1degree and reserve>=1440kg.
    residual = tuple(Fraction(20 if j in (0, 3) else 0) + 10 * z[j]
                     for j in range(6))
    squared = tuple(sum((value * value for value in residual[k:k + 3]), Fraction())
                    for k in (0, 3))
    cap = Fraction(20.0 - 4096.0 * math.ulp(20.0))
    assert all(100 <= value <= cap * cap for value in squared)
    delta0, delta3 = z[0] + 1, z[3] + 1
    true_gap = ((delta0 + delta3) / 4
                + (delta0**2 + z[1]**2 + z[2]**2
                   + delta3**2 + z[4]**2 + z[5]**2) / 8)
    objective = sum(squared, Fraction()) / 800
    assert objective - Fraction(1, 4) == true_gap
    certificate = proposal["certificate"]
    gap = Fraction(*map(int, certificate["gap_fraction"]))
    # The analytic primal/dual optimum is1/4. Retain the existing1e-10
    # objective requirement and independently verify the claimed lower bound.
    assert 0 <= true_gap <= gap < Fraction(1, 10**10)
    assert certificate["feasible"] is certificate["passed"] is True
    assert certificate["primal_violation"] == 0.0
    assert certificate["objective"] == float(objective)
    assert certificate["lower_bound"] == float(objective - gap)
    # Each diagonal affine component uses one rounded product and one rounded
    # addition. Python3.12 hypot has error below one ulp. Neighbor squares
    # reconcile the reported norms without a point-to-optimum tolerance.
    rounded = tuple((20.0 if j in (0, 3) else 0.0) + 10.0 * float(z[j])
                    for j in range(6))
    for key in ("fine_norms", "coarse_norms"):
        norms = proposal[key]
        assert len(norms) == 2
        for block, norm in enumerate(norms):
            assert math.isfinite(norm) and norm > 0.0
            actual_squared = sum((Fraction(value)**2
                                  for value in rounded[3 * block:3 * block + 3]), Fraction())
            lower = Fraction(math.nextafter(norm, -math.inf))**2
            upper = Fraction(math.nextafter(norm, math.inf))**2
            assert lower <= actual_squared <= upper
