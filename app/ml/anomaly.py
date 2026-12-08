from functools import lru_cache
import numpy as np
from sklearn.ensemble import IsolationForest
from ..engine.emissions import FACTORS


@lru_cache(maxsize=8)
def _model(route):
    """Isolation Forest trained on synthetic 'normal' batches for the route.
    Swap the synthetic rows for the plant's own history when available."""
    r = FACTORS["routes"][route]
    rng = np.random.default_rng(42)
    X = np.column_stack([rng.normal(*r["direct"], 400), rng.normal(*r["mwh"], 400)])
    return IsolationForest(contamination=0.03, random_state=42).fit(X)


def detect(route, res):
    r = FACTORS["routes"][route]
    flags = []
    for key, label, unit in (("direct_per_t", "Fuel and process emissions", "tCO2e/t"),
                             ("mwh_per_t", "Electricity use", "MWh/t")):
        ref = r["direct" if key == "direct_per_t" else "mwh"]
        z = (res[key] - ref[0]) / ref[1]
        if abs(z) >= 2:
            level = "high" if abs(z) >= 3 else "medium"
            word = "above" if z > 0 else "below"
            flags.append({"level": level, "title": f"{label} is {abs(z):.1f} standard deviations {word} typical {route}",
                          "detail": f"{res[key]:.2f} {unit} against about {ref[0]:.2f} {unit}. "
                                    + ("Check meter readings and batch quantities." if z > 0
                                       else "Unusually low: confirm all fuel and power inputs were entered.")})
    x = np.array([[res["direct_per_t"], res["mwh_per_t"]]])
    if _model(route).predict(x)[0] == -1 and not flags:
        flags.append({"level": "medium", "title": "Unusual combination of fuel and electricity use",
                      "detail": "Each figure looks normal alone, but the pair is rare for this route."})
    return flags
