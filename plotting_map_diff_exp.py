
import os
import numpy as np
import xarray as xr
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import cartopy.crs as ccrs
import cartopy.feature as cfeature

# ============================================================
# 1. USER CONFIGURATION
# ============================================================

# Three independent NetCDF files
NC_FILES = [
    "experiment_1.nc",
    "experiment_2.nc",
    "experiment_3.nc"
]

# Titles displayed above each map
EXPERIMENT_NAMES = [
    "Experiment 1",
    "Experiment 2",
    "Experiment 3"
]

# Variable containing the already calculated difference
# Change this to the actual variable name in your NetCDF files
DATA_VAR = "swh_tm02_difference"

# Geographic coordinates
LON_NAME = "longitude"
LAT_NAME = "latitude"

# Map extent: [lon_min, lon_max, lat_min, lat_max]
MAP_EXTENT = [-20, 20, 25, 65]

# Color scale
VMIN = -0.08
VMAX = 0.08
COLOR_MAP = "jet"

COLORBAR_LABEL = "Difference in SWH (m)"
COLORBAR_TICKS = np.arange(-0.08, 0.081, 0.02)

# Geographic grid spacing
LON_INTERVAL = 5
LAT_INTERVAL = 5

# Output directory
OUTPUT_DIR = "figures"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Publication quality
DPI = 600
FONT = "Arial"

SINGLE_FIGSIZE = (7, 6)
MULTI_FIGSIZE = (15, 5.5)

# ============================================================
# 2. MATPLOTLIB SETTINGS
# ============================================================

plt.rcParams.update({
    "font.family": FONT,
    "font.size": 11,
    "axes.labelsize": 12,
    "axes.titlesize": 14,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "axes.linewidth": 0.8,
    "savefig.dpi": DPI,
    "pdf.fonttype": 42,
    "ps.fonttype": 42
})

# ============================================================
# 3. READ AND PREPARE NETCDF DATA
# ============================================================

def load_experiment(nc_file):

    ds = xr.open_dataset(nc_file)

    print(f"\nReading: {nc_file}")
    print(ds)

    # Read the variable containing the difference
    da = ds[DATA_VAR]

    # Remove singleton dimensions, if present
    da = da.squeeze(drop=True)

    # Geographic coordinates
    lon = ds[LON_NAME]
    lat = ds[LAT_NAME]

    # Case 1: Regular grid (1D longitude and latitude)
    if lon.ndim == 1 and lat.ndim == 1:

        da = da.transpose(LAT_NAME, LON_NAME)

        x = lon.values
        y = lat.values
        z = da.values

    # Case 2: Curvilinear grid (2D longitude and latitude)
    elif lon.ndim == 2 and lat.ndim == 2:

        spatial_dims = lon.dims

        da = da.transpose(*spatial_dims)

        x = lon.values
        y = lat.values
        z = da.values

    else:
        ds.close()
        raise ValueError(
            f"Unsupported coordinate structure in {nc_file}"
        )

    # Check that the data have the expected dimensions
    if z.ndim != 2:
        ds.close()
        raise ValueError(
            f"Expected a 2D field in {nc_file}, got shape {z.shape}"
        )

    # Mask NaN and infinite values
    z = np.ma.masked_invalid(z)

    ds.close()

    return x, y, z

# ============================================================
# 4. MAP DRAWING FUNCTION
# ============================================================

def draw_map(ax, x, y, z, title, panel_label=None):

    # Land background
    ax.add_feature(
        cfeature.LAND,
        facecolor="lightgray",
        zorder=0
    )

    # Plot difference field
    mesh = ax.pcolormesh(
        x,
        y,
        z,
        cmap=COLOR_MAP,
        vmin=VMIN,
        vmax=VMAX,
        shading="auto",
        transform=ccrs.PlateCarree(),
        rasterized=True,
        zorder=1
    )

    # Map extent
    ax.set_extent(
        MAP_EXTENT,
        crs=ccrs.PlateCarree()
    )

    # Coastlines
    ax.coastlines(
        resolution="10m",
        linewidth=0.8,
        color="black",
        zorder=3
    )

    # Country borders
    ax.add_feature(
        cfeature.BORDERS,
        linewidth=0.5,
        edgecolor="gray",
        zorder=3
    )

    # Geographic gridlines
    gl = ax.gridlines(
        crs=ccrs.PlateCarree(),
        draw_labels=True,
        linewidth=0.4,
        color="gray",
        alpha=0.5,
        linestyle="--"
    )

    gl.xlocator = mticker.FixedLocator(
        np.arange(-180, 181, LON_INTERVAL)
    )

    gl.ylocator = mticker.FixedLocator(
        np.arange(-90, 91, LAT_INTERVAL)
    )

    gl.top_labels = False
    gl.right_labels = False

    gl.xlabel_style = {"size": 9}
    gl.ylabel_style = {"size": 9}

    # Experiment title
    ax.set_title(title, pad=12)

    # Panel label (A, B, C)
    if panel_label is not None:

        ax.text(
            0.02,
            0.97,
            panel_label,
            transform=ax.transAxes,
            fontsize=16,
            fontweight="bold",
            va="top",
            ha="left",
            zorder=4
        )

    return mesh

