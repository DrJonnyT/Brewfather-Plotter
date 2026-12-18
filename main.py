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


def filter_readings(readings: pd.DataFrame) -> pd.DataFrame:
    """Keep the measurements of interest, indexed by timestamp.

    Parameters
    ----------
    readings : pandas.DataFrame
        iSpindel readings indexed by ``timepoint``.

    Returns
    -------
    pandas.DataFrame
        Battery, angle (tilt), specific gravity, temperature, and RSSI readings.
    """
    return readings[["battery", "angle", "sg", "temp", "rssi"]]


def main():
    parser = argparse.ArgumentParser(description="Plot Brewfather iSpindel batch readings.")
    parser.add_argument("csv", type=Path, help="Path to the readings CSV file")
    args = parser.parse_args()
    df_batch = load_ispindel_batch(args.csv)
    df_batch = filter_readings(df_batch)
    print(df_batch.head())


if __name__ == "__main__":
    main()
