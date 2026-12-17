
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import subprocess
import os
import sys

# ============================================================
# USER SETTINGS
# ============================================================

input_txt = "points.txt"
polygon_gpkg = "study_area.gpkg"

# Polygon layer name inside GPKG
polygon_layer = "study_area"

# Coordinate columns
lon_col = "longitude"
lat_col = "latitude"

# CRS of TXT coordinates
points_crs = "EPSG:4326"

# TXT separator: "TAB", "COMMA" or "SEMICOLON"
txt_separator = "TAB"

# Temporary and output files
temp_gpkg = "temp_points.gpkg"
output_gpkg = "points_outside_polygon.gpkg"
output_txt = "points_outside_polygon.txt"

# ============================================================
# 1. CHECK GDAL INSTALLATION
# ============================================================

def run_command(command):

    print("\nExecuting:")
    print(" ".join(command))

    subprocess.run(
        command,
        check=True
    )


if not os.path.exists(input_txt):
    raise FileNotFoundError(input_txt)

if not os.path.exists(polygon_gpkg):
    raise FileNotFoundError(polygon_gpkg)

# ============================================================
# 2. CONVERT TXT TO TEMPORARY GEOPACKAGE
# ============================================================

print("\nStep 1: Importing point locations...")

# Force CSV driver for TXT input
run_command([
    "ogr2ogr",
    "-f", "GPKG",
    temp_gpkg,
    "CSV:" + input_txt,
    "-oo", f"X_POSSIBLE_NAMES={lon_col}",
    "-oo", f"Y_POSSIBLE_NAMES={lat_col}",
    "-oo", f"SEPARATOR={txt_separator}",
    "-a_srs", points_crs,
    "-nln", "points",
    "-overwrite"
])

# ============================================================
# 3. SPATIAL FILTERING USING SQLITE
# ============================================================

print("\nStep 2: Selecting points outside polygon...")

# Query: retain points NOT located within any polygon feature.
# Points on the polygon boundary are also retained.

sql_query = f"""
SELECT p.*
FROM points AS p
WHERE NOT EXISTS (
    SELECT 1
    FROM "{os.path.abspath(polygon_gpkg).replace(chr(34), chr(34)*2)}"."{polygon_layer}" AS a
    WHERE ST_Within(p.geom, a.geom)
)
"""

run_command([
    "ogr2ogr",
    "-f", "GPKG",
    output_gpkg,
    temp_gpkg,
    "-dialect", "INDIRECT_SQLITE",
    "-sql", sql_query,
    "-nln", "points_outside",
    "-t_srs", points_crs,
    "-overwrite"
])

# ============================================================
# 4. EXPORT RESULTS TO TXT
# ============================================================

print("\nStep 3: Exporting selected points to TXT...")

run_command([
    "ogr2ogr",
    "-f", "CSV",
    output_txt,
    output_gpkg,
    "points_outside",
    "-lco", f"SEPARATOR={txt_separator}"
])

# ============================================================
# 5. CLEAN TEMPORARY FILE
# ============================================================

if os.path.exists(temp_gpkg):
    os.remove(temp_gpkg)

# ============================================================
# 6. SUMMARY
# ============================================================

print("\n====================================")
print("       GDAL SPATIAL FILTERING")
print("====================================")

print(f"Input TXT  : {input_txt}")
print(f"Polygon    : {polygon_gpkg}")
print(f"Output TXT : {output_txt}")
print(f"Output GPKG: {output_gpkg}")

print("\nProcessing completed successfully!")
print("====================================")
