import sys
import geopandas as gpd
import pandas as pd

EQUAL_AREA_CRS = "EPSG:3310"
OUTPUT_CRS = "EPSG:4326"

def load_and_clean(filepath):
    gdf = gpd.read_file(filepath)
    gdf = gdf.to_crs(EQUAL_AREA_CRS)
    gdf["geometry"] = gdf["geometry"].buffer(0)
    gdf = gdf[gdf.is_valid]
    print(f"  Loaded {len(gdf)} features from {filepath}")
    return gdf

def task1_total_crop_area(watersheds, crops):
    """Total crop acreage per watershed (gradient visualization)."""
    print("Task 1: Computing total crop area per watershed...")
    intersected = gpd.overlay(
        watersheds[["watershed_name", "geometry"]],
        crops[["acres", "geometry"]],
        how="intersection"
    )
    intersected["crop_area"] = intersected["geometry"].area / 4047  # m2 -> acres

    total = intersected.groupby("watershed_name")["crop_area"].sum().reset_index()
    total.columns = ["watershed_name", "total_crop_acres"]

    result = watersheds[["watershed_name", "regional_basin", "watershed_acres", "geometry"]].merge(
        total, on="watershed_name", how="left"
    )
    result["total_crop_acres"] = result["total_crop_acres"].fillna(0).round(2)

    # Normalize 0-1 for gradient coloring
    max_val = result["total_crop_acres"].max()
    result["crop_intensity"] = (result["total_crop_acres"] / max_val).round(4)

    result = result.to_crs(OUTPUT_CRS)
    result.to_file("task1_total_crop_area.geojson", driver="GeoJSON")
    print(f"  Written task1_total_crop_area.geojson ({len(result)} watersheds)")

def task2_crop_diversity(watersheds, crops):
    """Crop diversity — individual crop polygons clipped to watersheds."""
    print("Task 2: Computing crop diversity per watershed...")
    intersected = gpd.overlay(
        watersheds[["watershed_name", "geometry"]],
        crops[["class_name", "acres", "geometry"]],
        how="intersection"
    )
    intersected["crop_area"] = intersected["geometry"].area / 4047

    # Keep only meaningful columns
    result = intersected[["watershed_name", "class_name", "crop_area", "geometry"]].copy()
    result["crop_area"] = result["crop_area"].round(2)
    result = result.to_crs(OUTPUT_CRS)
    result.to_file("task2_crop_diversity.geojson", driver="GeoJSON")
    print(f"  Written task2_crop_diversity.geojson ({len(result)} features)")

def task3_dominant_crop(watersheds, crops):
    """Dominant crop per watershed by total acreage."""
    print("Task 3: Computing dominant crop per watershed...")
    intersected = gpd.overlay(
        watersheds[["watershed_name", "geometry"]],
        crops[["class_name", "acres", "geometry"]],
        how="intersection"
    )
    intersected["crop_area"] = intersected["geometry"].area / 4047

    # Sum area by watershed + crop class
    grouped = intersected.groupby(["watershed_name", "class_name"])["crop_area"].sum().reset_index()

    # Pick dominant crop per watershed
    idx = grouped.groupby("watershed_name")["crop_area"].idxmax()
    dominant = grouped.loc[idx, ["watershed_name", "class_name", "crop_area"]].copy()
    dominant.columns = ["watershed_name", "dominant_crop", "dominant_acres"]
    dominant["dominant_acres"] = dominant["dominant_acres"].round(2)

    result = watersheds[["watershed_name", "regional_basin", "watershed_acres", "geometry"]].merge(
        dominant, on="watershed_name", how="left"
    )
    result["dominant_crop"] = result["dominant_crop"].fillna("Unknown")
    result = result.to_crs(OUTPUT_CRS)
    result.to_file("task3_dominant_crop.geojson", driver="GeoJSON")
    print(f"  Written task3_dominant_crop.geojson ({len(result)} watersheds)")

def main():
    if len(sys.argv) != 3:
        print("Usage: python3 prep.py <watersheds.geojson> <crops.geojson>")
        sys.exit(1)

    ws_path, cr_path = sys.argv[1], sys.argv[2]

    print("Loading datasets...")
    watersheds = load_and_clean(ws_path)
    crops = load_and_clean(cr_path)

    task1_total_crop_area(watersheds, crops)
    task2_crop_diversity(watersheds, crops)
    task3_dominant_crop(watersheds, crops)

    print("\nAll done! Run serve_map.py on each output next.")

if __name__ == "__main__":
    main()