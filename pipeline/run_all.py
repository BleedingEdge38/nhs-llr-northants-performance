"""Run the whole pipeline in order. Later phases add transform, load, checks and publish."""

from __future__ import annotations

from pipeline import extract_ae, extract_rtt


def main() -> None:
    extract_ae.main()
    extract_rtt.main()
    # Phase 2: extract_diagnostics, extract_cancer, transform, load, checks, publish


if __name__ == "__main__":
    main()
