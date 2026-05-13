from pathlib import Path

from pv_bess_planner import run_scenario


def format_number(value, decimals=0):
    return f"{float(value):,.{decimals}f}"


def format_percent(value, decimals=1):
    return f"{float(value) * 100:.{decimals}f}%"


def format_eur(value, decimals=0):
    return f"€{float(value):,.{decimals}f}"


def main() -> None:
    project_root = Path(__file__).resolve().parent
    config_path = project_root / "configs" / "cni_pv_sizing.yaml"

    result = run_scenario(config_path)
    summary = result["summary"]

    print("\nRecommended System")
    print("-" * 50)
    print(f"PV capacity:       {format_number(result['recommended_pv_kwp'])} kWp")
    print(f"Battery capacity:  {format_number(result['recommended_battery_kwh'])} kWh")
    print(f"Battery power:     {format_number(result['recommended_battery_kw'])} kW")

    print("\nEnergy Performance")
    print("-" * 50)
    print(f"Annual load:              {format_number(summary['annual_load_kwh'])} kWh")
    print(f"Annual PV generation:     {format_number(summary['annual_pv_generation_kwh'])} kWh")
    print(f"Self-consumed PV:         {format_number(summary['annual_self_consumed_kwh'])} kWh")
    print(f"Exported PV:              {format_number(summary['annual_exported_kwh'])} kWh")
    print(f"Grid import after system: {format_number(summary['annual_residual_grid_import_kwh'])} kWh")

    print("\nBattery Operation")
    print("-" * 50)
    print(f"Battery charged:      {format_number(summary['annual_battery_charge_kwh'])} kWh")
    print(f"Battery discharged:   {format_number(summary['annual_battery_discharge_kwh'])} kWh")
    print(f"Battery cycles/year:  {format_number(summary['battery_cycles_per_year'], 1)}")

    print("\nKey Ratios")
    print("-" * 50)
    print(f"Self-consumption rate:  {format_percent(summary['self_consumption_rate'])}")
    print(f"Self-sufficiency rate:  {format_percent(summary['self_sufficiency_rate'])}")

    print("\nSavings")
    print("-" * 50)
    print(f"Consumption cost savings: {format_eur(summary['annual_consumption_cost_savings_eur'])}")
    print(f"Demand charge savings:    {format_eur(summary['annual_demand_charge_savings_eur'])}")
    print(f"Total annual savings:     {format_eur(summary['annual_total_savings_eur'])}")


if __name__ == "__main__":
    main()