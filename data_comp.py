import sys
import geopandas as gpd

EQUAL_AREA_CRS = "EPSG:3310"
OUTPUT_CRS = "EPSG:4326"


def load_and_clean(filepath):
    gdf = gpd.read_file(filepath)
    gdf = gdf.to_crs(EQUAL_AREA_CRS)
    gdf["geometry"] = gdf["geometry"].buffer(0)
    gdf = gdf[gdf.is_valid]
    return gdf


def compute_dominant_vegetation(parks, vegetation):
    print("Running spatial overlay (intersection)...")
    intersected = gpd.overlay(parks[["PARK_NAME", "geometry"]],
                              vegetation[["VEGDESC", "geometry"]],
                              how="intersection")

    intersected["overlap_area"] = intersected["geometry"].area

    print("Computing dominant vegetation per park...")
    idx = intersected.groupby("PARK_NAME")["overlap_area"].idxmax()
    dominant = intersected.loc[idx, ["PARK_NAME", "VEGDESC"]].copy()
    dominant = dominant.rename(columns={"VEGDESC": "dominant_vegetation"})

    result = parks[["PARK_NAME", "geometry"]].merge(dominant, on="PARK_NAME", how="left")
    result["dominant_vegetation"] = result["dominant_vegetation"].fillna("Unknown")

    # Add park area in square meters (computed in equal-area CRS)
    result["park_area_m2"] = result["geometry"].area

    # Normalize area to 0-1 range for heatmap weighting
    max_area = result["park_area_m2"].max()
    result["area_weight"] = (result["park_area_m2"] / max_area).round(4)

    return result


def main():
    if len(sys.argv) != 4:
        print("Usage: python3 data_comp.py <parks_geojson> <vegetation_geojson> <output_geojson>")
        sys.exit(1)

    parks_path, veg_path, output_path = sys.argv[1], sys.argv[2], sys.argv[3]

    print(f"Loading parks from: {parks_path}")
    parks = load_and_clean(parks_path)
    print(f"  {len(parks)} park features loaded")

    print(f"Loading vegetation from: {veg_path}")
    vegetation = load_and_clean(veg_path)
    print(f"  {len(vegetation)} vegetation features loaded")

    result = compute_dominant_vegetation(parks, vegetation)

    print(f"Reprojecting output to {OUTPUT_CRS}...")
    result = result.to_crs(OUTPUT_CRS)

    result = result[["PARK_NAME", "dominant_vegetation", "park_area_m2", "area_weight", "geometry"]]

    print(f"Writing output to: {output_path}")
    result.to_file(output_path, driver="GeoJSON")
    print("Done.")


if __name__ == "__main__":
    main()