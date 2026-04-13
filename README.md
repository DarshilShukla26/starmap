# 🌍 StarMap Workshop — Watershed Crop Analysis
### Riverside County Agricultural GIS Pipeline

> **Competition Submission** — Darshil Shukla, Kevin Johnson, Sujith Shen  
> StarMap Workshop | UC Riverside | April 2026

---

## 📋 Overview

This project builds an end-to-end geospatial data pipeline to analyze and visualize **crop production across Riverside County watersheds**. Using GeoPandas for spatial processing and the [Starlet](https://github.com/tarlaun/starmap_workshop_tutorial) package to generate vector tiles (MVT), we produced three interactive browser-based maps — one for each competition task.

---

## 🗺️ What We Built

### Task 1 — Total Crop Area (Gradient Visualization)
> `task1.html` served at port `8765`

- Calculates total crop acreage per watershed via spatial intersection
- Gradient coloring: light yellow (low) → dark blue (high)
- **COLORADO** watershed leads with ~82,000 crop acres
- Layer toggles: Crop Area Fill | Watershed Boundaries | Watershed Labels

### Task 2 — Crop Diversity (Categorical Visualization)
> `task2.html` served at port `8766`

- 16,000+ individual crop polygons clipped to watershed boundaries
- Color-coded by `class_name` (10 distinct crop classes)
- Hover tooltip shows granular `subclass_name` (e.g. "Avocados", "Dates", "Alfalfa")
- **Per-class toggle switches** — isolate or hide any crop type interactively
- 36 unique subclasses identified across the county

### Task 3 — Dominant Crop per Watershed (Watershed-Level Insight)
> `task3.html` served at port `8767`

- Spatial join + area aggregation to find the top crop by acreage in each watershed
- Each watershed polygon colored by its dominant crop
- Key findings: COLORADO → Pasture, WHITEWATER → Truck/Nursery/Berry, SAN JACINTO VALLEY → Grain & Hay, most others → Citrus & Subtropical
- Layer toggles: Crop Fill | Watershed Boundaries | Watershed Labels (name + dominant crop)

---

## 📦 Datasets

| Dataset | Features | Key Fields |
|---|---|---|
| `riverside_watersheds_data.geojson` | 25 watersheds | `watershed_name`, `regional_basin`, `watershed_acres` |
| `riverside_crops_data.geojson` | 16,110 crop polygons | `class_name`, `subclass_name`, `acres` |

**Crop classes (10):** Citrus & Subtropical, Truck/Nursery/Berry, Idle, Pasture, Vineyards, Unclassified Fallow, Grain & Hay, Field Crops, Deciduous Fruits & Nuts, Young Perennial Fruits & Nuts

---

## 🛠️ Tech Stack

| Tool | Purpose |
|---|---|
| **GeoPandas** | Spatial joins, overlay, area computation |
| **Starlet** | MVT vector tile pyramid generation |
| **Flask** | Local tile server |
| **MapLibre GL JS** | Browser-based interactive map rendering |
| **Python 3.10+** | All scripting |

---

## 🚀 How to Replicate

### 1. Clone & Install Dependencies

```bash
git clone https://github.com/YOUR_USERNAME/starmap-watershed-competition
cd starmap-watershed-competition

pip3 install geopandas starlet flask
```

### 2. Add the Source Datasets

Place both GeoJSON files in the project root:
```
riverside_watersheds_data.geojson
riverside_crops_data.geojson
```

### 3. Run the Data Prep Script

This generates all three output GeoJSONs from the raw data:

```bash
python3 prep.py riverside_watersheds_data.geojson riverside_crops_data.geojson
```

**Outputs:**
- `task1_total_crop_area.geojson` — 25 watersheds with `total_crop_acres` and `crop_intensity` (0–1 normalized)
- `task2_crop_diversity.geojson` — 16,172 crop polygons with `class_name`, `subclass_name`, `crop_area`
- `task3_dominant_crop.geojson` — 25 watersheds with `dominant_crop` and `dominant_acres`

### 4. Build Tiles & Serve (3 Terminals)

Open three terminal tabs and run one command in each:

```bash
# Terminal 1 — Task 1: Total Crop Area
python3 serve_map.py task1_total_crop_area.geojson Task1_CropArea 8765 task1.html

# Terminal 2 — Task 2: Crop Diversity
python3 serve_map.py task2_crop_diversity.geojson Task2_Diversity 8766 task2.html

# Terminal 3 — Task 3: Dominant Crop
python3 serve_map.py task3_dominant_crop.geojson Task3_Dominant 8767 task3.html
```

### 5. Open in Browser

| Task | URL |
|---|---|
| Task 1 — Total Crop Area | http://127.0.0.1:8765 |
| Task 2 — Crop Diversity | http://127.0.0.1:8766 |
| Task 3 — Dominant Crop | http://127.0.0.1:8767 |

---

## 📁 Project Structure

```
starmap-watershed-competition/
│
├── prep.py                          # Data processing pipeline (GeoPandas)
├── serve_map.py                     # Modified Starlet server (multi-port support)
│
├── task1.html                       # Task 1 map — gradient visualization
├── task2.html                       # Task 2 map — categorical + per-class toggles
├── task3.html                       # Task 3 map — dominant crop per watershed
│
├── task1_total_crop_area.geojson    # Generated: watershed crop totals
├── task2_crop_diversity.geojson     # Generated: clipped crop polygons
├── task3_dominant_crop.geojson      # Generated: dominant crop per watershed
│
├── riverside_watersheds_data.geojson   # Source: 25 watersheds
├── riverside_crops_data.geojson        # Source: 16,110 crop polygons
│
└── datasets/                        # Auto-generated MVT tile pyramids
    ├── Task1_CropArea/mvt/
    ├── Task2_Diversity/mvt/
    └── Task3_Dominant/mvt/
```

---

## 🔬 Technical Details

### Spatial Processing (`prep.py`)

All spatial operations use **EPSG:3310 (California Albers)** — an equal-area CRS — to ensure accurate area calculations. Output is reprojected to **EPSG:4326 (WGS84)** for web compatibility.

**Task 1 pipeline:**
```
watersheds ∩ crops → sum(area) per watershed → normalize 0–1 → crop_intensity field
```

**Task 2 pipeline:**
```
watersheds ∩ crops → clip polygons → retain class_name + subclass_name → output individual features
```

**Task 3 pipeline:**
```
watersheds ∩ crops → sum(area) by (watershed, class_name) → argmax per watershed → dominant_crop field
```

### Vector Tile Generation

Starlet builds an MVT tile pyramid up to **zoom level 10** with 40 tiles per level. Each task's dataset is built independently and served on its own port.

### Modified `serve_map.py`

The original `serve_map.py` hardcoded port `8765` and only served `map.html`. Our modified version accepts:
```bash
python3 serve_map.py <geojson> <dataset_name> <port> <html_file>
```
This allows all three tasks to run simultaneously on different ports.

---

## 🏆 Bonus Features Implemented

- ✅ **Layer toggles** on all 3 maps (fill, boundaries, labels)
- ✅ **Per-class filter switches** on Task 2 (isolate individual crop types)
- ✅ **Hover tooltips** on all maps showing name, acreage, crop type, subclass
- ✅ **Watershed labels** rendered directly on the map polygons
- ✅ **Subclass-level detail** in Task 2 tooltips (36 unique subclasses)
- ✅ **Multi-port serving** — all 3 maps run simultaneously

---

## 📸 Screenshots

| Task 1 | Task 2 | Task 3 |
|---|---|---|
| Gradient by acreage | Categorical by crop class | Dominant crop per watershed |

---

## 📄 License

MIT — built on top of the [StarMap Workshop Tutorial](https://github.com/tarlaun/starmap_workshop_tutorial) by tarlaun.
