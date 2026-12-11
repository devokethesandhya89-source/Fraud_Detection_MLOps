import numpy as np
import pandas as pd


def population_stability_index(reference, current, bins: int = 10) -> float:
    reference = np.asarray(reference, dtype=float)
    current = np.asarray(current, dtype=float)
    if reference.size == 0 or current.size == 0:
        raise ValueError("Reference and current samples must not be empty.")
    edges = np.unique(np.quantile(reference, np.linspace(0, 1, bins + 1)))
    if len(edges) < 2:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    ref_counts = np.histogram(reference, bins=edges)[0].astype(float)
    cur_counts = np.histogram(current, bins=edges)[0].astype(float)
    ref_dist = np.clip(ref_counts / ref_counts.sum(), 1e-6, None)
    cur_dist = np.clip(cur_counts / cur_counts.sum(), 1e-6, None)
    return float(np.sum((cur_dist - ref_dist) * np.log(cur_dist / ref_dist)))


def compare_numeric_features(
    reference: pd.DataFrame,
    current: pd.DataFrame,
    watch_threshold: float = 0.1,
    drift_threshold: float = 0.2,
) -> dict:
    results = {}
    for feature in ("amount", "step"):
        if feature not in reference or feature not in current:
            continue
        score = population_stability_index(
            reference[feature].dropna(), current[feature].dropna()
        )
        results[feature] = {
            "psi": score,
            "status": (
                "drift"
                if score >= drift_threshold
                else "watch"
                if score >= watch_threshold
                else "stable"
            ),
        }
    return results