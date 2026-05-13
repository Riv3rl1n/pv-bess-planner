from pathlib import Path

import pandas as pd


def load_timeseries(
    file_path: str | Path,
    timestamp_column: str,
    value_column: str,
) -> pd.DataFrame:
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    df = pd.read_csv(file_path)

    required_columns = {timestamp_column, value_column}
    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(f"Missing columns in {file_path}: {missing_columns}")

    df = df[[timestamp_column, value_column]].copy()
    df[timestamp_column] = pd.to_datetime(df[timestamp_column])
    df = df.rename(
        columns={
            timestamp_column: "timestamp",
            value_column: "value",
        }
    )

    df = df.sort_values("timestamp").reset_index(drop=True)

    return df


def load_monthly_bill_template(file_path: str | Path) -> pd.DataFrame:
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"Monthly bill template not found: {file_path}")

    df = pd.read_csv(file_path)

    required_columns = {
        "month",
        "days",
        "consumption_related_cost_eur",
        "electricity_consumption_kwh",
        "demand_charge_kw",
        "demand_unit_price_eur_per_kw_day",
        "demand_charge_price_eur",
    }

    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(f"Missing columns in monthly bill template: {missing_columns}")

    df = df.copy()

    month_map = {
        "Jan.": 1,
        "Jan": 1,
        "Feb.": 2,
        "Feb": 2,
        "Mar.": 3,
        "Mar": 3,
        "Apr.": 4,
        "Apr": 4,
        "May": 5,
        "Jun.": 6,
        "Jun": 6,
        "Jul.": 7,
        "Jul": 7,
        "Aug.": 8,
        "Aug": 8,
        "Sep.": 9,
        "Sep": 9,
        "Oct.": 10,
        "Oct": 10,
        "Nov.": 11,
        "Nov": 11,
        "Dec.": 12,
        "Dec": 12,
    }

    df["month_number"] = df["month"].map(month_map)

    if df["month_number"].isna().any():
        invalid_months = df.loc[df["month_number"].isna(), "month"].tolist()
        raise ValueError(f"Invalid month values in bill template: {invalid_months}")

    numeric_columns = [
        "days",
        "consumption_related_cost_eur",
        "electricity_consumption_kwh",
        "demand_charge_kw",
        "demand_unit_price_eur_per_kw_day",
        "demand_charge_price_eur",
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="raise")

    df["effective_consumption_price_eur_per_kwh"] = (
        df["consumption_related_cost_eur"] / df["electricity_consumption_kwh"]
    )

    return df