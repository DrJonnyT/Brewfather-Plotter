# Brewfather-Plotter

Plot Brewfather iSpindel CSV readings with Python. Install the dependencies
in `pyproject.toml`, then run:

```sh
python main.py data/[filename]
```

The plot is saved beside the CSV with the same name and a `.png` extension.
An existing PNG at that path will be replaced.

Edit the `PLOT_` settings at the top of `main.py` to customize the plot:

- `PLOT_TRACES`: choose and order any of `battery`, `sg`, `temp`, `angle`, and `rssi`.
- `PLOT_FIGURE_SIZE`: set the figure's `(width, height)` in inches.
- `PLOT_START` and `PLOT_END`: use UTC timestamps such as `"2026-12-07 12:00"`, or `None` for automatic limits.
- `PLOT_Y_LIMITS`: set `(minimum, maximum)` per trace; `None` chooses that limit automatically.
- `PLOT_Y_SCALES`: choose `"linear"` or `"log"` per trace.
- `PLOT_TIME_MINOR_TICK_HOURS`: set the minor tick interval in hours (1 to 23), or `None` to omit minor ticks.

For example, set `PLOT_TRACES = ("temp", "sg")` to show only temperature and
specific gravity. Each trace has its own y-axis, and the panels share time in UTC
with date labels and vertical lines at midnight. A manually selected start time
after midnight can leave the first partial day without a date label.
Grey shading spans the readings on either side of a flagged long gap; its exact
missing-reading times are unknown. Gaps are flagged when they exceed 1.5 times
the median of up to 10 previous positive reading intervals.

## Example plot
![Example plot showing time series of battery voltage, specific gravity, and temperature.](example_plot.png)
