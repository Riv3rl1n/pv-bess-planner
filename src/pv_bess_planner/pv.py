import pandas as pd


def calculate_pv_generation(
    pv_yield_profile: pd.DataFrame,
    capacity_kwp: float,
) -> pd.DataFrame:
    df = pv_yield_profile.copy()
    df["pv_generation_kw"] = df["value"] * capacity_kwp
    return df[["timestamp", "pv_generation_kw"]]