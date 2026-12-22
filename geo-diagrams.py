#!/usr/bin/env python3
"""Draw the geospatial Search query examples as SVG figures.

Reads each example query from modules/search/examples/ and writes one SVG per example to
modules/search/assets/images/. Run it from the repo root after changing an example:

    python geo-diagrams.py

Standard library only. A figure whose example file is not on this branch is skipped.

The coordinates are read the way the Search Service reads them:

- GeoJSON coordinate pairs, and geopoints given as arrays, are [lon, lat].
- Geopoints given as strings, as in polygon_points, are "lat,lon".
- A rectangle's top_left and bottom_right, and an Envelope's two pairs, are opposite corners
  of a box in latitude and longitude.
- A distance or Circle radius is drawn as a circle on the sphere: 1 mi is 1609.344 m, and the
  Earth's radius is 6378137 m.
- GeoJSON edges are drawn as great-circle arcs; geopoint polygon edges as straight lines.

The figures have no basemap: the query shape sits on a longitude/latitude grid, with its
corners or endpoints labeled in the notation the example uses. A shape with more than
MAX_LABELS points has only the first point of each ring or line labeled.
"""

import json
import math
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
EXAMPLES = ROOT / "modules" / "search" / "examples"
IMAGES = ROOT / "modules" / "search" / "assets" / "images"

EARTH_RADIUS_M = 6378137.0
UNITS_M = {"mi": 1609.344, "miles": 1609.344, "km": 1000.0, "kilometers": 1000.0, "m": 1.0,
           "meters": 1.0, "yd": 0.9144, "yards": 0.9144, "ft": 0.3048, "feet": 0.3048,
           "in": 0.0254, "inch": 0.0254, "cm": 0.01, "centimeters": 0.01, "mm": 0.001,
           "millimeters": 0.001, "nm": 1852.0, "nauticalmiles": 1852.0}

WIDTH = 720                      # SVG width; the height follows the shape's proportions
MARGIN = {"left": 78, "right": 24, "top": 24, "bottom": 58}
FONT = '"DejaVu Sans", Verdana, Arial, sans-serif'
MAX_LABELS = 5                   # more points than this: label the first point of each ring only

# (SVG name, example file candidates, tag or None, title, description)
FIGURES = [
    ("geo-query-distance.svg", ["query-geopoint.jsonc"], "distance",
     "Distance geopoint query",
     "A circle with a radius of {radius} around the location lon {lon}, lat {lat}."),
    ("geo-query-rectangle.svg", ["query-geopoint.jsonc"], "rectangle",
     "Rectangle geopoint query",
     "A rectangle from top_left lon {tl_lon}, lat {tl_lat} to bottom_right lon {br_lon}, "
     "lat {br_lat}."),
    ("geo-query-polygon.svg", ["query-geopoint.jsonc"], "polygon",
     "Polygon geopoint query",
     "A polygon of {n} points, each given in polygon_points as a \"latitude,longitude\" string."),
    ("geojson-query-linestring.svg", ["query-geojson.jsonc"], "linestring",
     "LineString GeoJSON query",
     "A line between {n} points, each given as [longitude, latitude]."),
    ("geojson-query-polygon.svg", ["query-geojson.jsonc"], "polygon",
     "Polygon GeoJSON query",
     "A polygon of {n} points, each given as [longitude, latitude]."),
    ("geojson-query-multilinestring.svg", ["query-geojson.jsonc"], "multilinestring",
     "MultiLineString GeoJSON query",
     "{parts} lines, each point given as [longitude, latitude]."),
    ("geojson-query-multipolygon.svg", ["query-geojson.jsonc"], "multipolygon",
     "MultiPolygon GeoJSON query",
     "{parts} polygons, each point given as [longitude, latitude]."),
    ("geojson-query-geometrycollection.svg", ["query-geojson.jsonc"], "geometrycollection",
     "GeometryCollection GeoJSON query",
     "A LineString and a MultiPolygon of {polygons} polygons, each point given as "
     "[longitude, latitude]."),
    ("geojson-query-circle.svg", ["query-geojson.jsonc"], "circle",
     "Circle GeoJSON query",
     "A circle with a radius of {radius} around the center [{lon}, {lat}]."),
    ("geojson-query-envelope.svg", ["query-geojson.jsonc"], "envelope",
     "Envelope GeoJSON query",
     "A rectangle whose top-left corner is the first pair, [{tl_lon}, {tl_lat}], and whose "
     "bottom-right corner is the second, [{br_lon}, {br_lat}]."),
    ("geojson-query-rest-polygon.svg",
     ["geospatial-search-query-geojson.sh", "geo_search/geospatial-search-query-geojson.sh"], None,
     "Polygon GeoJSON query",
     "A polygon of {n} points, each given as [longitude, latitude]."),
    ("geoshape-v2-query-polygon.svg", ["query-geoshape-v2.jsonc"], None,
     "geometry_v2 Polygon query",
     "A polygon of {n} points, each given as [longitude, latitude]."),
]


