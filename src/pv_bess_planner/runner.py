from pathlib import Path

from .bill import parse_timestep_to_hours
from .config import load_config
from .data import load_monthly_bill_template, load_timeseries
from .pv_yield import get_pv_yield_from_pvgis
from .sizing import size_cni_pv_bess


def run_scenario(config_path: str | Path) -> dict:
    config_path = Path(config_path).resolve()
    project_root = config_path.parent.parent

    config = load_config(config_path)

    def resolve_project_path(file_path: str | Path) -> Path:
        file_path = Path(file_path)
        if file_path.is_absolute():
            return file_path
        return project_root / file_path

    project = config["project"]

    analysis_mode = project["analysis_mode"]
    use_case = project["use_case"]
    technology = project["technology"]

    site = config.get("site")
    if site is None:
        raise ValueError("Missing site section in config.")

    required_site_fields = {"country", "latitude", "longitude", "timezone"}
    missing_site_fields = required_site_fields - set(site.keys())

    if missing_site_fields:
        raise ValueError(f"Missing site fields: {missing_site_fields}")

    if analysis_mode != "sizing":
        raise NotImplementedError("Only sizing mode is supported in this MVP.")

    if use_case != "cni_self_consumption":
        raise NotImplementedError(
            "Only cni_self_consumption use case is supported in this MVP."
        )

    if technology not in {"pv", "pv_bess"}:
        raise NotImplementedError(
            "Only pv and pv_bess sizing are supported in this MVP."
        )

    timestep_hours = parse_timestep_to_hours(project["timestep"])

    load_config_section = config["load"]
    bill_config_section = config["bill"]
    pv_config = config["pv"]

    load_profile = load_timeseries(
        file_path=resolve_project_path(load_config_section["file_path"]),
        timestamp_column=load_config_section["timestamp_column"],
        value_column=load_config_section["value_column"],
    )

    monthly_bill_template = load_monthly_bill_template(
        file_path=resolve_project_path(bill_config_section["file_path"])
    )

    pv_yield_source = pv_config.get("yield_source", "csv")

    if pv_yield_source == "csv":
        pv_generation_profile_config = pv_config["generation_profile"]

        pv_yield_profile = load_timeseries(
            file_path=resolve_project_path(
                pv_generation_profile_config["file_path"]
            ),
            timestamp_column=pv_generation_profile_config["timestamp_column"],
            value_column=pv_generation_profile_config["value_column"],
        )

    elif pv_yield_source == "pvgis":
        pv_system = pv_config["system"]
        pvgis_config = pv_config.get("pvgis", {})

        target_year = load_profile["timestamp"].dt.year.min()

        pv_yield_profile = get_pv_yield_from_pvgis(
            latitude=site["latitude"],
            longitude=site["longitude"],
            year=pvgis_config.get("year", 2023),
            tilt_deg=pv_system.get("tilt_deg", 15),
            azimuth_deg=pv_system.get("azimuth_deg", 180),
            losses_percent=pv_system.get("losses_percent", 14),
            timezone=site["timezone"],
            target_year=target_year,
            target_freq=project["timestep"],
            peakpower_kwp=pvgis_config.get("peakpower_kwp", 1),
            pvtechchoice=pvgis_config.get("pvtechchoice", "crystSi"),
            mountingplace=pvgis_config.get("mountingplace", "building"),
            raddatabase=pvgis_config.get("raddatabase"),
        )

    else:
        raise ValueError(f"Unsupported PV yield source: {pv_yield_source}")

    pv_sizing = pv_config["sizing"]
    sizing_objective = config["sizing_objective"]

    if sizing_objective["metric"] != "max_total_savings_under_high_self_consumption":
        raise NotImplementedError(
            "Only max_total_savings_under_high_self_consumption objective is supported."
        )

    battery_config = config.get("battery")

    if technology == "pv":
        battery_config = None

    if technology == "pv_bess" and battery_config is None:
        raise ValueError("technology is pv_bess, but battery section is missing in config.")

    result = size_cni_pv_bess(
        load_profile=load_profile,
        pv_yield_profile=pv_yield_profile,
        monthly_bill_template=monthly_bill_template,
        pv_sizing=pv_sizing,
        battery_config=battery_config,
        timestep_hours=timestep_hours,
        min_self_consumption_rate=sizing_objective["min_self_consumption_rate"],
    )

    return result