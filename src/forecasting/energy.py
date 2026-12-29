"""Hypothetical energy scenarios; no meter integration without measurement semantics."""
import math

def scenario(reduction_kw, duration_hours):
    if not math.isfinite(reduction_kw) or not math.isfinite(duration_hours) or reduction_kw<0 or duration_hours<0: raise ValueError('Scenario inputs must be finite and non-negative')
    return {'hypothetical_kwh':reduction_kw*duration_hours,'label':'Hypothetical scenario; not an observed or guaranteed saving'}