# --- reading the examples ------------------------------------------------------------------

def read_example(candidates, tag):
    for name in candidates:
        path = EXAMPLES / name
        if path.is_file():
            break
    else:
        return None, None
    text = path.read_text(encoding="utf-8")
    if tag:
        m = re.search(r"//\s*tag::%s\[\]\s*\n(.*?)//\s*end::%s\[\]" % (tag, tag), text, re.S)
        if not m:
            sys.exit(f"{path}: no tag {tag}")
        text = m.group(1)
    if path.suffix == ".sh":
        m = re.search(r"-d\s+'(.*)'", text, re.S)
        if not m:
            sys.exit(f"{path}: no -d payload")
        text = m.group(1)
    return json.loads(text)["query"], path


def lonlat(value):
    """A geopoint in any of its forms, as (lon, lat)."""
    if isinstance(value, dict):
        return float(value["lon"]), float(value["lat"])
    if isinstance(value, list):
        return float(value[0]), float(value[1])
    lat, lon = (float(v) for v in value.split(","))
    return lon, lat


def distance_m(text):
    m = re.fullmatch(r"\s*([0-9.]+)\s*([A-Za-z]*)\s*", text)
    return float(m.group(1)) * UNITS_M[m.group(2).lower() or "m"]


def fmt(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


# --- geometry ------------------------------------------------------------------------------

def to_vec(lon, lat):
    lo, la = math.radians(lon), math.radians(lat)
    return (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))


def to_lonlat(v):
    x, y, z = v
    return math.degrees(math.atan2(y, x)), math.degrees(math.atan2(z, math.hypot(x, y)))


def great_circle(a, b, steps=32):
    """Points along the great-circle arc from a to b, both (lon, lat)."""
    va, vb = to_vec(*a), to_vec(*b)
    dot = max(-1.0, min(1.0, sum(p * q for p, q in zip(va, vb))))
    omega = math.acos(dot)
    if omega < 1e-9:
        return [a, b]
    out = []
    for i in range(steps + 1):
        t = i / steps
        s1, s2 = math.sin((1 - t) * omega) / math.sin(omega), math.sin(t * omega) / math.sin(omega)
        out.append(to_lonlat(tuple(s1 * p + s2 * q for p, q in zip(va, vb))))
    # keep longitudes continuous with the start point
    return [(lon + 360 * round((a[0] - lon) / 360), lat) for lon, lat in out]


def cap(center, radius_m, steps=180):
    """The boundary of a circle of radius_m on the sphere, as (lon, lat) points."""
    lon1, lat1 = (math.radians(v) for v in center)
    d = radius_m / EARTH_RADIUS_M
    out = []
    for i in range(steps + 1):
        b = 2 * math.pi * i / steps
        lat2 = math.asin(math.sin(lat1) * math.cos(d) + math.cos(lat1) * math.sin(d) * math.cos(b))
        lon2 = lon1 + math.atan2(math.sin(b) * math.sin(d) * math.cos(lat1),
                                 math.cos(d) - math.sin(lat1) * math.sin(lat2))
        out.append((math.degrees(lon2), math.degrees(lat2)))
    return out


