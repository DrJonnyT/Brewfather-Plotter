import argparse
from datetime import timezone
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch
from matplotlib.ticker import MultipleLocator


PLOT_TRACES = ("battery", "sg", "temp")
PLOT_FIGURE_SIZE = (8, 6)
PLOT_START = None
PLOT_END = None
PLOT_Y_LIMITS = {
    "battery": (None, None),
    "sg": (None, None),
    "temp": (None, None),
    "angle": (None, None),
    "rssi": (None, None),
}
PLOT_Y_SCALES = {
    "battery": "linear",
    "sg": "linear",
    "temp": "linear",
    "angle": "linear",
    "rssi": "linear",
}
PLOT_TIME_MINOR_TICK_HOURS = 6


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


def plot_batch(readings: pd.DataFrame):
    """Plot selected batch measurements with gaps shaded in grey.

    Parameters
    ----------
    readings : pandas.DataFrame
        Filtered readings indexed by UTC timestamps, including gap flags.

    Returns
    -------
    matplotlib.figure.Figure
        Figure containing one time-aligned panel per selected measurement.
    """
    # Define a colorblind-friendly color and axis label for each measurement.
    trace_styles = {
        "battery": ("Battery (V)", "#0072B2"),
        "sg": ("Specific gravity", "#D55E00"),
        "temp": ("Temperature (C)", "#009E73"),
        "angle": ("Tilt (degrees)", "#CC79A7"),
        "rssi": ("RSSI (dBm)", "#555555"),
    }
    if not PLOT_TRACES:
        raise ValueError("Select at least one measurement in PLOT_TRACES")
    if any(trace not in trace_styles for trace in PLOT_TRACES):
        raise ValueError("PLOT_TRACES contains an unknown measurement")
    if readings.empty:
        raise ValueError("Cannot plot an empty batch")

    # Give each selected measurement its own scale and a shared time axis.
    figure, axes = plt.subplots(
        len(PLOT_TRACES), 1, sharex=True, squeeze=False,
        figsize=PLOT_FIGURE_SIZE,
        layout="constrained",
    )
    # Split traces at flagged gaps so lines do not imply missing values.
    gaps = readings["non_standard_gap"].fillna(False).astype(bool)
    segments = gaps.cumsum()
    for axis, trace in zip(axes[:, 0], PLOT_TRACES):
        label, color = trace_styles[trace]
        for _, segment in readings[trace].groupby(segments, sort=False):
            axis.plot(segment.index, segment, color=color, linewidth=1.5, marker=".", markersize=2)
        # Shade between the readings on either side of each gap.
        for position in range(1, len(readings)):
            if gaps.iloc[position]:
                axis.axvspan(
                    readings.index[position - 1], readings.index[position],
                    facecolor="#dedede", edgecolor="none", linewidth=0,
                    alpha=0.65, zorder=0,
                )
        # Apply the configured scale and limits to this measurement's panel.
        axis.set_ylabel(label)
        axis.set_yscale(PLOT_Y_SCALES.get(trace, "linear"))
        axis.set_ylim(*PLOT_Y_LIMITS.get(trace, (None, None)))
        if trace == "sg":
            axis.yaxis.set_major_formatter("{x:.3f}")
        axis.grid(axis="y", color="#e4e4e4", linewidth=0.7)
        axis.grid(axis="x", which="major", color="black", linestyle=":", linewidth=0.7)
        axis.tick_params(axis="x", which="major", length=7, width=1.2)
    axes[0, 0].set_title("iSpindel batch readings", loc="left", fontweight="bold")
    figure.legend(
        handles=[Patch(facecolor="#dedede", label="Missing readings")],
        loc="outside upper right",
    )
    # Format the shared UTC time axis and apply optional date limits.
    time_axis = axes[-1, 0]
    if PLOT_TIME_MINOR_TICK_HOURS is not None:
        time_axis.xaxis.set_minor_locator(
            MultipleLocator(PLOT_TIME_MINOR_TICK_HOURS / 24)
        )
    start = pd.to_datetime(PLOT_START, utc=True) if PLOT_START is not None else None
    end = pd.to_datetime(PLOT_END, utc=True) if PLOT_END is not None else None
    if start is not None or end is not None:
        time_axis.set_xlim(left=start, right=end)
    left, right = (pd.Timestamp(mdates.num2date(value, tz=timezone.utc)) for value in time_axis.get_xlim())
    if start is None:
        left = left.normalize()
        time_axis.set_xlim(left=left)
    dates = pd.date_range(left.ceil("D"), right.floor("D"), freq="D")
    if dates.empty:
        locator = mdates.AutoDateLocator(tz=timezone.utc)
        time_axis.xaxis.set_major_locator(locator)
        time_axis.xaxis.set_major_formatter(
            mdates.ConciseDateFormatter(locator, tz=timezone.utc)
        )
    else:
        time_axis.set_xticks(mdates.date2num(dates.to_pydatetime()).astype(float))
        time_axis.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d", tz=timezone.utc))
    time_axis.tick_params(axis="x", labelrotation=90)
    for label in time_axis.get_xticklabels():
        label.set_horizontalalignment("center")
    return figure


def main():
    parser = argparse.ArgumentParser(description="Plot Brewfather iSpindel batch readings.")
    parser.add_argument("csv", type=Path, help="Path to the readings CSV file")
    args = parser.parse_args()
    df_batch = load_ispindel_batch(args.csv)
    df_batch = add_reading_gaps(df_batch)
    df_batch = filter_readings(df_batch)
    figure = plot_batch(df_batch)
    output_path = args.csv.with_suffix(".png")
    figure.savefig(output_path, dpi=150)
    plt.close(figure)
    print(f"Saved plot to {output_path}")


if __name__ == "__main__":
    main()
