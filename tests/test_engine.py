import pytest
from app.engine.emissions import compute
from app.engine.cbam import cost_per_tonne


def test_hand_calculation():
    # 100 t coking coal x 28.2 GJ/t x 94.6 kg/GJ = 266.77 t; 10 MWh x 0.71 = 7.1 t; 100 t steel
    r = compute({"tonnes": 100, "coking_coal": 100, "electricity_mwh": 10})
    assert r["total"] == pytest.approx(266.772 + 7.1, rel=1e-3)
    assert r["see"] == pytest.approx(2.7387, rel=1e-3)


def test_cbam_cost_2034_full():
    assert cost_per_tonne(2.0, 2034, 80) == pytest.approx(160)
    assert cost_per_tonne(2.0, 2034, 80, carbon_paid=80) == 0
