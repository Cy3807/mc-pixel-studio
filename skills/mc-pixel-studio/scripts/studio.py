"""Offline compiler for block models and pixel textures."""

import argparse
import base64
import json
import re
import tempfile
import uuid
from itertools import product
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

FACES = ("south", "east", "north", "west", "up", "down")
LIGHT = (1, 0.86, 0.92, 0.94, 1.09, 0.72)
STEPS = tuple(
    (a, b, c)
    for a, b, c in product(range(-1, 2), repeat=3)
    if abs(a) + abs(b) + abs(c) == 1
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def connected(cells):
    remaining = set(cells)
    require(remaining, "empty drawing")
    queue = [remaining.pop()]
    while queue:
        p = queue.pop()
        for delta in STEPS:
            q = tuple(a + b for a, b in zip(p, delta))
            if q in remaining:
                remaining.remove(q)
                queue.append(q)
    require(not remaining, "disconnected geometry or pixels")


def shade(rgb, amount):
    return tuple(min(255, round(i * amount)) for i in rgb)


def grid(rows, colors, w, h, transparent=False):
    require(isinstance(rows, list) and len(rows) == h, f"expected {h} rows")
    for y, row in enumerate(rows):
        require(isinstance(row, str) and len(row) == w, f"row {y}: expected width {w}")
        for x, key in enumerate(row):
            if transparent and key == ".":
                continue
            require(key in colors, f"unknown color {key!r} at {x},{y}")
            yield x, y, colors[key]


def texture(recipe, colors, folder):
    size = recipe.get("size", 16)
    require(type(size) is int and size in (16, 32, 64), "size must be 16, 32 or 64")
    item = recipe["kind"] == "item"
    for face in ["art"] if item else ["side", "top", "bottom"]:
        pixels = list(
            grid(
                recipe.get(face, recipe.get("side") if not item else None),
                colors,
                size,
                size,
                item,
            )
        )
        im = Image.new("RGBA", (size, size))
        if item:
            connected((x, y, 0) for x, y, _ in pixels)
            outline = recipe.get("outline")
            if outline is not None:
                require(outline in colors, "unknown outline")
                for x, y, _ in pixels:
                    require(
                        0 < min(x, y) and max(x, y) < size - 1,
                        "leave margin for outline",
                    )
                    for a, b, c in STEPS:
                        if c == 0:
                            im.putpixel((x + a, y + b), colors[outline])
        for x, y, rgb in pixels:
            im.putpixel((x, y), rgb)
        im.save(folder / (face + ".png"))
        if item:
            preview = im
        elif face == "side":
            preview = Image.new("RGBA", (size * 3, size * 3))
            for i, j in product(range(3), repeat=2):
                preview.paste(im, (i * size, j * size))
    preview.resize((576, 576), Image.Resampling.NEAREST).save(folder / "preview.png")


def surface(box, index, colors, density, *, palette_only=False):
    w, h, d = box["size"]
    width, height = [(w, h), (d, h), (w, h), (d, h), (w, d), (w, d)][index]
    width *= density
    height *= density
    rgb = colors[box["mat"]]
    tile = Image.new("RGB", (width, height), rgb)
    if not palette_only:
        for x, y in product(range(width), range(height)):
            value = 1.0
            if height > 1:
                value += 0.105 if y == 0 else -0.13 if y == height - 1 else 0
            if width > 2:
                value += 0.045 if x == 0 else -0.065 if x == width - 1 else 0
            tile.putpixel((x, y), shade(rgb, value))
    art = box.get("faces", {}).get(FACES[index])
    if art is not None:
        for x, y, color in grid(art, colors, width, height, True):
            tile.putpixel((x, y), color)
    return tile


def corners(box):
    x, y, z = box["at"]
    w, h, d = box["size"]
    return [x, y, 16 - z - d], [x + w, y + h, 16 - z]


def validate(boxes, colors):
    require(isinstance(boxes, list) and 1 <= len(boxes) <= 128, "need 1–128 boxes")
    cells = set()
    for box in boxes:
        require(
            isinstance(box, dict)
            and set(box) <= {"name", "at", "size", "mat", "faces"},
            "unexpected box field",
        )
        for key in ("at", "size"):
            xyz = box.get(key)
            require(
                isinstance(xyz, list)
                and len(xyz) == 3
                and all(type(n) is int for n in xyz),
                f"invalid {key}",
            )
        require(box.get("mat") in colors, "unknown material")
        require(
            isinstance(box.get("faces", {}), dict)
            and set(box.get("faces", {})) <= set(FACES),
            "unknown face",
        )
        ranges = []
        for a, n, bound in zip(box["at"], box["size"], (16, 24, 16)):
            require(a >= 0 and n > 0 and a + n <= bound, "box out of range")
            ranges.append(range(a, a + n))
        volume = set(product(*ranges))
        require(not volume.intersection(cells), f"overlap at {box['at']}")
        cells.update(volume)
    connected(cells)


def render(boxes, tiles, density, turn):
    # Draw only visible texel planes. A depth sort per texel also handles interlocking shapes.
    points = []
    for box, faces in zip(boxes, tiles):
        x, y, z = (v * density for v in box["at"])
        w, h, d = (v * density for v in box["size"])
        for i in (2, 3, 4) if turn else (0, 1, 4):
            tile = faces[i]
            for u, v in product(range(tile.width), range(tile.height)):
                a, b = u + 0.5, v + 0.5
                px, py, pz = [
                    (x + a, y + h - b, z),
                    (x + w, y + h - b, z + a),
                    (x + w - a, y + h - b, z + d),
                    (x, y + h - b, z + d - a),
                    (x + a, y + h, z + d - b),
                ][i]
                if turn:
                    px, pz = -px, -pz
                points.append(
                    (
                        0.52 * px + 0.44 * py - 0.85 * pz,
                        0.85 * px + 0.52 * pz,
                        0.22 * px - 0.92 * py - 0.36 * pz,
                        i,
                        shade(tile.getpixel((u, v)), LIGHT[i]),
                    )
                )
    left, top = (min(p[j] for p in points) for j in [1, 2])
    right, bottom = (max(p[j] for p in points) for j in [1, 2])
    scale = 1040 / (max(right - left, bottom - top) + 1.5)
    canvas = Image.new("RGBA", (1152, 1152))
    draw = ImageDraw.Draw(canvas)
    for _, x, y, i, color in sorted(points):
        a, b = (0.52, -0.36) if i in (1, 3) else (0.85, 0.22)
        c, d = (0.52, -0.36) if i == 4 else (0, 0.92)
        poly = [
            (
                round(576 + (x - (right + left) / 2 + (a * s + c * t) * 0.505) * scale),
                round(576 + (y - (bottom + top) / 2 + (b * s + d * t) * 0.505) * scale),
            )
            for s, t in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ]
        draw.polygon(poly, fill=color)
    return canvas.resize((576, 576), Image.Resampling.LANCZOS)


def facets(tile):
    """Shade broad planes in connected bands, preserving the painted motifs."""
    w, h = tile.size
    if w * h < 36 or min(w, h) < 3:
        return
    for x, y in product(range(w), range(h)):
        u, v = (x + 0.5) / w, (y + 0.5) / h
        cut = 0.58 * u + 0.77 * v + 0.14 * abs(u - 0.32)
        step = sum(cut > t for t in (0.31, 0.54, 0.78, 1.01, 1.22))
        rgb = tile.getpixel((x, y))
        target = (255, 245, 210) if step < 2 else (48, 31, 81)
        t = (0.18, 0.09, 0, 0.065, 0.135, 0.20)[step]
        tile.putpixel(
            (x, y), tuple(round(a + (b - a) * t) for a, b in zip(rgb, target))
        )


def animated(recipe, bb):
    """Keep Java output static. Rig an independent Free project for Blockbench."""
    motion = recipe["motion"]

    def number(n, limit):
        return type(n) in (int, float) and -limit <= n <= limit

    def uid(path):
        return str(uuid.uuid5(uuid.NAMESPACE_URL, recipe["id"] + "/motion/" + path))

    require(isinstance(motion, dict), "invalid motion")
    length = motion.get("seconds")
    require(number(length, 60) and length > 0, "invalid duration")
    groups = motion.get("groups")
    require(isinstance(groups, list) and 1 <= len(groups) <= 64, "invalid groups")
    taken = set()
    roots = []
    bones = {}
    tracks = {}
    for spec in groups:
        require(isinstance(spec, dict), "invalid bone")
        name = spec.get("name")
        require(
            isinstance(name, str)
            and re.fullmatch(r"[a-z][a-z0-9_]{0,39}", name)
            and name not in bones,
            "invalid bone name",
        )
        pivot = spec.get("pivot")
        require(
            isinstance(pivot, list)
            and len(pivot) == 3
            and all(number(v, 48) for v in pivot),
            "invalid pivot",
        )
        indices = spec.get("parts")
        require(isinstance(indices, list) and indices, "missing parts")
        children = []
        for i in indices:
            require(
                type(i) is int and 0 <= i < len(bb["elements"]) and i not in taken,
                "invalid or duplicate part",
            )
            taken.add(i)
            children.append(bb["elements"][i]["uuid"])
        bone = {
            "name": name,
            "uuid": uid(name),
            "origin": [pivot[0], pivot[1], 16 - pivot[2]],
            "children": children,
            "rotation": [0, 0, 0],
            "export": True,
            "isOpen": False,
        }
        parent = spec.get("parent")
        if parent is None:
            roots.append(bone)
        else:
            require(isinstance(parent, str) and parent in bones, "unknown parent")
            bones[parent]["children"].append(bone)
        bones[name] = bone
        axis = spec.get("axis")
        require(axis in ("x", "y", "z", "lift"), "invalid motion axis")
        channel = "position" if axis == "lift" else "rotation"
        keys = spec.get("keys")
        require(isinstance(keys, list) and 3 <= len(keys) <= 256, "invalid key count")
        frames = []
        prev = -1
        for i, key in enumerate(keys):
            require(isinstance(key, list) and len(key) == 2, "invalid key")
            time, value = key
            require(
                number(time, length)
                and 0 <= time <= length
                and time > prev
                and number(value, 32 if axis == "lift" else 360),
                "invalid keyframe",
            )
            prev = time
            point = {"x": 0, "y": 0, "z": 0}
            # Blockbench stores X and Y rotations with inverted signs.
            point["y" if axis == "lift" else axis] = (
                -value if axis in ("x", "y") else value
            )
            frames.append(
                {
                    "uuid": uid(name + "/" + str(i)),
                    "channel": channel,
                    "time": time,
                    "interpolation": "linear",
                    "data_points": [point],
                }
            )
        require(
            keys[0][0] == 0 and keys[-1][0] == length and keys[0][1] == keys[-1][1],
            "open loop",
        )
        tracks[bone["uuid"]] = {"name": name, "type": "bone", "keyframes": frames}
    fixed = [b["uuid"] for i, b in enumerate(bb["elements"]) if i not in taken]
    if fixed:
        roots.insert(
            0,
            {
                "name": "fixed_base",
                "uuid": uid("_fixed"),
                "origin": [8, 0, 8],
                "children": fixed,
                "export": True,
                "isOpen": False,
            },
        )
    clip = {
        "uuid": uid("_clip"),
        "name": "animation." + recipe["id"] + ".idle",
        "loop": "loop",
        "length": length,
        "snapping": 100,
        "animators": tracks,
    }
    return {
        **bb,
        "meta": {**bb["meta"], "model_format": "free"},
        "outliner": roots,
        "animations": [clip],
    }


def model(recipe, colors, folder):
    boxes = recipe.get("boxes")
    validate(boxes, colors)
    density = recipe.get("density", 16)
    require(type(density) is int and density in (16, 32, 64), "invalid density")
    density //= 16
    finish = recipe.get("finish")
    require(finish in (None, "facets", "palette"), "invalid finish")
    tiles = [
        [
            surface(box, i, colors, density, palette_only=finish == "palette")
            for i in range(6)
        ]
        for box in boxes
    ]
    if finish == "facets":
        for faces in tiles:
            for tile in faces:
                facets(tile)
    side = 128 * density
    atlas = Image.new("RGBA", (side, side))
    elements, java = [], []
    x = y = line = 0
    for n, (box, faces) in enumerate(zip(boxes, tiles)):
        lo, hi = corners(box)
        ident = str(uuid.uuid5(uuid.NAMESPACE_URL, recipe["id"] + "/" + str(n)))
        cube = dict(
            name=box.get("name", str(n)),
            type="cube",
            uuid=ident,
            **{"from": lo, "to": hi},
            faces={},
            box_uv=False,
        )
        part = {"from": lo, "to": hi, "faces": {}}
        for name, tile in zip(FACES, faces):
            w, h = tile.size
            if x + w + 2 > side:
                x, y, line = 0, y + line, 0
            require(y + h + 2 <= side, "atlas full, simplify geometry")
            # Extrude the painted edge into a one-pixel gutter.
            padded = ImageOps.expand(tile, 1)
            for u in range(w + 2):
                for v in (0, h + 1):
                    padded.putpixel(
                        (u, v),
                        tile.getpixel(
                            (max(0, min(w - 1, u - 1)), 0 if v == 0 else h - 1)
                        ),
                    )
            for v in range(h):
                for u in (0, w + 1):
                    padded.putpixel(
                        (u, v + 1), tile.getpixel((0 if u == 0 else w - 1, v))
                    )
            atlas.paste(padded, (x, y))
            uv = [x + 1, y + 1, x + w + 1, y + h + 1]
            cube["faces"][name] = {"uv": uv, "texture": 0}
            part["faces"][name] = {"uv": [a * 16 / side for a in uv], "texture": "#0"}
            x += w + 2
            line = max(line, h + 2)
        elements.append(cube)
        java.append(part)
    atlas.save(folder / "atlas.png")
    data = base64.b64encode((folder / "atlas.png").read_bytes()).decode()
    bb = {
        "meta": {
            "format_version": "4.10",
            "model_format": "java_block",
            "box_uv": False,
        },
        "name": recipe["id"],
        "resolution": {"width": side, "height": side},
        "elements": elements,
        "outliner": [cube["uuid"] for cube in elements],
        "textures": [
            {
                "id": "0",
                "name": "atlas.png",
                "mode": "bitmap",
                "saved": False,
                "source": "data:image/png;base64," + data,
            }
        ],
    }
    if "motion" in recipe:
        write_json(folder / "motion.bbmodel", animated(recipe, bb))
    texture_key = "studio:item/" + recipe["id"]
    write_json(folder / "model.bbmodel", bb)
    write_json(
        folder / "model.json",
        {"textures": {"0": texture_key, "particle": "#0"}, "elements": java},
    )
    for turn, name in enumerate(["preview", "back"]):
        render(boxes, tiles, density, turn).save(folder / (name + ".png"))


def write_json(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def build(recipe, output):
    require(
        isinstance(recipe, dict)
        and re.fullmatch("[a-z][a-z0-9_-]{0,47}", recipe.get("id", "")),
        "invalid id",
    )
    kind = recipe.get("kind")
    require(kind in ("model", "item", "block"), "unknown kind")
    require(
        isinstance(recipe.get("prompt"), str) and recipe["prompt"].strip(),
        "missing prompt",
    )
    palette = recipe.get("palette")
    require(isinstance(palette, dict) and 1 <= len(palette) <= 128, "invalid palette")
    colors = {}
    for key, value in palette.items():
        require(
            len(key) == 1 and key != "." and re.fullmatch("[0-9a-fA-F]{6}", value),
            "invalid color",
        )
        colors[key] = tuple(bytes.fromhex(value))
    dest = output / recipe["id"]
    output.mkdir(parents=True, exist_ok=True)
    require(
        not dest.exists() and not dest.is_symlink(),
        f"{dest} already exists, choose another output",
    )
    with tempfile.TemporaryDirectory(dir=output) as directory:
        temp = Path(directory)
        (model if kind == "model" else texture)(recipe, colors, temp)
        write_json(temp / "recipe.json", recipe)
        (temp / "prompt.txt").write_text(recipe["prompt"] + "\n", encoding="utf-8")
        temp.rename(dest)
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipe", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        print(build(json.loads(args.recipe.read_text(encoding="utf-8")), args.output))
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))
