"""
Map Tile Splitting, Super-Resolution Sharpening & Day/Night Palette Processor.
Takes any raw elevation/satellite map (JPG/PNG) with known geographic bounds,
produces crisp 3200x1792 full basemaps AND cropped/sharpened theater sub-tiles
(e.g., Donbas, Crimea, Right-Bank Uman, Southern Ukraine) with exact geoBounds
metadata JSON for zero-blur high-zoom wargame rendering.
"""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter, ImageOps


def sharpen_day_night(img: Image.Image, target_size=(3200, 1792), sharp_percent: int = 125):
    """Upscale with Lanczos + UnsharpMask + balanced Day/Night military palettes."""
    day = img.convert("RGB").resize(target_size, Image.Resampling.LANCZOS)
    day = day.filter(ImageFilter.UnsharpMask(radius=1.4, percent=sharp_percent, threshold=3))
    day = ImageEnhance.Color(day).enhance(0.75)
    day = ImageEnhance.Contrast(day).enhance(1.07)

    gray = ImageOps.grayscale(day)
    nr = gray.point(lambda p: int(11 + p * 0.15))
    ng = gray.point(lambda p: int(18 + p * 0.22))
    nb = gray.point(lambda p: int(32 + p * 0.33))
    night = Image.merge("RGB", (nr, ng, nb))
    night = ImageEnhance.Contrast(night).enhance(1.24)
    return day, night


def split_and_sharpen_map(
    src_path: Path,
    out_dir: Path,
    geo_bounds: dict,
    prefix: str = "ukraine",
    theaters: dict = None,
    full_size=(3200, 1792),
    tile_size=(1920, 1080),
):
    """
    Generate sharpened full day/night basemaps + regional theater tiles with exact geoBounds.
    geo_bounds: {"latN": 52.7, "latS": 44.1, "lonW": 21.5, "lonE": 40.7}
    theaters: {name: {"latN": ..., "latS": ..., "lonW": ..., "lonE": ...}}
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    src = Image.open(src_path).convert("RGB")
    sw, sh = src.size

    day_full, night_full = sharpen_day_night(src, full_size, sharp_percent=120)
    day_full.save(out_dir / f"{prefix}_day.png", optimize=True)
    night_full.save(out_dir / f"{prefix}_night.png", optimize=True)

    manifest = {
        "source": str(src_path.name),
        "full": {
            "day": f"maps/{prefix}_day.png",
            "night": f"maps/{prefix}_night.png",
            "size": list(full_size),
            "geoBounds": geo_bounds,
        },
        "tiles": {},
    }

    if theaters:
        latN, latS = geo_bounds["latN"], geo_bounds["latS"]
        lonW, lonE = geo_bounds["lonW"], geo_bounds["lonE"]
        for tname, tb in theaters.items():
            x0 = int(max(0, round((tb["lonW"] - lonW) / (lonE - lonW) * sw)))
            x1 = int(min(sw, round((tb["lonE"] - lonW) / (lonE - lonW) * sw)))
            y0 = int(max(0, round((latN - tb["latN"]) / (latN - latS) * sh)))
            y1 = int(min(sh, round((latN - tb["latS"]) / (latN - latS) * sh)))
            if x1 <= x0 or y1 <= y0:
                continue
            crop = src.crop((x0, y0, x1, y1))
            t_day, t_night = sharpen_day_night(crop, tile_size, sharp_percent=145)
            d_file = f"{prefix}_tile_{tname}_day.png"
            n_file = f"{prefix}_tile_{tname}_night.png"
            t_day.save(out_dir / d_file, optimize=True)
            t_night.save(out_dir / n_file, optimize=True)
            manifest["tiles"][tname] = {
                "day": f"maps/{d_file}",
                "night": f"maps/{n_file}",
                "size": list(tile_size),
                "geoBounds": tb,
            }

    manifest_path = out_dir / f"{prefix}_tiles_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[map_tiles] Generated full sharpened maps + {len(manifest['tiles'])} theater tiles -> {manifest_path}")
    return manifest


DEFAULT_UKRAINE_THEATERS = {
    "south_east": {"latN": 50.2, "latS": 45.8, "lonW": 32.5, "lonE": 39.8},
    "crimea":     {"latN": 47.4, "latS": 44.2, "lonW": 32.0, "lonE": 36.8},
    "uman_west":  {"latN": 50.0, "latS": 46.8, "lonW": 28.2, "lonE": 33.8},
    "donbas":     {"latN": 49.4, "latS": 46.5, "lonW": 34.8, "lonE": 39.6},
}


def main():
    parser = argparse.ArgumentParser(description="Split & sharpen a geographic basemap into crisp theater tiles.")
    parser.add_argument("--src", required=True, help="Input map image (JPG/PNG)")
    parser.add_argument("--out-dir", required=True, help="Output directory (e.g. public/maps)")
    parser.add_argument("--prefix", default="ukraine")
    parser.add_argument("--latN", type=float, default=52.7)
    parser.add_argument("--latS", type=float, default=44.1)
    parser.add_argument("--lonW", type=float, default=21.5)
    parser.add_argument("--lonE", type=float, default=40.7)
    args = parser.parse_args()

    split_and_sharpen_map(
        src_path=Path(args.src),
        out_dir=Path(args.out_dir),
        geo_bounds={"latN": args.latN, "latS": args.latS, "lonW": args.lonW, "lonE": args.lonE},
        prefix=args.prefix,
        theaters=DEFAULT_UKRAINE_THEATERS,
    )


if __name__ == "__main__":
    main()
