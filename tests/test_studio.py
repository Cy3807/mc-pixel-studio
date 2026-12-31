import base64
import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

SKILL = Path(__file__).resolve().parents[1] / "skills" / "mc-pixel-studio"
sys.path.insert(0, str(SKILL / "scripts"))
import studio


def example(name):
    return json.loads(
        (SKILL / "examples" / (name + ".json")).read_text(encoding="utf8")
    )


def legacy(name):
    return json.loads(
        (Path(__file__).parent / "fixtures" / "legacy32" / (name + ".json")).read_text(
            encoding="utf8"
        )
    )


class Studio(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)

    def test_invalid(self):
        for bad in [
            {"at": [0, 23, 0], "size": [1, 1, 1], "mat": "b"},
            {"at": [2, 7, 4], "size": [1, 1, 1], "mat": "b"},
            {"at": [16, 1, 4], "size": [1, 1, 1], "mat": "b"},
        ]:
            recipe = example("citrus")
            recipe["boxes"].append(bad)
            with self.assertRaises(ValueError):
                studio.build(recipe, self.out)
            self.assertEqual(list(self.out.iterdir()), [])

    def test_roundtrip(self):
        recipe = example("citrus")
        folder = studio.build(recipe, self.out)
        with self.assertRaises(ValueError):
            studio.build(recipe, self.out)
        self.assertEqual(json.loads((folder / "recipe.json").read_text()), recipe)
        bb = json.loads((folder / "model.bbmodel").read_text())
        self.assertEqual(
            base64.b64decode(bb["textures"][0]["source"].split(",")[1]),
            (folder / "atlas.png").read_bytes(),
        )
        java = json.loads((folder / "model.json").read_text())
        self.assertEqual(len(java["elements"]), len(recipe["boxes"]))
        with Image.open(folder / "atlas.png") as atlas:
            for cube, part in zip(bb["elements"], java["elements"]):
                self.assertEqual(cube["from"], part["from"])
                self.assertEqual(cube["to"], part["to"])
                self.assertEqual(set(cube["faces"]), set(studio.FACES))
                for name, face in cube["faces"].items():
                    uv = face["uv"]
                    self.assertTrue(all(0 <= n <= atlas.width for n in uv))
                    self.assertEqual(
                        [n * 16 / atlas.width for n in uv], part["faces"][name]["uv"]
                    )
                    self.assertEqual(
                        atlas.crop(tuple(uv)).getchannel("A").getextrema(), (255, 255)
                    )
        for file in ("preview.png", "back.png"):
            with Image.open(folder / file) as view:
                l, t, r, b = view.getbbox()
                self.assertTrue(0 < l < r < view.width and 0 < t < b < view.height)

    def test_replay(self):
        for file in sorted((SKILL / "examples").glob("*.json")):
            with self.subTest(name=file.stem):
                recipe = example(file.stem)
                one = studio.build(recipe, self.out / "one")
                two = studio.build(recipe, self.out / "two")
                self.assertEqual(
                    {p.name: p.read_bytes() for p in one.iterdir()},
                    {p.name: p.read_bytes() for p in two.iterdir()},
                )
                self.assertEqual(
                    (one / "prompt.txt").read_text().strip(), recipe["prompt"]
                )
                if recipe["kind"] != "model":
                    for name in (
                        ["art"]
                        if recipe["kind"] == "item"
                        else ["side", "top", "bottom"]
                    ):
                        with Image.open(one / (name + ".png")) as im:
                            self.assertEqual(im.size, (recipe["size"],) * 2)
                            self.assertEqual(
                                im.getchannel("A").getextrema(),
                                (0, 255) if name == "art" else (255, 255),
                            )

    def test_bad_textures(self):
        for name, change in [
            ("jade", {"side": ["." * 16] * 16}),
            ("jade", {"top": ["b" * 15] * 16}),
            ("dew", {"art": ["y" * 16] * 16}),
            ("dew", {"art": ["." * 16] * 7 + ["..y.......y....."] + ["." * 16] * 8}),
            ("dew", {"size": 12}),
            ("dew", {"id": "../escape"}),
            ("dew", {"outline": "?"}),
        ]:
            with self.subTest(name=name, field=next(iter(change))):
                with self.assertRaises(ValueError):
                    studio.build({**example(name), **change}, self.out)
                self.assertEqual(list(self.out.iterdir()), [])

    def test_sizes(self):
        for n in [16, 32, 64]:
            folder = self.out / str(n)
            art = ["." * n] + ["." + "y" * (n - 2) + "."] * (n - 2) + ["." * n]
            item = studio.build({**example("dew"), "art": art, "size": n}, folder)
            with Image.open(item / "art.png") as im:
                self.assertEqual(im.size, (n, n))
                self.assertEqual(im.getpixel((0, 0))[-1], 0)
                self.assertEqual(im.getpixel((1, 0))[-1], 255)
            tile = {
                "kind": "block",
                "size": n,
                "side": ["y" * n] * n,
                "id": "plain",
                "prompt": "tile",
                "palette": {"y": "ffaf00"},
            }
            block = studio.build(tile, folder)
            self.assertEqual(
                (block / "side.png").read_bytes(), (block / "bottom.png").read_bytes()
            )
            box = {"at": [0, 0, 0], "size": [1, 1, 1], "mat": "o"}
            model = studio.build(
                {**example("citrus"), "density": n, "boxes": [box]}, folder
            )
            uv = json.loads((model / "model.bbmodel").read_text())["elements"][0][
                "faces"
            ]["south"]["uv"]
            self.assertEqual(uv[2] - uv[0], n // 16)

    def test_wrong_face_size(self):
        bad = example("citrus")
        bad["boxes"][0]["faces"]["south"] = ["?"]
        with self.assertRaises(ValueError):
            studio.build(bad, self.out)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_clean_planes_and_repeating_rows(self):
        color = (81, 111, 125)
        box = {"size": [12, 12, 12], "mat": "s"}
        face = studio.surface(box, 0, {"s": color}, 1)
        self.assertEqual(set(face.crop((1, 1, 11, 11)).getdata()), {color})
        for name in ["vinyl", "relay", "court", "walnut", "vent", "tiles"]:
            self.assertLessEqual(len(example(name)["palette"]), 10)
        rows = example("vent")["side"]
        self.assertEqual(rows[0], rows[-1])
        self.assertTrue(all(r[0] == r[-1] for r in rows))

    def test_legacy_chibi_collections(self):
        self.check_collections(legacy, 32, 256)

    def test_chibi_collections(self):
        self.check_collections(example, 16, 128)

    def check_collections(self, load, density, side):
        for ids in (
            ("mousse", "float", "berry", "gingham"),
            ("courier", "postbox", "seal", "moss"),
            ("luna", "elixir", "shard", "nightfall"),
        ):
            with self.subTest(series=ids[0]):
                hero, prop, icon, tile = map(load, ids)
                self.assertEqual(icon["kind"], "item")
                self.assertEqual(tile["kind"], "block")
                self.assertEqual(icon["size"], 16)
                self.assertEqual(tile["size"], 16)
                self.assertGreaterEqual(
                    len(set(hero["palette"].values()) & set(prop["palette"].values())),
                    3,
                )
                for recipe in (hero, prop):
                    self.assertEqual(recipe["kind"], "model")
                    self.assertEqual(recipe["density"], density)
                    folder = studio.build(recipe, self.out)
                    bb = json.loads((folder / "model.bbmodel").read_text())
                    java = json.loads((folder / "model.json").read_text())
                    self.assertEqual(len(bb["elements"]), len(recipe["boxes"]))
                    self.assertEqual(len(java["elements"]), len(bb["elements"]))
                    with Image.open(folder / "atlas.png") as atlas:
                        self.assertEqual(atlas.size, (side, side))
                        for cube, part in zip(bb["elements"], java["elements"]):
                            self.assertEqual(set(cube["faces"]), set(studio.FACES))
                            for face, material in cube["faces"].items():
                                uv = material["uv"]
                                self.assertEqual(
                                    [i * 16 / side for i in uv],
                                    part["faces"][face]["uv"],
                                )
                                self.assertEqual(
                                    atlas.crop(tuple(uv)).getchannel("A").getextrema(),
                                    (255, 255),
                                )

    def test_legacy_rigs(self):
        self.check_rigs(legacy, "facets")

    def test_rigs(self):
        self.check_rigs(example, "palette")

    def check_rigs(self, load, finish):
        for name in ("mousse", "courier", "luna", "float", "postbox", "elixir"):
            with self.subTest(name=name):
                recipe = load(name)
                path = studio.build(recipe, self.out)
                bb = json.loads((path / "motion.bbmodel").read_text())
                self.assertEqual(bb["meta"]["model_format"], "free")
                self.assertEqual(
                    json.loads((path / "model.bbmodel").read_text())["meta"][
                        "model_format"
                    ],
                    "java_block",
                )
                (clip,) = bb["animations"]
                self.assertEqual(clip["loop"], "loop")
                seen = []
                groups = {}

                def check(node, seen, groups):
                    if isinstance(node, str):
                        seen.append(node)
                    else:
                        groups[node["uuid"]] = node["name"]
                        for item in node["children"]:
                            check(item, seen, groups)

                for node in bb["outliner"]:
                    check(node, seen, groups)
                self.assertCountEqual(seen, [cube["uuid"] for cube in bb["elements"]])
                self.assertEqual(
                    len(clip["animators"]), len(recipe["motion"]["groups"])
                )
                for k, a in clip["animators"].items():
                    self.assertEqual(groups[k], a["name"])
                    frames = a["keyframes"]
                    self.assertEqual(frames[0]["time"], 0)
                    self.assertEqual(frames[-1]["time"], clip["length"])
                    self.assertEqual(
                        frames[0]["data_points"], frames[-1]["data_points"]
                    )
                    self.assertTrue(
                        any(
                            f["data_points"] != frames[0]["data_points"] for f in frames
                        )
                    )
                self.assertEqual(recipe["finish"], finish)
                with Image.open(path / "atlas.png") as atlas:
                    for cube, box in zip(bb["elements"], recipe["boxes"]):
                        for key, face in cube["faces"].items():
                            im = atlas.crop(tuple(face["uv"]))
                            if finish == "palette":
                                rows = box.get("faces", {}).get(
                                    key, ["." * im.width] * im.height
                                )
                                expected = [
                                    tuple(
                                        bytes.fromhex(
                                            recipe["palette"][
                                                box["mat"] if c == "." else c
                                            ]
                                        )
                                    )
                                    for row in rows
                                    for c in row
                                ]
                                self.assertEqual(
                                    list(im.convert("RGB").getdata()), expected
                                )
                            elif min(im.size) >= 8:
                                self.assertGreaterEqual(len(set(im.getdata())), 4)

    def test_mousse_face_clearance(self):
        parts = {box["name"]: box for box in example("mousse")["boxes"]}
        head = parts["脑袋"]
        mouth = head["at"][1] + head["size"][1] - 6
        for name in ("果蒂", "草莓"):
            fruit = parts[name]
            self.assertLess(fruit["at"][1] + fruit["size"][1], mouth)

    def test_invalid_rig(self):
        for change in (
            {"parent": "missing"},
            {"parts": [0, 0]},
            {"parts": [-1]},
            {"axis": "a"},
            {"pivot": [0, "x", 0]},
            {"keys": [[0, 0], [1, 1], [4, 8]]},
            {"keys": [[0, 0], [2, 1], [2, 2], [4, 0]]},
        ):
            recipe = example("courier")
            recipe["motion"]["groups"][0].update(change)
            with self.assertRaises(ValueError):
                studio.build(recipe, self.out)
            self.assertEqual(list(self.out.iterdir()), [])

    def test_native_palette(self):
        for path in (SKILL / "examples").glob("*.json"):
            with self.subTest(name=path.stem):
                r = example(path.stem)
                self.assertEqual(r.get("density", r.get("size", 16)), 16)
                self.assertIn("16", r["prompt"])
                if path.stem not in [
                    "mousse",
                    "float",
                    "berry",
                    "gingham",
                    "courier",
                    "postbox",
                    "seal",
                    "moss",
                    "luna",
                    "elixir",
                    "shard",
                    "nightfall",
                ]:
                    continue
                self.assertLessEqual(len(r["palette"]), 10)
                allowed = {
                    tuple(bytes.fromhex(color)) for color in r["palette"].values()
                }
                out = studio.build(r, self.out)
                if r["kind"] == "model":
                    bb = json.loads((out / "motion.bbmodel").read_text())
                    for box, cube in zip(r["boxes"], bb["elements"]):
                        w, h, d = box["size"]
                        for face, (width, height) in zip(
                            studio.FACES,
                            ((w, h), (d, h), (w, h), (d, h), (w, d), (w, d)),
                        ):
                            x, y, u, v = cube["faces"][face]["uv"]
                            self.assertEqual((u - x, v - y), (width, height))
                for name in ["atlas", "art", "top", "side", "bottom"]:
                    f = out / (name + ".png")
                    if f.exists():
                        with Image.open(f) as im:
                            colors = {
                                pix[:3]
                                for pix in im.convert("RGBA").getdata()
                                if pix[3]
                            }
                            self.assertLessEqual(colors, allowed)

    def test_palette_base(self):
        box = {"size": [5, 5, 5], "mat": "g"}
        im = studio.surface(box, 0, {"g": (70, 162, 143)}, 1, palette_only=True)
        self.assertEqual(set(im.getdata()), {(70, 162, 143)})

    def test_voyage_pairs(self):
        for names in (("pilot", "plane"), ("whale", "beacon"), ("kitsune", "gate")):
            pair = list(map(example, names))
            self.assertEqual(pair[0]["palette"], pair[1]["palette"])
            for r in pair:
                with self.subTest(piece=r["id"]):
                    self.assertEqual(r["density"], 16)
                    self.assertEqual(r["finish"], "palette")
                    allowed = {tuple(bytes.fromhex(v)) for v in r["palette"].values()}
                    self.assertLessEqual(len(allowed), 20)
                    path = studio.build(r, self.out)
                    bb = json.loads((path / "motion.bbmodel").read_text())
                    self.assertEqual(bb["animations"][0]["length"], 4)
                    self.assertEqual(bb["animations"][0]["loop"], "loop")
                    self.assertGreaterEqual(len(bb["animations"][0]["animators"]), 2)
                    with Image.open(path / "atlas.png") as atlas:
                        self.assertEqual(atlas.size, (128, 128))
                        used = {pix[:3] for pix in atlas.getdata() if pix[3]}
                        self.assertLessEqual(used, allowed)
                        self.assertGreaterEqual(len(used), 12)
                        for cube, box in zip(bb["elements"], r["boxes"]):
                            w, h, d = box["size"]
                            for side, dim in zip(
                                studio.FACES,
                                [(w, h), (d, h), (w, h), (d, h), (w, d), (w, d)],
                            ):
                                face = atlas.crop(tuple(cube["faces"][side]["uv"]))
                                self.assertEqual(face.size, dim)
                                self.assertEqual(
                                    face.getchannel("A").getextrema(), (255, 255)
                                )
