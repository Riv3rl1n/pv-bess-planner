import pandas as pd

from .battery import dispatch_battery_for_self_consumption


def parse_timestep_to_hours(timestep: str) -> float:
    if timestep == "1h":
        return 1.0

    if timestep == "30min":
        return 0.5

    if timestep == "15min":
        return 0.25

    raise ValueError(f"Unsupported timestep: {timestep}")


def simulate_self_consumption_with_bill(
    load_profile: pd.DataFrame,
    pv_generation: pd.DataFrame,
    monthly_bill_template: pd.DataFrame,
    timestep_hours: float,
    battery_config: dict | None = None,
) -> dict:
    df = load_profile.rename(columns={"value": "load_kw"}).merge(
        pv_generation,
        on="timestamp",
        how="inner",
    )

    if df.empty:
        raise ValueError("Load profile and PV generation profile have no matching timestamps.")

    if battery_config is not None and battery_config.get("enabled", False):
        battery_system = battery_config["system"]

        df = dispatch_battery_for_self_consumption(
            df=df,
            battery_capacity_kwh=battery_config["capacity_kwh"],
            battery_power_kw=battery_config["power_kw"],
            charge_efficiency=battery_system.get("charge_efficiency", 0.95),
            discharge_efficiency=battery_system.get("discharge_efficiency", 0.95),
            min_soc=battery_system.get("min_soc", 0.10),
            max_soc=battery_system.get("max_soc", 0.95),
            initial_soc=battery_system.get("initial_soc", 0.50),
            timestep_hours=timestep_hours,
        )
    else:
        df["self_consumed_kw"] = df[["load_kw", "pv_generation_kw"]].min(axis=1)
        df["exported_kw"] = (df["pv_generation_kw"] - df["load_kw"]).clip(lower=0)
        df["residual_grid_import_kw"] = (df["load_kw"] - df["pv_generation_kw"]).clip(lower=0)
        df["battery_charge_kw"] = 0.0
        df["battery_discharge_kw"] = 0.0
        df["battery_soc_kwh"] = 0.0

    df["month_number"] = df["timestamp"].dt.month

    df["load_kwh"] = df["load_kw"] * timestep_hours
    df["pv_generation_kwh"] = df["pv_generation_kw"] * timestep_hours
    df["self_consumed_kwh"] = df["self_consumed_kw"] * timestep_hours
    df["exported_kwh"] = df["exported_kw"] * timestep_hours
    df["residual_grid_import_kwh"] = df["residual_grid_import_kw"] * timestep_hours
    df["battery_charge_kwh"] = df["battery_charge_kw"] * timestep_hours
    df["battery_discharge_kwh"] = df["battery_discharge_kw"] * timestep_hours

    monthly_simulation = (
        df.groupby("month_number")
        .agg(
            original_consumption_kwh=("load_kwh", "sum"),
            pv_generation_kwh=("pv_generation_kwh", "sum"),
            self_consumed_kwh=("self_consumed_kwh", "sum"),
            exported_kwh=("exported_kwh", "sum"),
            residual_grid_import_kwh=("residual_grid_import_kwh", "sum"),
            battery_charge_kwh=("battery_charge_kwh", "sum"),
            battery_discharge_kwh=("battery_discharge_kwh", "sum"),
            original_peak_kw=("load_kw", "max"),
            new_peak_kw=("residual_grid_import_kw", "max"),
        )
        .reset_index()
    )

    monthly = monthly_simulation.merge(
        monthly_bill_template,
        on="month_number",
        how="left",
    )

    if monthly["effective_consumption_price_eur_per_kwh"].isna().any():
        missing_months = monthly.loc[
            monthly["effective_consumption_price_eur_per_kwh"].isna(),
            "month_number",
        ].tolist()
        raise ValueError(f"Missing bill template rows for months: {missing_months}")

    monthly["baseline_consumption_cost_eur"] = monthly["consumption_related_cost_eur"]

    monthly["after_consumption_cost_eur"] = (
        monthly["residual_grid_import_kwh"]
        * monthly["effective_consumption_price_eur_per_kwh"]
    )

    monthly["consumption_cost_savings_eur"] = (
        monthly["baseline_consumption_cost_eur"]
        - monthly["after_consumption_cost_eur"]
    )

    monthly["baseline_demand_charge_eur"] = monthly["demand_charge_price_eur"]

    monthly["after_demand_charge_eur"] = (
        monthly["new_peak_kw"]
        * monthly["demand_unit_price_eur_per_kw_day"]
        * monthly["days"]
    )

    monthly["demand_charge_savings_eur"] = (
        monthly["baseline_demand_charge_eur"]
        - monthly["after_demand_charge_eur"]
    )

    monthly["total_savings_eur"] = (
        monthly["consumption_cost_savings_eur"]
        + monthly["demand_charge_savings_eur"]
    )

    annual_load_kwh = monthly["original_consumption_kwh"].sum()
    annual_pv_generation_kwh = monthly["pv_generation_kwh"].sum()
    annual_self_consumed_kwh = monthly["self_consumed_kwh"].sum()
    annual_exported_kwh = monthly["exported_kwh"].sum()
    annual_residual_grid_import_kwh = monthly["residual_grid_import_kwh"].sum()
    annual_battery_charge_kwh = monthly["battery_charge_kwh"].sum()
    annual_battery_discharge_kwh = monthly["battery_discharge_kwh"].sum()

    self_consumption_rate = (
        annual_self_consumed_kwh / annual_pv_generation_kwh
        if annual_pv_generation_kwh > 0
        else 0
    )

    self_sufficiency_rate = (
        annual_self_consumed_kwh / annual_load_kwh
        if annual_load_kwh > 0
        else 0
    )

    battery_capacity_kwh = 0
    if battery_config is not None and battery_config.get("enabled", False):
        battery_capacity_kwh = battery_config["capacity_kwh"]

    battery_cycles_per_year = (
        annual_battery_discharge_kwh / battery_capacity_kwh
        if battery_capacity_kwh > 0
        else 0
    )

    summary = {
        "annual_load_kwh": annual_load_kwh,
        "annual_pv_generation_kwh": annual_pv_generation_kwh,
        "annual_self_consumed_kwh": annual_self_consumed_kwh,
        "annual_exported_kwh": annual_exported_kwh,
        "annual_residual_grid_import_kwh": annual_residual_grid_import_kwh,
        "annual_battery_charge_kwh": annual_battery_charge_kwh,
        "annual_battery_discharge_kwh": annual_battery_discharge_kwh,
        "battery_cycles_per_year": battery_cycles_per_year,
        "self_consumption_rate": self_consumption_rate,
        "self_sufficiency_rate": self_sufficiency_rate,
        "annual_consumption_cost_savings_eur": monthly[
            "consumption_cost_savings_eur"
        ].sum(),
        "annual_demand_charge_savings_eur": monthly[
            "demand_charge_savings_eur"
        ].sum(),
        "annual_total_savings_eur": monthly["total_savings_eur"].sum(),
    }

    return {
        "timeseries": df,
        "monthly": monthly,
        "summary": summary,
    }