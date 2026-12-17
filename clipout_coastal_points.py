
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import subprocess
import os
import re
import sys

# ============================================================
# USER SETTINGS
# ============================================================

input_txt = "output_exp2_all_v2.txt"

polygon_gpkg = "ibi_coast_buffer40km.gpkg"

lon_col = "lon"
lat_col = "lat"

points_crs = "EPSG:4326"

# TAB, COMMA or SEMICOLON
txt_separator = "TAB"

# Output
output_gpkg = "output_exp2_all_v2_clipped.gpkg"
output_txt = "output_exp2_all_v2_clipped.txt"

# Temporary files
temp_points = "temp_points.gpkg"
temp_polygon = "temp_polygon.gpkg"

# ============================================================
# 1. GDAL COMMAND EXECUTION
# ============================================================

def run_command(command):

    print("\nExecuting:")
    print(" ".join(command))

    subprocess.run(command, check=True)


# ============================================================
# 2. CHECK GDAL VERSION
# ============================================================

version_output = subprocess.check_output(
    ["ogr2ogr", "--version"],
    text=True
)

print(version_output)

match = re.search(r"GDAL\s+(\d+)\.(\d+)", version_output)

if not match:
    raise RuntimeError("Cannot determine GDAL version.")

gdal_major, gdal_minor = map(int, match.groups())

gdal_38_or_newer = (
    gdal_major > 3 or
    (gdal_major == 3 and gdal_minor >= 8)
)

# ============================================================
# 3. DETECT POLYGON LAYER AUTOMATICALLY
# ============================================================

print("\nDetecting polygon layer...")

info = subprocess.check_output(
    ["ogrinfo", "-ro", "-so", "-al", polygon_gpkg],
    text=True,
    stderr=subprocess.STDOUT
)

blocks = re.split(r"(?=Layer name:)", info)

polygon_layer = None

for block in blocks:

    layer_match = re.search(
        r"Layer name:\s*(.+)",
        block
    )

    geom_match = re.search(
        r"Geometry:\s*(Multi\s*)?Polygon",
        block,
        re.IGNORECASE
    )

    if layer_match and geom_match:

        polygon_layer = layer_match.group(1).strip()
        break

if polygon_layer is None:
    raise RuntimeError(
        "No Polygon or MultiPolygon layer found in GeoPackage."
    )

print(f"Polygon layer detected: {polygon_layer}")

# ============================================================
# 4. CHECK INPUT FILES
# ============================================================

if not os.path.exists(input_txt):
    raise FileNotFoundError(input_txt)

if not os.path.exists(polygon_gpkg):
    raise FileNotFoundError(polygon_gpkg)

# ============================================================
# 5. IMPORT TXT POINTS
# ============================================================

print("\nStep 1: Importing point locations...")

cmd = [
    "ogr2ogr",
    "-f", "GPKG",
    temp_points,
    "CSV:" + input_txt,
    "-oo", f"X_POSSIBLE_NAMES={lon_col}",
    "-oo", f"Y_POSSIBLE_NAMES={lat_col}",
    "-a_srs", points_crs,
    "-nln", "points",
    "-lco", "GEOMETRY_NAME=geom",
    "-overwrite"
]

# SEPARATOR open option requires GDAL >= 3.8
if gdal_38_or_newer:
    cmd.extend([
        "-oo", f"SEPARATOR={txt_separator}"
    ])

run_command(cmd)

# ============================================================
# 6. REPROJECT POLYGON TO POINT CRS
# ============================================================

print("\nStep 2: Reprojecting polygon...")

run_command([
    "ogr2ogr",
    "-f", "GPKG",
    temp_polygon,
    polygon_gpkg,
    polygon_layer,
    "-t_srs", points_crs,
    "-nln", "polygon",
    "-lco", "GEOMETRY_NAME=geom",
    "-overwrite"
])

# ============================================================
# 7. SELECT POINTS OUTSIDE POLYGON
# ============================================================

print("\nStep 3: Selecting points outside polygon...")

polygon_path = os.path.abspath(temp_polygon)

# Escape SQL identifiers
polygon_path_sql = polygon_path.replace('"', '""')

sql_query = f"""
SELECT p.*
FROM points AS p

WHERE NOT EXISTS (

    SELECT 1

    FROM "{polygon_path_sql}"."polygon" AS a

    WHERE ST_Within(p.geom, a.geom)

)
"""

run_command([
    "ogr2ogr",
    "-f", "GPKG",
    output_gpkg,
    temp_points,
    "-dialect", "INDIRECT_SQLITE",
    "-sql", sql_query,
    "-nln", "points_outside",
    "-progress",
    "-overwrite"
])

# ============================================================
# 8. EXPORT OUTSIDE POINTS TO TXT
# ============================================================

print("\nStep 4: Exporting results to TXT...")

run_command([
    "ogr2ogr",
    "-f", "CSV",
    output_txt,
    output_gpkg,
    "points_outside",
    "-lco", f"SEPARATOR={txt_separator}"
])

# ============================================================
# 9. CLEAN TEMPORARY FILES
# ============================================================

print("\nCleaning temporary files...")

for filename in [temp_points, temp_polygon]:

    if os.path.exists(filename):
        os.remove(filename)

# ============================================================
# 10. SUMMARY
# ============================================================

print("\n==========================================")
print("          SPATIAL FILTERING DONE")
print("==========================================")

print(f"Input TXT       : {input_txt}")
print(f"Polygon GPKG    : {polygon_gpkg}")
print(f"Polygon layer   : {polygon_layer}")
print(f"Output GPKG     : {output_gpkg}")
print(f"Output TXT      : {output_txt}")

print("------------------------------------------")
print("Points outside polygon exported.")
print("Boundary points are included as outside.")
print("==========================================")
