import hashlib
import json
from decimal import Decimal, ROUND_HALF_UP

from core.errors import DomainError

DEFAULT_PRECISION_MM = 0.1
MIN_PRECISION_MM = 0.0001
MAX_PRECISION_MM = 10.0
EXTENSION_MIN_MM = 0.0
EXTENSION_MAX_MM = 30.0


def valid_precision(value):
    if value is None:
        return None
    value = float(value)
    if not MIN_PRECISION_MM <= value <= MAX_PRECISION_MM:
        raise DomainError(422, "Instrument precision is out of range")
    return value


def round_reading(value, precision):
    """Round a gauge reading the way a decimal pull table does (half up)."""
    step = Decimal(str(precision))
    quotient = (Decimal(str(value)) / step).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return float(quotient * step)


def restored_range(reading, precision):
    """The true extension values that a rounded reading can stand for."""
    value = Decimal(str(reading))
    half = Decimal(str(precision)) / 2
    low = float(value - half)
    high = float(value + half)
    low = max(EXTENSION_MIN_MM, low)
    high = min(EXTENSION_MAX_MM, high)
    if high < low:
        high = low
    return low, high


def sample_digest(sample):
    if sample is None:
        return None
    canonical = json.dumps(sample, sort_keys=True, separators=(",", ":"), default=str, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def usable_sample(sample):
    if not sample or len(sample) < 36:
        return False
    return len({bool(row["slip"]) for row in sample}) >= 2
