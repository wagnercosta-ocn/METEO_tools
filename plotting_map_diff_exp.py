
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

# NetCDF file
NC_FILE = "differences_experiments.nc"

# Data organization:
# "experiment_dimension" -> one variable containing 3 experiments
# "separate_variables"   -> one variable per experiment

DATA_MODE = "experiment_dimension"

# If DATA_MODE = "experiment_dimension"
DATA_VAR = "diff_swh"
EXP_DIM = "experiment"

# Experiment names/values in the NetCDF file
EXPERIMENTS = [
    "experiment_1",
    "experiment_2",
    "experiment_3"
]

# If DATA_MODE = "separate_variables"
# Dictionary: panel title -> NetCDF variable name
VARIABLES = {
    "Experiment 1": "diff_swh_exp1",
    "Experiment 2": "diff_swh_exp2",
    "Experiment 3": "diff_swh_exp3"
}

# Geographic coordinates
LON_NAME = "longitude"
LAT_NAME = "latitude"

# Map extent: [lon_min, lon_max, lat_min, lat_max]
MAP_EXTENT = [-20, 20, 25, 65]

# Color scale
VMIN = -0.08
VMAX = 0.08
COLOR_MAP = "jet"

# Colorbar
COLORBAR_LABEL = "Difference in SWH (m)"
COLORBAR_TICKS = np.arange(-0.08, 0.081, 0.02)

# Output
OUTPUT_DIR = "figures"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Figure quality
DPI = 600
FONT = "Arial"

# Figure dimensions (inches)
SINGLE_FIGSIZE = (7, 6)
MULTI_FIGSIZE = (15, 5.5)

# Geographic grid spacing
LON_INTERVAL = 5
LAT_INTERVAL = 5

# ============================================================
# 2. MATPLOTLIB PUBLICATION SETTINGS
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
    "savefig.bbox": "tight",
    "pdf.fonttype": 42,
    "ps.fonttype": 42
})

# ============================================================
# 3. READ NETCDF
# ============================================================

ds = xr.open_dataset(NC_FILE)

print(ds)
print("\nAvailable variables:")
print(list(ds.data_vars))

# ============================================================
# 4. EXTRACT EXPERIMENT DATA
# ============================================================

experiment_data = {}

if DATA_MODE == "experiment_dimension":

    da = ds[DATA_VAR]

    for exp in EXPERIMENTS:

        experiment_data[exp] = da.sel(
            {EXP_DIM: exp}
        )

elif DATA_MODE == "separate_variables":

    for title, variable in VARIABLES.items():

        experiment_data[title] = ds[variable]

else:
    raise ValueError("Invalid DATA_MODE")

# ============================================================
# 5. PREPARE COORDINATES AND DATA
# ============================================================

def prepare_data(da):

    lon = ds[LON_NAME]
    lat = ds[LAT_NAME]

    # Case 1: Regular geographic grid (1D coordinates)
    if lon.ndim == 1 and lat.ndim == 1:

        da = da.transpose(LAT_NAME, LON_NAME)

        x = lon.values
        y = lat.values
        z = da.values

    # Case 2: Curvilinear geographic grid (2D coordinates)
    elif lon.ndim == 2 and lat.ndim == 2:

        spatial_dims = lon.dims

        da = da.transpose(*spatial_dims)

        x = lon.values
        y = lat.values
        z = da.values

    else:
        raise ValueError(
            "Unsupported coordinate configuration. "
            "Longitude and latitude must both be 1D or 2D."
        )

    # Mask invalid values
    z = np.ma.masked_invalid(z)

    return x, y, z

# ============================================================
# 6. MAP DRAWING FUNCTION
# ============================================================

def draw_map(ax, da, title, panel_label=None):

    x, y, z = prepare_data(da)

    # Plot spatial field
    mesh = ax.pcolormesh(
        x,
        y,
        z,
        cmap=COLOR_MAP,
        vmin=VMIN,
        vmax=VMAX,
        shading="auto",
        transform=ccrs.PlateCarree(),
        rasterized=True
    )

    # Geographic extent
    if MAP_EXTENT is not None:
        ax.set_extent(
            MAP_EXTENT,
            crs=ccrs.PlateCarree()
        )

    # Coastlines and borders
    ax.coastlines(
        resolution="10m",
        linewidth=0.8,
        color="black"
    )

    ax.add_feature(
        cfeature.BORDERS,
        linewidth=0.5,
        edgecolor="gray"
    )

    # Land and ocean background
    ax.add_feature(
        cfeature.LAND,
        facecolor="lightgray",
        zorder=0
    )

    ax.add_feature(
        cfeature.OCEAN,
        facecolor="white",
        zorder=0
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

    # Panel title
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
            zorder=10
        )

    return mesh

# ============================================================
# 7. INDIVIDUAL MAPS
# ============================================================

for i, (title, da) in enumerate(
    experiment_data.items()
):

    fig = plt.figure(figsize=SINGLE_FIGSIZE)

    ax = fig.add_subplot(
        111,
        projection=ccrs.PlateCarree()
    )

    mesh = draw_map(
        ax,
        da,
        title,
        panel_label=chr(65 + i)
    )

    # Individual horizontal colorbar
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

    # Save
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

    print(f"Saved individual map: {filename}")

# ============================================================
# 8. MULTIPANEL FIGURE (1 ROW x 3 COLUMNS)
# ============================================================

fig, axes = plt.subplots(
    nrows=1,
    ncols=3,
    figsize=MULTI_FIGSIZE,
    subplot_kw={
        "projection": ccrs.PlateCarree()
    }
)

# Adjust panel spacing
fig.subplots_adjust(
    left=0.06,
    right=0.98,
    top=0.88,
    bottom=0.23,
    wspace=0.12
)

# Draw all experiments
for i, ((title, da), ax) in enumerate(
    zip(experiment_data.items(), axes)
):

    mesh = draw_map(
        ax,
        da,
        title,
        panel_label=chr(65 + i)
    )

# ============================================================
# 9. SHARED COLORBAR BELOW ALL THREE PANELS
# ============================================================

# Position: [left, bottom, width, height]
# Width spans the complete three-panel figure.

cax = fig.add_axes([
    0.17,
    0.105,
    0.66,
    0.035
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
# 10. SAVE MULTIPANEL FIGURE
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

ds.close()

print("\nAll figures successfully saved!")
