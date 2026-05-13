# PV BESS Planner

A config-driven Python toolkit for sizing commercial & industrial PV and battery energy storage systems.

## Current MVP

This project currently supports C&I self-consumption sizing for PV+BESS systems.

The model uses:

- Site location
- 15-minute load profile
- Monthly electricity bill template
- PV yield generated from PVGIS
- PV and BESS sizing ranges
- Rule-based battery dispatch for maximizing self-consumption

## Current Scope

Included:

- PV+BESS sizing
- PVGIS-based PV yield generation
- Battery dispatch for self-consumption
- Grid import reduction
- Consumption-related electricity cost savings
- Demand charge savings
- Self-consumption rate
- Self-sufficiency rate

Not included yet:

- CAPEX
- OPEX
- IRR
- NPV
- Payback
- Tax
- Financing
- Market arbitrage
- Full investment analysis

## Example Usage

```python
from pv_bess_planner import run_scenario

result = run_scenario("configs/cni_pv_sizing.yaml")

print(result["recommended_pv_kwp"])
print(result["recommended_battery_kwh"])
print(result["annual_total_savings_eur"])