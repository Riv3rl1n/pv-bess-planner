import pandas as pd
from pvlib.iotools import get_pvgis_hourly


def get_pv_yield_from_pvgis(
    latitude: float,
    longitude: float,
    year: int,
    tilt_deg: float,
    azimuth_deg: float,
    losses_percent: float,
    timezone: str,
    target_year: int,
    target_freq: str = "15min",
    peakpower_kwp: float = 1.0,
    pvtechchoice: str = "crystSi",
    mountingplace: str = "building",
    raddatabase: str | None = None,
) -> pd.DataFrame:
    data, _ = get_pvgis_hourly(
        latitude=latitude,
        longitude=longitude,
        start=year,
        end=year,
        raddatabase=raddatabase,
        components=False,
        surface_tilt=tilt_deg,
        surface_azimuth=azimuth_deg,
        pvcalculation=True,
        peakpower=peakpower_kwp,
        pvtechchoice=pvtechchoice,
        mountingplace=mountingplace,
        loss=losses_percent,
        outputformat="json",
    )

    df = data.copy().reset_index()

    timestamp_column = df.columns[0]
    df = df.rename(columns={timestamp_column: "timestamp"})

    if "P" not in df.columns:
        raise ValueError(
            "PVGIS response does not contain column 'P'. "
            f"Available columns: {list(df.columns)}"
        )

    df["timestamp"] = pd.to_datetime(df["timestamp"])

    if df["timestamp"].dt.tz is not None:
        df["timestamp"] = (
            df["timestamp"]
            .dt.tz_convert(timezone)
            .dt.tz_localize(None)
        )

    # PVGIS P is in W for the requested peakpower.
    # Since peakpower_kwp = 1, W / 1000 = kW per kWp.
    df["value"] = df["P"] / 1000 / peakpower_kwp

    df = df[["timestamp", "value"]]
    df = df.sort_values("timestamp").drop_duplicates("timestamp")

    # Convert hourly PVGIS data to 15min or other project timestep.
    df = (
        df.set_index("timestamp")
        .resample(target_freq)
        .interpolate(method="time")
        .reset_index()
    )

    # Align PVGIS historical year to the target load profile year.
    df["timestamp"] = df["timestamp"].apply(
        lambda ts: ts.replace(year=target_year)
    )

    df = df.sort_values("timestamp").drop_duplicates("timestamp")

    return df