
#!/bin/bash

set -euo pipefail

# ============================================================
# USER SETTINGS
# ============================================================

INPUT_TXT="output_exp2_all_v2.txt"
POLYGON_GPKG="ibi_coast_buffer40km.gpkg"

# IMPORTANT: Set this to the actual polygon layer name.
# Check with: ogrinfo -ro -so -al "$POLYGON_GPKG"
POLYGON_LAYER="your_actual_polygon_layer"

LON_COL="lon"
LAT_COL="lat"

POINTS_CRS="EPSG:4326"

OUTPUT_GPKG="output_exp2_all_v2_clipped.gpkg"
OUTPUT_TXT="output_exp2_all_v2_clipped.txt"

TEMP_CSV="temp_points.csv"
TEMP_POINTS="temp_points.gpkg"
TEMP_POLYGON="temp_polygon.gpkg"

# ============================================================
# 1. CHECK INPUTS AND DEPENDENCIES
# ============================================================

for cmd in ogr2ogr ogrinfo sqlite3 awk; do
    command -v "$cmd" >/dev/null 2>&1 || {
        echo "ERROR: $cmd is not installed."
        exit 1
    }
done

[[ -f "$INPUT_TXT" ]] || {
    echo "ERROR: Input TXT not found."
    exit 1
}

[[ -f "$POLYGON_GPKG" ]] || {
    echo "ERROR: Polygon GPKG not found."
    exit 1
}

echo "GDAL version:"
ogr2ogr --version

# ============================================================
# 2. CONVERT TAB-SEPARATED TXT TO CSV
# ============================================================

echo ""
echo "Step 1: Preparing input coordinates..."

# Convert TSV to CSV, quoting fields.
# Assumes no embedded tabs or multiline fields.

awk -F '\t' '
BEGIN { OFS="," }
{
    sub(/\r$/, "")
    for (i=1; i<=NF; i++) {
        gsub(/"/, "\"\"", $i)
        $i = "\"" $i "\""
    }
    print
}' "$INPUT_TXT" > "$TEMP_CSV"

# ============================================================
# 3. IMPORT POINTS INTO GEOPACKAGE
# ============================================================

echo ""
echo "Step 2: Importing points..."

ogr2ogr \
    -f GPKG \
    "$TEMP_POINTS" \
    "CSV:$TEMP_CSV" \
    -oo X_POSSIBLE_NAMES="$LON_COL" \
    -oo Y_POSSIBLE_NAMES="$LAT_COL" \
    -oo AUTODETECT_TYPE=YES \
    -a_srs "$POINTS_CRS" \
    -nln points \
    -lco GEOMETRY_NAME=geom \
    -overwrite

echo "Point import completed."

# ============================================================
# 4. REPROJECT POLYGON AND CREATE SPATIAL INDEX
# ============================================================

echo ""
echo "Step 3: Preparing polygon and spatial index..."

ogr2ogr \
    -f GPKG \
    "$TEMP_POLYGON" \
    "$POLYGON_GPKG" \
    "$POLYGON_LAYER" \
    -t_srs "$POINTS_CRS" \
    -nln polygon \
    -lco GEOMETRY_NAME=geom \
    -lco SPATIAL_INDEX=YES \
    -overwrite

# Check spatial index
RTREE_TABLE="rtree_polygon_geom"

if ! sqlite3 "$TEMP_POLYGON" \
    "SELECT name FROM sqlite_master WHERE type='table' AND name='$RTREE_TABLE';" \
    | grep -q "$RTREE_TABLE"; then

    echo "ERROR: Spatial index was not created."
    exit 1
fi

echo "Spatial index ready: $RTREE_TABLE"

# ============================================================
# 5. SPATIAL FILTERING USING RTREE
# ============================================================

echo ""
echo "Step 4: Selecting points outside polygon..."

POLYGON_PATH=$(realpath "$TEMP_POLYGON")

# Escape double quotes in SQL identifiers
POLYGON_PATH_SQL=${POLYGON_PATH//\"/\"\"}

SQL_QUERY="
SELECT p.*
FROM points AS p

WHERE NOT EXISTS (

    SELECT 1

    FROM \"${POLYGON_PATH_SQL}\".\"polygon\" AS a

    JOIN \"${POLYGON_PATH_SQL}\".\"${RTREE_TABLE}\" AS r
        ON a.fid = r.id

    WHERE
        r.minx <= ST_X(p.geom)
        AND r.maxx >= ST_X(p.geom)
        AND r.miny <= ST_Y(p.geom)
        AND r.maxy >= ST_Y(p.geom)

        AND ST_Within(p.geom, a.geom)

)
"

ogr2ogr \
    -f GPKG \
    "$OUTPUT_GPKG" \
    "$TEMP_POINTS" \
    -dialect INDIRECT_SQLITE \
    -sql "$SQL_QUERY" \
    -nln points_outside \
    -progress \
    -overwrite

echo "Spatial filtering completed."

# ============================================================
# 6. EXPORT RESULTS TO TXT
# ============================================================

echo ""
echo "Step 5: Exporting outside points..."

ogr2ogr \
    -f CSV \
    "$OUTPUT_TXT" \
    "$OUTPUT_GPKG" \
    points_outside \
    -lco SEPARATOR=TAB

# ============================================================
# 7. SUMMARY
# ============================================================

echo ""
echo "=========================================="
echo "          PROCESSING COMPLETED"
echo "=========================================="

echo "Input TXT:       $INPUT_TXT"
echo "Polygon:         $POLYGON_GPKG"
echo "Polygon layer:   $POLYGON_LAYER"

echo ""
echo "Output files:"
echo "$OUTPUT_GPKG"
echo "$OUTPUT_TXT"

echo ""
echo "Cleaning temporary files..."

rm -f "$TEMP_CSV" "$TEMP_POINTS" "$TEMP_POLYGON"

echo "=========================================="