def path_of(points, geodesic):
    if not geodesic:
        return list(points)
    out = []
    for a, b in zip(points, points[1:]):
        out.extend(great_circle(a, b)[:-1])
    out.append(points[-1])
    return out


# --- a figure ------------------------------------------------------------------------------

class Figure:
    """A query shape: filled areas, lines, labeled points and an optional radius."""

    def __init__(self):
        self.areas, self.lines, self.points, self.radius = [], [], [], None
        self.first = []                    # the first point of each ring or line

    def bounds(self):
        pts = [p for shape in self.areas + self.lines for p in shape] + [p for p, _ in self.points]
        lons, lats = [p[0] for p in pts], [p[1] for p in pts]
        return min(lons), max(lons), min(lats), max(lats)


def build(name, q):
    """The figure for one example, and the values its description needs."""
    f, info = Figure(), {}
    if "distance" in q:                                       # geopoint distance
        c = lonlat(q["location"])
        f.areas.append(cap(c, distance_m(q["distance"])))
        f.points.append((c, notation(q["location"])))
        f.radius = (c, q["distance"])
        info.update(radius=q["distance"], lon=fmt(c[0]), lat=fmt(c[1]))
    elif "top_left" in q:                                     # geopoint rectangle
        tl, br = lonlat(q["top_left"]), lonlat(q["bottom_right"])
        right = br[0] if br[0] >= tl[0] else br[0] + 360      # crosses the antimeridian
        f.areas.append([tl, (right, tl[1]), (right, br[1]), (tl[0], br[1]), tl])
        f.points += [(tl, "top_left " + notation(q["top_left"])),
                     ((right, br[1]), "bottom_right " + notation(q["bottom_right"]))]
        info.update(tl_lon=fmt(tl[0]), tl_lat=fmt(tl[1]), br_lon=fmt(br[0]), br_lat=fmt(br[1]))
    elif "polygon_points" in q:                               # geopoint polygon
        ring = [lonlat(p) for p in q["polygon_points"]]
        f.areas.append(path_of(ring, geodesic=False))
        f.points += [(lonlat(p), notation(p)) for p in unique(q["polygon_points"])]
        f.first.append(lonlat(q["polygon_points"][0]))
        info.update(n=len(unique(q["polygon_points"])))
    else:                                                     # GeoJSON
        shape = (q.get("geometry") or q.get("geometry_v2"))["shape"]
        add_geojson(f, shape, info)
    return f, info


def notation(value):
    """A point written the way the example writes it, rounded."""
    if isinstance(value, dict):
        return "{lon: %s, lat: %s}" % (fmt(float(value["lon"])), fmt(float(value["lat"])))
    if isinstance(value, list):
        return "[%s, %s]" % (fmt(value[0]), fmt(value[1]))
    lat, lon = value.split(",")
    return '"%s,%s"' % (fmt(float(lat)), fmt(float(lon)))


def unique(seq):
    out = []
    for v in seq:
        if v not in out:
            out.append(v)
    return out


