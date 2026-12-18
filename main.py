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
        Readings with explicit numeric and string types. The ``time`` column
        contains nullable integer milliseconds since the Unix epoch, and
        ``timepoint`` contains UTC timestamps.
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
    return readings


def main():
    parser = argparse.ArgumentParser(description="Plot Brewfather iSpindel batch readings.")
    parser.add_argument("--csv", type=Path, required=True, help="Path to the readings CSV file")
    args = parser.parse_args()
    readings = load_ispindel_batch(args.csv)
    print(readings)


if __name__ == "__main__":
    main()
