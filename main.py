import argparse
from pathlib import Path

import pandas as pd


def load_ispindel_batch(csv_path: str | Path) -> pd.DataFrame:
    """Load iSpindel batch readings from a CSV file.

    Parameters
    ----------
    csv_path : str or pathlib.Path
        Path to the Brewfather readings CSV file.

    Returns
    -------
    pandas.DataFrame
        Readings indexed by ``timepoint`` in ascending order, with UTC
        timestamps and explicit numeric and string types. The redundant
        ``time`` column is omitted.
    """
    readings = pd.read_csv(
        csv_path,
        dtype={
            "rssi": "Int64",
            "time": "Int64",
            "angle": "float64",
            "battery": "float64",
            "temp": "float64",
            "interval": "Int64",
            "id": "string",
            "type": "string",
            "sg": "float64",
            "__acc_reading_doc_id": "string",
            "__acc_reading_data_id": "string",
        },
    )
    readings["timepoint"] = pd.to_datetime(readings["timepoint"], utc=True)
    return readings.drop(columns="time").set_index("timepoint").sort_index(kind="stable")


def add_reading_gaps(readings: pd.DataFrame) -> pd.DataFrame:
    """Calculate elapsed time and flag gaps longer than 1.5 times the median of the previous 10 readings.

    Parameters
    ----------
    readings : pandas.DataFrame
        Readings in chronological order, indexed by timepoint.

    Returns
    -------
    pandas.DataFrame
        Readings with ``time_delta`` in whole seconds (rounded to the nearest
        second) and a nullable ``non_standard_gap`` column.
        Each gap is compared with the median of up to 10 previous positive
        time deltas. A flag is missing when no previous delta is available.
    """
    readings = readings.copy()
    readings["time_delta"] = (
        readings.index.to_series().diff().dt.total_seconds().round().astype("Int64")
    )
    delta_seconds = readings["time_delta"]
    previous_deltas = delta_seconds.where(delta_seconds > 0).shift()
    expected_gap = previous_deltas.rolling(window=10, min_periods=1).median()
    valid_gap = delta_seconds.notna() & expected_gap.notna()
    readings["non_standard_gap"] = (
        delta_seconds.gt(expected_gap * 1.5).astype("boolean").where(valid_gap)
    )
    return readings


def filter_readings(readings: pd.DataFrame) -> pd.DataFrame:
    """Keep the measurements of interest, indexed by timestamp.

    Parameters
    ----------
    readings : pandas.DataFrame
        iSpindel readings indexed by ``timepoint``.

    Returns
    -------
    pandas.DataFrame
        Battery, angle (tilt), specific gravity, temperature, RSSI, and gap data.
    """
    return readings[["battery", "angle", "sg", "temp", "rssi", "time_delta", "non_standard_gap"]]


def main():
    parser = argparse.ArgumentParser(description="Plot Brewfather iSpindel batch readings.")
    parser.add_argument("csv", type=Path, help="Path to the readings CSV file")
    args = parser.parse_args()
    df_batch = load_ispindel_batch(args.csv)
    df_batch = add_reading_gaps(df_batch)
    df_batch = filter_readings(df_batch)
    print(df_batch.head())


if __name__ == "__main__":
    main()