def add_geojson(f, shape, info):
    kind, coords = shape["type"].lower(), shape.get("coordinates")
    labelled = [p for p, _ in f.points]

    def label(points):
        for i, p in enumerate(points):
            pt = (float(p[0]), float(p[1]))
            if pt not in labelled:
                labelled.append(pt)
                f.points.append((pt, notation(p)))
                if i == 0 or kind in ("linestring", "multilinestring"):
                    f.first.append(pt)

    if kind == "point":
        label([coords])
    elif kind == "multipoint":
        label(coords)
    elif kind == "linestring":
        f.lines.append(path_of([tuple(p) for p in coords], geodesic=True))
        label(coords)
        info["n"] = len(coords)
    elif kind == "multilinestring":
        for line in coords:
            f.lines.append(path_of([tuple(p) for p in line], geodesic=True))
            label(line)
        info["parts"] = word(len(coords))
    elif kind == "polygon":
        for ring in coords:
            f.areas.append(path_of([tuple(p) for p in ring], geodesic=True))
            label(ring)
        info["n"] = len(unique([tuple(p) for p in coords[0]]))
    elif kind == "multipolygon":
        for poly in coords:
            for ring in poly:
                f.areas.append(path_of([tuple(p) for p in ring], geodesic=True))
                label(ring)
        info["parts"] = word(len(coords))
        info["polygons"] = word(len(coords))
    elif kind == "geometrycollection":
        for g in shape["geometries"]:
            add_geojson(f, g, info)
    elif kind == "circle":
        c = (float(coords[0]), float(coords[1]))
        f.areas.append(cap(c, distance_m(shape["radius"])))
        label([coords])
        f.radius = (c, shape["radius"])
        info.update(radius=shape["radius"], lon=fmt(c[0]), lat=fmt(c[1]))
    elif kind == "envelope":
        (tl_lon, tl_lat), (br_lon, br_lat) = coords
        f.areas.append([(tl_lon, tl_lat), (br_lon, tl_lat), (br_lon, br_lat), (tl_lon, br_lat),
                        (tl_lon, tl_lat)])
        label(coords)
        info.update(tl_lon=fmt(tl_lon), tl_lat=fmt(tl_lat), br_lon=fmt(br_lon), br_lat=fmt(br_lat))
    else:
        sys.exit(f"unknown GeoJSON type {shape['type']}")


def word(n):
    return ["no", "one", "two", "three", "four", "five", "six"][n] if n < 7 else str(n)


# --- drawing -------------------------------------------------------------------------------

def nice_step(span, target=6):
    raw = span / target
    for step in (0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.25, 0.5, 1, 2, 5, 10, 20, 30):
        if step >= raw:
            return step
    return 45


