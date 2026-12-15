
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import geopandas as gpd
import pandas as pd

# ============================================================
# USER SETTINGS
# ============================================================

# Input files
input_txt = "points.txt"
polygon_gpkg = "study_area.gpkg"

# Output files
output_txt = "points_outside_polygon.txt"
output_gpkg = "points_outside_polygon.gpkg"

# Coordinate columns in TXT
lon_col = "longitude"
lat_col = "latitude"

# CRS of input coordinates
points_crs = "EPSG:4326"

# Polygon layer (None = automatically select first layer)
polygon_layer = None

# ============================================================
# 1. READ POINT LOCATIONS
# ============================================================

print("Reading point locations...")

df = pd.read_csv(
    input_txt,
    sep=None,
    engine="python",
    comment="#"
)

# Clean column names
df.columns = df.columns.str.strip()

# Convert coordinates to numeric
df[lon_col] = pd.to_numeric(df[lon_col], errors="coerce")
df[lat_col] = pd.to_numeric(df[lat_col], errors="coerce")

# Remove invalid coordinates
df = df.dropna(subset=[lon_col, lat_col]).copy()

print(f"Valid input points: {len(df)}")

if df.empty:
    raise ValueError("No valid coordinates found in the TXT file.")

# ============================================================
# 2. CREATE POINT GEODATAFRAME
# ============================================================

gdf_points = gpd.GeoDataFrame(
    df,
    geometry=gpd.points_from_xy(
        df[lon_col],
        df[lat_col]
    ),
    crs=points_crs
)

# ============================================================
# 3. READ POLYGON GEOPACKAGE
# ============================================================

print("Reading polygon GeoPackage...")

if polygon_layer is None:
    layers = gpd.list_layers(polygon_gpkg)

    if len(layers) == 0:
        raise ValueError("No layers found in the GeoPackage.")

    polygon_layer = layers.iloc[0]["name"]

gdf_polygon = gpd.read_file(
    polygon_gpkg,
    layer=polygon_layer
)

if gdf_polygon.empty:
    raise ValueError("The polygon layer is empty.")

if gdf_polygon.crs is None:
    raise ValueError("The polygon GeoPackage has no defined CRS.")

# ============================================================
# 4. REPROJECT POINTS TO POLYGON CRS
# ============================================================

print("Reprojecting coordinates...")

gdf_points = gdf_points.to_crs(gdf_polygon.crs)

# ============================================================
# 5. MERGE POLYGON GEOMETRIES
# ============================================================

print("Preparing polygon geometry...")

polygon = gdf_polygon.geometry.union_all()

if polygon is None or polygon.is_empty:
    raise ValueError("The polygon geometry is empty.")

# ============================================================
# 6. SELECT POINTS OUTSIDE POLYGON
# ============================================================

print("Selecting points outside polygon...")

# Points outside the polygon, including boundary points
mask_outside = ~gdf_points.geometry.within(polygon)

gdf_outside = gdf_points.loc[mask_outside].copy()

# Points strictly inside the polygon
gdf_inside = gdf_points.loc[
    gdf_points.geometry.within(polygon)
].copy()

# ============================================================
# 7. EXPORT OUTSIDE POINTS
# ============================================================

print("Exporting results...")

# Export TXT (preserve all original columns)
df_outside = pd.DataFrame(
    gdf_outside.drop(columns="geometry")
)

df_outside.to_csv(
    output_txt,
    sep="\t",
    index=False
)

# Export GeoPackage
gdf_outside.to_file(
    output_gpkg,
    driver="GPKG"
)

# ============================================================
# 8. SUMMARY
# ============================================================

total = len(gdf_points)
n_outside = len(gdf_outside)
n_inside = len(gdf_inside)

print("\n====================================")
print("          CLIPPING RESULTS")
print("====================================")

print(f"Total valid input points : {total}")
print(f"Points outside polygon   : {n_outside}")
print(f"Points inside polygon    : {n_inside}")

if total > 0:
    print(f"Percentage outside       : {100*n_outside/total:.2f}%")

print("------------------------------------")
print("OUTPUT FILES")
print("------------------------------------")
print(f"TXT      : {output_txt}")
print(f"GeoPackage: {output_gpkg}")
print("====================================")

print("\nProcessing completed successfully!")
