"""Fail-closed admission for clock-time forecasting."""
from .audit import RAW
from .data import fingerprint

STATUS = ('VERIFIED_TIME_SERIES', 'SOURCE_VERIFIED_CONTENT_UNCONFIRMED', 'PROVISIONAL_SEQUENCE', 'MEASUREMENT_UNCERTAIN', 'INSUFFICIENT_DATA', 'INVALID_DATA')

def verify_local_fingerprint(path, expected):
    if not isinstance(expected, str) or len(expected)!=64 or fingerprint(path)!=expected:
        raise ValueError('Local file fingerprint mismatch or missing expected SHA-256')
    return True

def validate_mapping(building, filename):
    if building not in RAW or RAW[building] != filename:
        raise ValueError('Building-to-meter mapping mismatch')
    return True

def admit_clock_time(evidence):
    """Fail closed: independently authenticated bytes and documented semantics required."""
    required=('publisher_authenticated_content','documented_meter_mapping','unix_seconds','timezone_known','watts','ordered_unique_timestamps','sufficient_observations','measurement_quality_acceptable')
    return all(evidence.get(key) is True for key in required)
