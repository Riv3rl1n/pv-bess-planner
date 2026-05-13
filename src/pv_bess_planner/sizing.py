from .bill import simulate_self_consumption_with_bill
from .pv import calculate_pv_generation


def _build_range(min_value: float, max_value: float, step: float) -> list[float]:
    values = []
    value = min_value

    while value <= max_value:
        values.append(value)
        value += step

    return values


def size_cni_pv_bess(
    load_profile,
    pv_yield_profile,
    monthly_bill_template,
    pv_sizing: dict,
    battery_config: dict | None,
    timestep_hours: float,
    min_self_consumption_rate: float,
) -> dict:
    candidates = []

    pv_sizes = _build_range(
        pv_sizing["min_capacity_kwp"],
        pv_sizing["max_capacity_kwp"],
        pv_sizing["step_kwp"],
    )

    if battery_config is not None and battery_config.get("enabled", False):
        battery_sizing = battery_config["sizing"]

        battery_capacities = _build_range(
            battery_sizing["min_capacity_kwh"],
            battery_sizing["max_capacity_kwh"],
            battery_sizing["step_capacity_kwh"],
        )

        battery_powers = _build_range(
            battery_sizing["min_power_kw"],
            battery_sizing["max_power_kw"],
            battery_sizing["step_power_kw"],
        )
    else:
        battery_capacities = [0]
        battery_powers = [0]

    for pv_capacity in pv_sizes:
        pv_generation = calculate_pv_generation(
            pv_yield_profile=pv_yield_profile,
            capacity_kwp=pv_capacity,
        )

        for battery_capacity_kwh in battery_capacities:
            for battery_power_kw in battery_powers:
                if battery_capacity_kwh == 0 and battery_power_kw > 0:
                    continue

                if battery_capacity_kwh > 0 and battery_power_kw == 0:
                    continue

                scenario_battery_config = None

                if battery_config is not None and battery_config.get("enabled", False):
                    scenario_battery_config = {
                        **battery_config,
                        "capacity_kwh": battery_capacity_kwh,
                        "power_kw": battery_power_kw,
                    }

                simulation = simulate_self_consumption_with_bill(
                    load_profile=load_profile,
                    pv_generation=pv_generation,
                    monthly_bill_template=monthly_bill_template,
                    timestep_hours=timestep_hours,
                    battery_config=scenario_battery_config,
                )

                summary = simulation["summary"]

                candidate = {
                    "pv_capacity_kwp": pv_capacity,
                    "battery_capacity_kwh": battery_capacity_kwh,
                    "battery_power_kw": battery_power_kw,
                    **summary,
                    "meets_min_self_consumption_rate": (
                        summary["self_consumption_rate"] >= min_self_consumption_rate
                    ),
                }

                candidates.append(candidate)

    feasible_candidates = [
        candidate
        for candidate in candidates
        if candidate["meets_min_self_consumption_rate"]
    ]

    if feasible_candidates:
        best = max(
            feasible_candidates,
            key=lambda item: item["annual_total_savings_eur"],
        )
        selection_note = (
            "Selected the PV+BESS configuration with the highest total savings "
            "among candidates that meet the minimum self-consumption rate."
        )
    else:
        best = max(
            candidates,
            key=lambda item: item["self_consumption_rate"],
        )
        selection_note = (
            "No candidate met the minimum self-consumption rate. "
            "Selected the configuration with the highest self-consumption rate instead."
        )

    return {
        "recommended_pv_kwp": best["pv_capacity_kwp"],
        "recommended_battery_kwh": best["battery_capacity_kwh"],
        "recommended_battery_kw": best["battery_power_kw"],
        "objective": "max_total_savings_under_high_self_consumption",
        "min_self_consumption_rate": min_self_consumption_rate,
        "achieved_self_consumption_rate": best["self_consumption_rate"],
        "annual_total_savings_eur": best["annual_total_savings_eur"],
        "annual_consumption_cost_savings_eur": best[
            "annual_consumption_cost_savings_eur"
        ],
        "annual_demand_charge_savings_eur": best[
            "annual_demand_charge_savings_eur"
        ],
        "battery_cycles_per_year": best["battery_cycles_per_year"],
        "selection_note": selection_note,
        "summary": best,
        "candidates": candidates,
    }


def size_cni_pv(
    load_profile,
    pv_yield_profile,
    monthly_bill_template,
    min_capacity_kwp: float,
    max_capacity_kwp: float,
    step_kwp: float,
    timestep_hours: float,
    min_self_consumption_rate: float,
) -> dict:
    pv_sizing = {
        "min_capacity_kwp": min_capacity_kwp,
        "max_capacity_kwp": max_capacity_kwp,
        "step_kwp": step_kwp,
    }

    return size_cni_pv_bess(
        load_profile=load_profile,
        pv_yield_profile=pv_yield_profile,
        monthly_bill_template=monthly_bill_template,
        pv_sizing=pv_sizing,
        battery_config=None,
        timestep_hours=timestep_hours,
        min_self_consumption_rate=min_self_consumption_rate,
    )