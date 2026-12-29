"""Data quality gate."""


class QualityGateError(Exception):
    """Too many rows were rejected."""


def check_quarantine_rate(total: int, quarantined: int, max_rate: float) -> float:
    """Return the share of rejected rows, or raise when it is above max_rate.

    A few bad rows are normal. A sudden jump usually means the source format
    changed, and then stopping is safer than publishing half of the data.
    """
    rate = quarantined / total if total else 0.0
    if rate > max_rate:
        raise QualityGateError(
            f"{quarantined} of {total} rows were rejected ({rate:.1%}, limit {max_rate:.1%})"
        )
    return rate
