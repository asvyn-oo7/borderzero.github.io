import json
from pathlib import Path

FACTORS = json.loads((Path(__file__).parent.parent / "data" / "factors.json").read_text())


def compute(d: dict, f: dict = FACTORS) -> dict:
    """Embedded emissions (tCO2e) and specific embedded emissions (tCO2e per tonne)."""
    fuel = {k: d.get(k, 0) * v["ncv"] * v["ef"] / 1000 for k, v in f["fuels"].items()}
    process = {k: d.get(k, 0) * c for k, c in f["process"].items()}
    electricity = d.get("electricity_mwh", 0) * f["grid_ef"]
    precursors = {k: d.get(k, 0) * c for k, c in f["precursors"].items()}
    direct = sum(fuel.values()) + sum(process.values())
    total = direct + electricity + sum(precursors.values())
    tonnes = d["tonnes"]
    return {
        "fuel": fuel, "process": process, "electricity": electricity, "precursors": precursors,
        "direct": direct, "direct_per_t": direct / tonnes,
        "mwh_per_t": d.get("electricity_mwh", 0) / tonnes,
        "total": total, "see": total / tonnes,
    }
