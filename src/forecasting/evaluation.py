import numpy as np

def metrics(actual, prediction):
    y = np.asarray(actual, dtype=float); p = np.asarray(prediction, dtype=float)
    if y.ndim != 1 or p.shape != y.shape or not len(y) or not np.isfinite(y).all() or not np.isfinite(p).all():
        raise ValueError('Metrics require equally sized, nonempty finite arrays')
    err = p-y
    return {'n':len(y), 'mae':float(np.mean(np.abs(err))), 'rmse':float(np.sqrt(np.mean(err**2))), 'bias':float(np.mean(err))}

def improvement(value, baseline):
    return None if baseline == 0 else float(100*(baseline-value)/baseline)

def chronological_splits(origins, n, horizon=1):
    # Partition by target index; boundary-crossing origins are purged.
    targets = origins + horizon
    a, b = int(n*.70), int(n*.85)
    train = targets < a
    val = (origins >= a) & (targets < b)
    test = (origins >= b) & (targets < n)
    return train, val, test
