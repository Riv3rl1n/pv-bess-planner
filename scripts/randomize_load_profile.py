from pathlib import Path

import pandas as pd
import numpy as np


def randomize_load_profile(
    input_path: str,
    output_path: str,
    load_column: str = "load_kw",
    min_factor: float = 0.85,
    max_factor: float = 1.15,
    random_seed: int = 42,
) -> None:
    input_path = Path(input_path)
    output_path = Path(output_path)

    df = pd.read_csv(input_path)

    if load_column not in df.columns:
        raise ValueError(f"Column '{load_column}' not found in {input_path}")

    rng = np.random.default_rng(random_seed)

    random_factors = rng.uniform(
        low=min_factor,
        high=max_factor,
        size=len(df),
    )

    df[load_column] = df[load_column] * random_factors

    # Avoid unrealistic negative values, just in case
    df[load_column] = df[load_column].clip(lower=0)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"Saved randomized load profile to: {output_path}")
    print(f"Rows: {len(df):,}")
    print(f"Random factor range: {min_factor} to {max_factor}")


if __name__ == "__main__":
    randomize_load_profile(
        input_path="data/load_profile_example_2025.csv",
        output_path="data/load_profile_example_2025.csv",
        load_column="load_kw",
        min_factor=0.85,
        max_factor=1.15,
        random_seed=42,
    )