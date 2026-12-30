"""Run the saved-only ADR0416 diagnostic in a cold Python process."""

from .entry import main


if __name__ == "__main__":
    raise SystemExit(main())
