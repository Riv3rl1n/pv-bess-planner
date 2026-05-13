import pandas as pd


def dispatch_battery_for_self_consumption(
    df: pd.DataFrame,
    battery_capacity_kwh: float,
    battery_power_kw: float,
    charge_efficiency: float,
    discharge_efficiency: float,
    min_soc: float,
    max_soc: float,
    initial_soc: float,
    timestep_hours: float,
) -> pd.DataFrame:
    result = df.copy()

    usable_min_soc_kwh = battery_capacity_kwh * min_soc
    usable_max_soc_kwh = battery_capacity_kwh * max_soc
    soc_kwh = battery_capacity_kwh * initial_soc

    battery_charge_kw_list = []
    battery_discharge_kw_list = []
    soc_kwh_list = []
    residual_grid_import_kw_list = []
    exported_kw_list = []

    for _, row in result.iterrows():
        load_kw = row["load_kw"]
        pv_generation_kw = row["pv_generation_kw"]

        direct_self_consumption_kw = min(load_kw, pv_generation_kw)
        surplus_pv_kw = max(pv_generation_kw - load_kw, 0)
        remaining_load_kw = max(load_kw - pv_generation_kw, 0)

        battery_charge_kw = 0.0
        battery_discharge_kw = 0.0

        # Charge battery from surplus PV only
        if surplus_pv_kw > 0 and battery_capacity_kwh > 0 and battery_power_kw > 0:
            available_storage_kwh = max(usable_max_soc_kwh - soc_kwh, 0)
            max_charge_energy_from_pv_kwh = min(
                surplus_pv_kw * timestep_hours,
                battery_power_kw * timestep_hours,
                available_storage_kwh / charge_efficiency if charge_efficiency > 0 else 0,
            )

            battery_charge_kw = max_charge_energy_from_pv_kwh / timestep_hours
            soc_kwh += max_charge_energy_from_pv_kwh * charge_efficiency

        # Discharge battery to serve remaining load
        if remaining_load_kw > 0 and battery_capacity_kwh > 0 and battery_power_kw > 0:
            available_discharge_kwh = max(soc_kwh - usable_min_soc_kwh, 0)
            max_discharge_energy_to_load_kwh = min(
                remaining_load_kw * timestep_hours,
                battery_power_kw * timestep_hours,
                available_discharge_kwh * discharge_efficiency,
            )

            battery_discharge_kw = max_discharge_energy_to_load_kwh / timestep_hours
            soc_kwh -= max_discharge_energy_to_load_kwh / discharge_efficiency

        residual_grid_import_kw = max(remaining_load_kw - battery_discharge_kw, 0)
        exported_kw = max(surplus_pv_kw - battery_charge_kw, 0)

        battery_charge_kw_list.append(battery_charge_kw)
        battery_discharge_kw_list.append(battery_discharge_kw)
        soc_kwh_list.append(soc_kwh)
        residual_grid_import_kw_list.append(residual_grid_import_kw)
        exported_kw_list.append(exported_kw)

    result["direct_self_consumption_kw"] = result[["load_kw", "pv_generation_kw"]].min(axis=1)
    result["battery_charge_kw"] = battery_charge_kw_list
    result["battery_discharge_kw"] = battery_discharge_kw_list
    result["battery_soc_kwh"] = soc_kwh_list
    result["residual_grid_import_kw"] = residual_grid_import_kw_list
    result["exported_kw"] = exported_kw_list

    result["self_consumed_kw"] = (
        result["direct_self_consumption_kw"] + result["battery_discharge_kw"]
    )

    return result