def tick(v, step):
    decimals = len(repr(float(step)).split(".")[1].rstrip("0"))
    s = f"{v:.{decimals}f}"
    if float(s) == 0:
        s = s.lstrip("-")
    return ("\u2212" + s[1:] if s.startswith("-") else s) + "\u00b0"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def render(fig, title, desc):
    lon0, lon1, lat0, lat1 = fig.bounds()
    kx = math.cos(math.radians((lat0 + lat1) / 2))          # degrees of lon to degrees of lat
    span = max((lon1 - lon0) * kx, lat1 - lat0, 1e-6)
    pad = span * 0.35
    lon0, lon1 = lon0 - pad / kx, lon1 + pad / kx
    lat0, lat1 = lat0 - pad * 0.6, lat1 + pad * 0.6
    plot_w = WIDTH - MARGIN["left"] - MARGIN["right"]
    scale = plot_w / ((lon1 - lon0) * kx)                   # pixels per degree of latitude
    plot_h = (lat1 - lat0) * scale
    if plot_h > 440:                                        # widen a tall figure sideways
        scale = 440 / (lat1 - lat0)
        extra = (plot_w / scale / kx - (lon1 - lon0)) / 2
        lon0, lon1, plot_h = lon0 - extra, lon1 + extra, 440
    if plot_h < 260:                                        # widen a flat figure vertically
        extra = (260 - plot_h) / scale / 2
        lat0, lat1, plot_h = lat0 - extra, lat1 + extra, 260
    height = round(MARGIN["top"] + plot_h + MARGIN["bottom"])

    def xy(p):
        return (MARGIN["left"] + (p[0] - lon0) * kx * scale,
                MARGIN["top"] + (lat1 - p[1]) * scale)

    left, top = MARGIN["left"], MARGIN["top"]
    right, bottom = left + plot_w, top + plot_h
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="title desc">',
        f'  <title id="title">{esc(title)}</title>',
        f'  <desc id="desc">{esc(desc)}</desc>',
        "  <style>",
        "    .query { fill: #4a86d0; fill-opacity: 0.2; stroke: #4a86d0; stroke-width: 2.5; "
        "stroke-linejoin: round; }",
        "    .line { fill: none; stroke: #4a86d0; stroke-width: 3; stroke-linecap: round; "
        "stroke-linejoin: round; }",
        "    .point { fill: #1f5fae; }",
        "    .grid { stroke: #e2e2e2; stroke-width: 1; }",
        "    .frame { fill: none; stroke: #b0b0b0; stroke-width: 1; }",
        f"    .tick {{ font-family: {FONT}; font-size: 12px; fill: #555555; }}",
        f"    .axis {{ font-family: {FONT}; font-size: 13px; fill: #333333; }}",
        f"    .label {{ font-family: {FONT}; font-size: 12px; fill: #222222; }}",
        "    .halo { stroke: #ffffff; stroke-width: 4; stroke-linejoin: round; }",
        "  </style>",
        f'  <rect x="0" y="0" width="{WIDTH}" height="{height}" fill="#ffffff"/>',
    ]

    step = nice_step(lat1 - lat0, target=5)
    lon_step = nice_step(lon1 - lon0, target=6)
    v = math.ceil(lon0 / lon_step) * lon_step
    while v <= lon1:
        x = xy((v, lat0))[0]
        out.append(f'  <line class="grid" x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{bottom:.1f}"/>')
        out.append(f'  <text class="tick" x="{x:.1f}" y="{bottom + 17:.1f}" '
                   f'text-anchor="middle">{tick(v, lon_step)}</text>')
        v += lon_step
    v = math.ceil(lat0 / step) * step
    while v <= lat1:
        y = xy((lon0, v))[1]
        out.append(f'  <line class="grid" x1="{left}" y1="{y:.1f}" x2="{right}" y2="{y:.1f}"/>')
        out.append(f'  <text class="tick" x="{left - 8}" y="{y + 4:.1f}" '
                   f'text-anchor="end">{tick(v, step)}</text>')
        v += step
    out.append(f'  <rect class="frame" x="{left}" y="{top}" width="{plot_w}" height="{plot_h:.1f}"/>')
    out.append(f'  <text class="axis" x="{left + plot_w / 2:.1f}" y="{bottom + 42:.1f}" '
               f'text-anchor="middle">longitude (lon)</text>')
    out.append(f'  <text class="axis" transform="translate(18 {top + plot_h / 2:.1f}) rotate(-90)" '
               f'text-anchor="middle">latitude (lat)</text>')

    def d(points):
        return "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in map(xy, points))

    for area in fig.areas:
        out.append(f'  <path class="query" d="{d(area)} Z"/>')
    for line in fig.lines:
        out.append(f'  <path class="line" d="{d(line)}"/>')

    if fig.radius:
        c, text = fig.radius
        cx, cy = xy(c)
        ex = max(x for x, _ in map(xy, fig.areas[-1]))
        out.append(f'  <line x1="{cx:.1f}" y1="{cy:.1f}" x2="{ex:.1f}" y2="{cy:.1f}" '
                   f'stroke="#1f5fae" stroke-width="1.5" stroke-dasharray="5 4"/>')
        out.append(f'  <text class="label" x="{(cx + ex) / 2:.1f}" y="{cy - 8:.1f}" '
                   f'text-anchor="middle">radius {esc(text)}</text>')

    # labels: outward from the shape's center, clear of the shape, each other and the frame
    pts = [xy(p) for p, _ in fig.points]
    mx = sum(x for x, _ in pts) / len(pts)
    my = sum(y for _, y in pts) / len(pts)
    for x, y in pts:
        out.append(f'  <circle class="point" cx="{x:.1f}" cy="{y:.1f}" r="4"/>')
    edges = [xy(p) for shape in fig.areas + fig.lines for p in densify(shape)] + pts
    inside = [[xy(p) for p in area] for area in fig.areas]
    labels = []                                             # (x, y, text, [(cost, ox, oy, box)])
    for (x, y), (p, text) in zip(pts, fig.points):
        if len(fig.points) > MAX_LABELS and p not in fig.first:
            continue
        w = 6.6 * len(text)
        if fig.radius and len(fig.points) == 1:             # a center: label it underneath
            cands = [(0, 20), (0, -12)]
        else:
            sx, sy = (1 if x >= mx else -1), (1 if y >= my else -1)
            cands = [(10 * sx, 18 if sy > 0 else -10), (10 * sx, -10 if sy > 0 else 18),
                     (-10 * sx, 18 if sy > 0 else -10), (-10 * sx, -10 if sy > 0 else 18),
                     (12 * sx, 4), (-12 * sx, 4), (0, 22 if sy > 0 else -14),
                     (0, -14 if sy > 0 else 22), (0, 34), (0, -26), (16 * sx, 30), (16 * sx, -22),
                     (-16 * sx, 30), (-16 * sx, -22)]
        options = []
        for rank, (ox, oy) in enumerate(cands):
            bx = x - w / 2 if ox == 0 else (x + ox if ox > 0 else x + ox - w)
            box = (bx - 2, y + oy - 12, bx + w + 2, y + oy + 4)
            cost = (40 * sum(1 for ex, ey in edges if hit(box, ex, ey))
                    + 10 * sum(1 for ring in inside if contains(ring, (box[0] + box[2]) / 2,
                                                                 (box[1] + box[3]) / 2))
                    + outside(box, left, top, right, bottom) + rank + (8 if abs(oy) > 25 else 0))
            options.append((cost, ox, oy, box))
        labels.append((x, y, text, options))

    # each label takes its best place given the others; a few rounds settle crowded ones
    chosen = [min(opts) for *_, opts in labels]
    for _ in range(4):
        for i, (*_, opts) in enumerate(labels):
            others = [c[3] for j, c in enumerate(chosen) if j != i]
            chosen[i] = min(opts, key=lambda o: o[0] + 4 * sum(
                overlap(o[3], (b[0] - 8, b[1] - 8, b[2] + 8, b[3] + 8)) for b in others))
    for (x, y, text, _), (_, ox, oy, _) in zip(labels, chosen):
        anchor = "middle" if ox == 0 else ("start" if ox > 0 else "end")
        out.append(f'  <text class="label halo" x="{x + ox:.1f}" y="{y + oy:.1f}" '
                   f'text-anchor="{anchor}">{esc(text)}</text>')
        out.append(f'  <text class="label" x="{x + ox:.1f}" y="{y + oy:.1f}" '
                   f'text-anchor="{anchor}">{esc(text)}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def densify(points, steps=12):
    out = []
    for a, b in zip(points, points[1:]):
        out += [(a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps)
                for i in range(steps)]
    return out + list(points[-1:])


def hit(box, x, y):
    return box[0] - 3 <= x <= box[2] + 3 and box[1] - 3 <= y <= box[3] + 3


def contains(ring, x, y):
    """Even-odd test, in pixels."""
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def overlap(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return max(0, w) * max(0, h)


def outside(box, left, top, right, bottom):
    return 1000 * (max(0, left - box[0]) + max(0, box[2] - right) +
                   max(0, top - box[1]) + max(0, box[3] - bottom))


# The REST and Web Console examples reuse the distance figure: they must run the same query.
SAME_AS_DISTANCE = ["geospatial-search-query.jsonc", "geo_search/geospatial-search-query.jsonc",
                    "geospatial-search-query.sh", "geo_search/geospatial-search-query.sh"]


def check_shared():
    ref, _ = read_example(["query-geopoint.jsonc"], "distance")
    for name in SAME_AS_DISTANCE:
        q, path = read_example([name], None)
        if q is not None and (lonlat(q["location"]) != lonlat(ref["location"])
                              or q["distance"] != ref["distance"]):
            sys.exit(f"{path.relative_to(ROOT).as_posix()} no longer matches the distance tag of "
                     "query-geopoint.jsonc, so geo-query-distance.svg does not show it: "
                     "give it a figure of its own")


def main():
    IMAGES.mkdir(parents=True, exist_ok=True)
    check_shared()
    for name, candidates, tag, title, desc in FIGURES:
        q, path = read_example(candidates, tag)
        if q is None:
            print(f"  skip  {name}: no {' or '.join(candidates)} on this branch")
            continue
        fig, info = build(name, q)
        text = desc.format(**info)
        svg = render(fig, title, text[0].upper() + text[1:])
        (IMAGES / name).write_text(svg, encoding="utf-8", newline="\n")
        print(f"  wrote {name}  from {path.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
