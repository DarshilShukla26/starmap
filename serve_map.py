#!/usr/bin/env python3
"""
serve_map.py — Starmap Workshop: Build tiles and serve the map.

Usage
-----
python3 serve_map.py <input_geojson> <dataset_name> [port] [html_file]

Examples
--------
python3 serve_map.py task1_total_crop_area.geojson Task1_CropArea 8765 task1.html
python3 serve_map.py task2_crop_diversity.geojson   Task2_Diversity 8766 task2.html
python3 serve_map.py task3_dominant_crop.geojson    Task3_Dominant  8767 task3.html
"""

import json
import sys
import threading
import time
import warnings
import webbrowser
from pathlib import Path
from tempfile import NamedTemporaryFile

import starlet
from flask import Flask, Response, abort, jsonify, send_file

warnings.filterwarnings("ignore", category=FutureWarning)

DATASET_ROOT    = Path("./datasets")
HOST            = "127.0.0.1"
DEFAULT_PORT    = 8765
BUILD_ZOOM      = 10
BUILD_THRESHOLD = 0


def _trim_position_to_xy(coords):
    if isinstance(coords, list):
        if not coords:
            return coords, False
        first = coords[0]
        if isinstance(first, (int, float)):
            trimmed = coords[:2]
            return trimmed, len(coords) != len(trimmed)
        changed = False
        out = []
        for item in coords:
            item_out, item_changed = _trim_position_to_xy(item)
            out.append(item_out)
            changed = changed or item_changed
        return out, changed
    return coords, False


def _normalize_geojson_to_xy(input_path: str) -> str:
    path = Path(input_path)
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    changed = False
    features = data.get("features")
    if isinstance(features, list):
        for feature in features:
            geom = feature.get("geometry") if isinstance(feature, dict) else None
            if not isinstance(geom, dict):
                continue
            if "coordinates" in geom:
                new_coords, coords_changed = _trim_position_to_xy(geom["coordinates"])
                if coords_changed:
                    geom["coordinates"] = new_coords
                    changed = True
            elif geom.get("type") == "GeometryCollection":
                for sub_geom in geom.get("geometries", []):
                    if isinstance(sub_geom, dict) and "coordinates" in sub_geom:
                        new_coords, coords_changed = _trim_position_to_xy(sub_geom["coordinates"])
                        if coords_changed:
                            sub_geom["coordinates"] = new_coords
                            changed = True
    if not changed:
        return input_path
    with NamedTemporaryFile(mode="w", suffix=".geojson", delete=False, encoding="utf-8") as tmp:
        json.dump(data, tmp)
    return tmp.name


def main() -> None:
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    input_data   = sys.argv[1]
    dataset_name = sys.argv[2]
    port         = int(sys.argv[3]) if len(sys.argv) > 3 else DEFAULT_PORT
    html_name    = sys.argv[4] if len(sys.argv) > 4 else "map.html"

    outdir = DATASET_ROOT / dataset_name

    input_for_build = _normalize_geojson_to_xy(input_data)
    if input_for_build != input_data:
        print("Detected 3D coordinates; using 2D-normalized GeoJSON for tile build.")

    DATASET_ROOT.mkdir(parents=True, exist_ok=True)
    print(f"Building tiles for '{dataset_name}' on port {port} ...")

    tile_result, mvt_result = starlet.build(
        input=input_for_build,
        outdir=str(outdir),
        num_tiles=40,
        zoom=BUILD_ZOOM,
        threshold=BUILD_THRESHOLD,
    )
    print(f"  rows:        {tile_result.total_rows}")
    print(f"  bbox:        {tile_result.bbox}")
    print(f"  zoom levels: {mvt_result.zoom_levels}")
    print(f"  tile count:  {mvt_result.tile_count}")

    bbox = list(tile_result.bbox) if tile_result.bbox is not None else None

    map_file = Path(__file__).resolve().parent / html_name
    if not map_file.exists():
        raise FileNotFoundError(f"{html_name} not found at {map_file}")

    app = Flask(__name__)

    @app.route("/")
    def index() -> Response:
        return Response(map_file.read_text(encoding="utf-8"), mimetype="text/html")

    @app.route(f"/{html_name}")
    def named_html() -> Response:
        return Response(map_file.read_text(encoding="utf-8"), mimetype="text/html")

    @app.route("/config.json")
    def config():
        return jsonify({
            "dataset":  dataset_name,
            "bbox":     bbox,
            "max_zoom": BUILD_ZOOM,
        })

    @app.route("/datasets/<dataset>/mvt/<int:z>/<int:x>/<int:y>.mvt")
    def serve_mvt(dataset: str, z: int, x: int, y: int):
        if z > BUILD_ZOOM:
            abort(404)
        tile_path = DATASET_ROOT / dataset / "mvt" / str(z) / str(x) / f"{y}.mvt"
        if not tile_path.exists():
            abort(404)
        return send_file(
            tile_path,
            mimetype="application/vnd.mapbox-vector-tile",
            conditional=True,
        )

    thread = threading.Thread(
        target=lambda: app.run(host=HOST, port=port, debug=False, use_reloader=False),
        daemon=True,
    )
    thread.start()
    time.sleep(1.5)

    url = f"http://{HOST}:{port}/"
    print(f"\nOpening {url}")
    webbrowser.open(url)
    print("Server running — press Ctrl+C to stop.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping.")


if __name__ == "__main__":
    main()