# ============================================================
# 5. LOAD ALL THREE EXPERIMENTS
# ============================================================

if not (
    len(NC_FILES) == len(EXPERIMENT_NAMES) == 3
):
    raise ValueError(
        "Please provide exactly three NetCDF files and titles."
    )

experiment_data = []

for nc_file in NC_FILES:

    x, y, z = load_experiment(nc_file)

    experiment_data.append((x, y, z))

# ============================================================
# 6. INDIVIDUAL MAPS
# ============================================================

for i, ((x, y, z), title) in enumerate(
    zip(experiment_data, EXPERIMENT_NAMES)
):

    fig = plt.figure(figsize=SINGLE_FIGSIZE)

    ax = fig.add_subplot(
        111,
        projection=ccrs.PlateCarree()
    )

    mesh = draw_map(
        ax,
        x,
        y,
        z,
        title,
        panel_label=chr(65 + i)
    )

    # Horizontal colorbar
    cax = fig.add_axes([0.18, 0.10, 0.64, 0.035])

    cbar = fig.colorbar(
        mesh,
        cax=cax,
        orientation="horizontal",
        ticks=COLORBAR_TICKS,
        extend="both"
    )

    cbar.set_label(
        COLORBAR_LABEL,
        fontsize=12,
        labelpad=6
    )

    cbar.ax.tick_params(labelsize=10)

    # Save individual figures
    filename = f"experiment_{i+1}"

    fig.savefig(
        os.path.join(OUTPUT_DIR, filename + ".png"),
        dpi=DPI,
        bbox_inches="tight"
    )

    fig.savefig(
        os.path.join(OUTPUT_DIR, filename + ".pdf"),
        bbox_inches="tight"
    )

    plt.close(fig)

    print(f"Saved: {filename}")

# ============================================================
# 7. MULTIPANEL FIGURE (1 ROW x 3 COLUMNS)
# ============================================================

fig, axes = plt.subplots(
    nrows=1,
    ncols=3,
    figsize=MULTI_FIGSIZE,
    subplot_kw={
        "projection": ccrs.PlateCarree()
    }
)

fig.subplots_adjust(
    left=0.06,
    right=0.98,
    top=0.88,
    bottom=0.23,
    wspace=0.12
)

# Plot each experiment
for i, (ax, (x, y, z), title) in enumerate(
    zip(axes, experiment_data, EXPERIMENT_NAMES)
):

    mesh = draw_map(
        ax,
        x,
        y,
        z,
        title,
        panel_label=chr(65 + i)
    )

# ============================================================
# 8. SHARED COLORBAR BELOW ALL THREE MAPS
# ============================================================

cax = fig.add_axes([
    0.17,   # Left
    0.105,  # Bottom
    0.66,   # Width
    0.035   # Height
])

cbar = fig.colorbar(
    mesh,
    cax=cax,
    orientation="horizontal",
    ticks=COLORBAR_TICKS,
    extend="both"
)

cbar.set_label(
    COLORBAR_LABEL,
    fontsize=13,
    labelpad=8
)

cbar.ax.tick_params(
    labelsize=11,
    width=0.8,
    length=4
)

# ============================================================
# 9. SAVE MULTIPANEL FIGURE
# ============================================================

fig.savefig(
    os.path.join(
        OUTPUT_DIR,
        "three_experiments_comparison.png"
    ),
    dpi=DPI,
    bbox_inches="tight"
)

fig.savefig(
    os.path.join(
        OUTPUT_DIR,
        "three_experiments_comparison.pdf"
    ),
    bbox_inches="tight"
)

plt.show()
plt.close(fig)

print("\nAll figures successfully saved!")
