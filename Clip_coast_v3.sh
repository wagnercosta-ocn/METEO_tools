
#!/bin/bash

set -euo pipefail

# ============================================================
# USER SETTINGS
# ============================================================

INPUT_TXT="output_exp2_all_v2.txt"
POLYGON_GPKG="ibi_coast_buffer40km.gpkg"

# Leave empty for automatic detection of the first polygon layer
# Or specify the exact layer name manually.
POLYGON_LAYER=""

LON_COL="lon"
LAT_COL="lat"

POINTS_CRS="EPSG:4326"

OUTPUT_GPKG="output_exp2_all_v2_clipped.gpkg"
OUTPUT_TXT="output_exp2_all_v2_clipped.txt"

TEMP_CSV="temp_points.csv"
TEMP_GPKG="temp_points.gpkg"

# ============================================================
# 1. CHECK INPUTS AND DEPENDENCIES
# ============================================================

echo "=========================================="
echo "       GDAL SPATIAL FILTERING"
echo "=========================================="

for cmd in ogr2ogr ogrinfo awk; do
    command -v "$cmd" >/dev/null 2>&1 || {
        echo "ERROR: $cmd not found."
        exit 1
    }
done

[[ -f "$INPUT_TXT" ]] || {
    echo "ERROR: Input TXT not found: $INPUT_TXT"
    exit 1
}

[[ -f "$POLYGON_GPKG" ]] || {
    echo "ERROR: Polygon GPKG not found: $POLYGON_GPKG"
    exit 1
}

echo ""
ogr2ogr --version

# Remove previous temporary/output files
rm -f "$TEMP_CSV" "$TEMP_GPKG"
rm -f "$OUTPUT_GPKG" "$OUTPUT_TXT"

# ============================================================
# 2. DETECT POLYGON LAYER
# ============================================================

echo ""
echo "Step 1: Detecting polygon layer..."

if [[ -z "$POLYGON_LAYER" ]]; then

    POLYGON_LAYER=$(
        ogrinfo -ro -so -al "$POLYGON_GPKG" 2>/dev/null |
        awk '
        /^Layer name:/ {
            layer = substr($0, index($0, ":") + 2)
        }

        /^Geometry:/ && /Polygon/ {
            print layer
            exit
        }
        '
    )

fi

if [[ -z "$POLYGON_LAYER" ]]; then
    echo "ERROR: No polygon layer detected."
    echo "Check with: ogrinfo -ro -so -al $POLYGON_GPKG"
    exit 1
fi

echo "Polygon layer: $POLYGON_LAYER"

# ============================================================
# 3. CONVERT WHITESPACE TXT TO CSV
# ============================================================

echo ""
echo "Step 2: Converting whitespace-separated TXT to CSV..."

awk '
BEGIN {
    OFS = ","
}

NF {

    # Remove Windows carriage return
    sub(/\r$/, "")

    # Handle possible quotes around the complete input line
    sub(/^"/, "")
    sub(/"$/, "")

    for (i = 1; i <= NF; i++) {

        gsub(/"/, "\"\"", $i)

        $i = "\"" $i "\""
    }

    print
}
' "$INPUT_TXT" > "$TEMP_CSV"

echo "CSV conversion completed."

echo "Checking CSV header:"
head -1 "$TEMP_CSV"

# ============================================================
# 4. IMPORT POINTS INTO GEOPACKAGE
# ============================================================

echo ""
echo "Step 3: Importing point locations..."

ogr2ogr \
    -f GPKG \
    "$TEMP_GPKG" \
    "$TEMP_CSV" \
    -oo X_POSSIBLE_NAMES="$LON_COL" \
    -oo Y_POSSIBLE_NAMES="$LAT_COL" \
    -oo AUTODETECT_TYPE=YES \
    -a_srs "$POINTS_CRS" \
    -nln points \
    -lco GEOMETRY_NAME=geom \
    -lco SPATIAL_INDEX=YES \
    -overwrite

echo "Point import completed."

# ============================================================
# 5. IMPORT POLYGON INTO SAME GEOPACKAGE
# ============================================================

echo ""
echo "Step 4: Importing and reprojecting polygon..."

ogr2ogr \
    -update \
    "$TEMP_GPKG" \
    "$POLYGON_GPKG" \
    "$POLYGON_LAYER" \
    -t_srs "$POINTS_CRS" \
    -nln polygon \
    -lco GEOMETRY_NAME=geom \
    -lco FID=fid \
    -lco SPATIAL_INDEX=YES

echo "Polygon import completed."

# ============================================================
# 6. VERIFY SPATIAL INDEX
# ============================================================


# ============================================================
# 6. SELECT POINTS OUTSIDE POLYGON
# ============================================================

echo ""
echo "Step 6: Selecting points outside polygon..."

SQL_QUERY="
SELECT p.*

FROM points AS p

WHERE NOT EXISTS (

    SELECT 1

    FROM polygon AS a

    WHERE ST_Within(p.geom, a.geom)

)
"

ogr2ogr \
    -f GPKG \
    "$OUTPUT_GPKG" \
    "$TEMP_GPKG" \
    -dialect SQLite \
    -sql "$SQL_QUERY" \
    -nln points_outside \
    -progress \
    -overwrite

echo "Spatial filtering completed."

# ============================================================
# 7. SELECT POINTS OUTSIDE POLYGON
# ============================================================

echo ""
echo "Step 6: Selecting points outside polygon..."

SQL_QUERY="
SELECT p.*

FROM points AS p

WHERE NOT EXISTS (

    SELECT 1

    FROM polygon AS a

    JOIN $RTREE_TABLE AS r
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
    "$TEMP_GPKG" \
    -dialect INDIRECT_SQLITE \
    -sql "$SQL_QUERY" \
    -nln points_outside \
    -progress \
    -overwrite

echo "Spatial filtering completed."

# ============================================================
# 8. EXPORT OUTSIDE POINTS TO TXT
# ============================================================

echo ""
echo "Step 7: Exporting outside points..."

ogr2ogr \
    -f CSV \
    "$OUTPUT_TXT" \
    "$OUTPUT_GPKG" \
    points_outside \
    -lco SEPARATOR=SPACE \
    -lco GEOMETRY=NONE

echo "TXT export completed."

# ============================================================
# 9. COUNT RESULTS
# ============================================================

echo ""
echo "Step 8: Counting exported points..."

ogrinfo -ro -so "$OUTPUT_GPKG" points_outside |
grep -E "Feature Count|Geometry"

# ============================================================
# 10. CLEAN TEMPORARY FILES
# ============================================================

echo ""
echo "Cleaning temporary files..."

rm -f "$TEMP_CSV"
rm -f "$TEMP_GPKG"

# ============================================================
# 11. FINAL SUMMARY
# ============================================================

echo ""
echo "=========================================="
echo "          PROCESSING COMPLETED"
echo "=========================================="

echo "Input TXT:       $INPUT_TXT"
echo "Polygon GPKG:    $POLYGON_GPKG"
echo "Polygon layer:   $POLYGON_LAYER"

echo ""
echo "Output files:"
echo "  $OUTPUT_GPKG"
echo "  $OUTPUT_TXT"

echo ""
echo "All points outside the polygon exported."
echo "Boundary points are included as outside."

echo "=========================================="
