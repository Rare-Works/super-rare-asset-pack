"""527 things for a home from Scandi Home Low-Poly by Tao (huggingface.co/datasets/TuTao/scandi-home-lowpoly), in seven packs.
uv run --with numpy python -X utf8 scripts/huggingface/scandi.py <folder with models/, metadata.jsonl>

The maker's models are made of up to 67 parts. Here each model is one mesh with one part for each color, so a furnished room draws about three times as fast."""
import json, shutil, struct, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]; PAGE = "https://huggingface.co/datasets/TuTao/scandi-home-lowpoly"
NAMES = {"sofa_3seat": "sofa", "loveseat_2seat": "loveseat", "bed": "double bed", "blackboard_easle": "blackboard easel", "desk_chair": "desk and office chair", "monitor_keyboard": "monitor and keyboard", "piano_upright": "upright piano", "timer_kitchen": "kitchen timer",
    "bar_stool_back": "bar stool with back", "globe_decorative": "decorative globe", "bowl_decorative": "decorative bowl", "table_lamp_ceramic": "ceramic table lamp", "table_lamp_adjustable": "adjustable table lamp", "floor_lamp_arc": "arc floor lamp",
    "floor_lamp_tripod_shade": "tripod floor lamp", "sculpture_abstract": "abstract sculpture", "clock_mantel": "mantel clock", "tray_ottoman": "ottoman tray", "lantern_metal": "metal lantern", "spotlight_floor": "floor spotlight", "chandelier_small": "small chandelier",
    "wall_mirror_round": "round wall mirror", "wall_shelf_floating": "floating wall shelf", "wall_hanging_macrame": "macrame wall hanging", "airer_wing": "winged clothes airer", "ac_outdoor_unit": "air conditioner outdoor unit", "umbrella_rack_long": "long umbrella rack",
    "bookshelf_low": "low bookshelf", "ladder_extension": "extension ladder", "pegboard_tools": "pegboard with tools", "gate_garden": "garden gate", "greenhouse_mini": "small greenhouse", "trampoline_small": "small trampoline", "floor_vase_tall": "tall floor vase",
    "changing_dresser": "changing table with drawers", "bathroom_stool_padded": "padded bathroom stool", "clothes_hamper_lidded": "clothes hamper with lid", "potted_monstera": "monstera in a pot", "potted_olive_tree": "olive tree in a pot", "pullout_larder": "pull-out larder",
    "full_length_mirror_frame": "full length mirror", "string_lights_pole": "string lights on poles", "side_table_outdoor": "outdoor side table", "base_drawer_unit": "kitchen base unit with drawers", "sink_cabinet": "kitchen sink", "log_holder": "firewood holder", "vice": "bench vice", "toy_kitchen": "toy kitchen", "lego_table": "building brick table", "l_desk": "corner desk", "mortar_pestle": "mortar and pestle", "salt_pepper_mills": "salt and pepper mills", "oil_vinegar_set": "oil and vinegar bottles", "broom_dustpan": "broom and dustpan", "dustpan_brush": "dustpan and brush", "mop_bucket": "mop and bucket", "washer_dryer_stack": "washer and dryer stack", "webcam_mic_kit": "webcam and microphone", "carafe_glasses": "carafe with glasses", "table_runner_set": "table runner with dishes", "night_light": "bunny night light", "toy_drum": "toy drum set", "blinds_set": "window blinds", "task_lamp_clamp": "clamp desk lamp", "guitar_stand": "guitar on a stand", "bike_rack": "bike on a rack", "tire_rack": "rack with tires", "ski_rack": "rack with skis", "boot_tray": "boots on a tray", "ironing_board": "ironing board with iron", "breaker_shelf": "garage shelf with cans", "ups_battery": "backup battery", "neon_sign": "neon sign home", "headset_stand": "headset on a stand", "tv_console": "tv on a console", "coffee_tray": "tray with coffee cup", "safe_box": "safe", "lazy_susan_dining": "big lazy susan", "compost_bin_garden": "garden compost bin"}
ENDS = {"kids": "kids ", "outdoor": "outdoor ", "bedroom": "", "kitchen": "", "office": "", "dining": "", "garden": "garden "}  # a room at the end of a name goes to the front, or away
# pack: (title, about, tags, {the maker's rooms: folder})
PACKS = {
    "living-room": ("Scandinavian Living Room", "{n} low-poly models in light wood and beige: sofas, armchairs, tables, shelves, a fireplace, stove, piano, record player and TV things, 17 lamps, and decoration such as vases, books, mirrors, a chess set, clocks and plants.",
        ["living room", "furniture", "sofa", "couch", "armchair", "chair", "coffee table", "shelf", "bookshelf", "fireplace", "lamp", "vase", "books", "piano", "mirror", "decoration", "interior", "house", "low poly", "scandinavian"], {"living": "living room", "decor": "decoration", "lighting": "lamps"}),
    "kitchen": ("Scandinavian Kitchen and Dining Room", "{n} low-poly models: fridges, cookers, a sink, cabinets, an island, about 30 small machines such as a toaster, kettle, mixer and espresso machine, pots, pans, tools and jars, and dining tables, chairs, plates and serving dishes.",
        ["kitchen", "dining room", "furniture", "fridge", "oven", "stove", "sink", "cabinet", "toaster", "kettle", "pan", "pot", "plates", "table", "chair", "appliance", "cooking", "interior", "low poly", "scandinavian"], {"kitchen": "kitchen", "kitchen_small": "small machines", "small_appliances": "small machines", "dining": "dining room"}),
    "bedroom-and-bathroom": ("Scandinavian Bedroom and Bathroom", "{n} low-poly models: beds, a wardrobe, dressers, nightstands, mirrors, lamps, clothes rails and baskets, and toilets, baths, showers, washbasins, towels, cabinets and small things for the bathroom shelf.",
        ["bedroom", "bathroom", "furniture", "bed", "wardrobe", "dresser", "nightstand", "mirror", "toilet", "bathtub", "shower", "sink", "towel", "laundry basket", "alarm clock", "interior", "house", "low poly", "scandinavian"], {"bedroom": "bedroom", "bathroom": "bathroom"}),
    "office": ("Scandinavian Home Office", "{n} low-poly models for a study or a small office: desks, chairs, shelves, a filing cabinet, safe and whiteboard, a laptop, computer, monitor, printers, scanner and shredder, and things on the desk such as a pen cup, stapler and calendar.",
        ["office", "study", "furniture", "desk", "office chair", "chair", "computer", "laptop", "monitor", "printer", "shelf", "filing cabinet", "safe", "whiteboard", "lamp", "globe", "stationery", "interior", "low poly", "scandinavian"], {"study": "study", "office": "office"}),
    "laundry-and-hall": ("Scandinavian Laundry Room and Hallway", "{n} low-poly models: washing machines, dryers, irons, ironing boards, clothes racks, vacuum cleaners, mops and brooms, a sewing machine, and for the hallway coat stands, shoe cabinets, benches, umbrella stands and a doormat.",
        ["laundry", "hallway", "cleaning", "washing machine", "dryer", "ironing board", "iron", "vacuum cleaner", "mop", "broom", "bucket", "sewing machine", "coat stand", "shoe rack", "umbrella", "doormat", "interior", "house", "low poly", "scandinavian"], {"entry_laundry": "laundry and hallway", "laundry": "laundry and hallway"}),
    "kids-room": ("Scandinavian Kids Room", "{n} low-poly models for a child's room: cribs, bunk bed, small desks and chairs, toy shelves, a play tent, stroller and high chair, and toys: teddy bear, train, cars, dinosaurs, dollhouse, toy kitchen, rocking horse, drum, scooter and bike.",
        ["kids", "children", "baby", "nursery", "toy", "toys", "teddy bear", "toy train", "dollhouse", "rocking horse", "crib", "bunk bed", "stroller", "high chair", "play tent", "blocks", "furniture", "interior", "low poly", "scandinavian"], {"kids": "kids room"}),
    "garden-and-garage": ("Scandinavian Garden and Garage", "{n} low-poly models: garden chairs, tables, parasols, grills, a fire pit, swings, a pool, greenhouse, mowers and garden tools, fence and gate, and for the garage a workbench, tool chests, drills, saws, ladders, shelves, a generator and tires.",
        ["garden", "garage", "outdoor", "patio", "furniture", "bbq", "grill", "fire pit", "swing", "greenhouse", "lawn mower", "wheelbarrow", "fence", "workbench", "tools", "toolbox", "ladder", "generator", "low poly", "scandinavian"], {"balcony_outdoor": "garden", "outdoor": "garden", "garage": "garage"})}


def name(n):
    if n in NAMES: return NAMES[n]
    *front, end = n.split("_")
    return (ENDS[end] + " ".join(front) if front and end in ENDS else n.replace("_", " ")).strip()


def place(n):
    x, y, z, w = n.get("rotation", (0, 0, 0, 1)); m = np.eye(4); m[:3, 3] = n.get("translation", (0, 0, 0))
    m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get("scale", (1, 1, 1)))
    assert "matrix" not in n; return m


def joined(data, title):
    """The same model as one mesh, with one part for each material."""
    at = struct.unpack("<I", data[12:16])[0]; doc, body, parts = json.loads(data[20:20 + at]), data[28 + at:], {}
    assert not doc.get("images") and not doc.get("animations") and not doc.get("skins")
    def read(i):
        a = doc["accessors"][i]; v = doc["bufferViews"][a["bufferView"]]; assert "byteStride" not in v and "sparse" not in a
        kind, wide = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a["componentType"]], {"SCALAR": 1, "VEC3": 3}[a["type"]]
        return np.frombuffer(body, kind, a["count"] * wide, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, wide)
    def walk(i, m):
        n = doc["nodes"][i]; m = m @ place(n)
        for p in doc["meshes"][n["mesh"]]["primitives"] if "mesh" in n else ():
            assert p.get("mode", 4) == 4 and set(p["attributes"]) == {"POSITION", "NORMAL"}; normal = read(p["attributes"]["NORMAL"]) @ np.linalg.inv(m[:3, :3]); tri = read(p["indices"]).reshape(-1, 3).astype(np.uint32)
            if np.linalg.det(m[:3, :3]) < 0: tri = tri[:, ::-1]
            parts.setdefault(p["material"], []).append((read(p["attributes"]["POSITION"]) @ m[:3, :3].T + m[:3, 3], normal / np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9), tri))
        for c in n.get("children", ()): walk(c, m)
    for i in doc["scenes"][0]["nodes"]: walk(i, np.eye(4))
    out, views, accessors, prims = b"", [], [], []
    def add(a, kind, target, **more):
        nonlocal out
        out += b"\0" * (-len(out) % 4); views.append({"buffer": 0, "byteOffset": len(out), "byteLength": a.nbytes, "target": target}); out += a.tobytes()
        accessors.append({"bufferView": len(views) - 1, "componentType": {np.dtype(np.float32): 5126, np.dtype(np.uint16): 5123, np.dtype(np.uint32): 5125}[a.dtype], "count": a.size if kind == "SCALAR" else len(a), "type": kind, **more}); return len(accessors) - 1
    for new, (_, those) in enumerate(sorted(parts.items())):
        p, n = (np.concatenate([t[k] for t in those]).astype(np.float32) for k in (0, 1)); starts = np.cumsum([0, *(len(t[0]) for t in those)]); tri = np.concatenate([t[2] + s for t, s in zip(those, starts)]).astype(np.uint16 if len(p) < 65535 else np.uint32)
        prims.append({"attributes": {"POSITION": add(p, "VEC3", 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), "NORMAL": add(n, "VEC3", 34962)}, "indices": add(tri.reshape(-1), "SCALAR", 34963), "material": new})
    out += b"\0" * (-len(out) % 4)
    new = {"asset": {"version": "2.0", "generator": "super-rare-asset-pack", "copyright": "Tao / Low Poly Builder, CC-BY 4.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": title}], "meshes": [{"name": title, "primitives": prims}],
        "materials": [doc["materials"][i] for i in sorted(parts)], "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(out)}], **{k: doc[k] for k in ("extensionsUsed",) if k in doc}}
    text = json.dumps(new, separators=(",", ":")).encode(); text += b" " * (-len(text) % 4)
    return struct.pack("<4sIIII", b"glTF", 2, 28 + len(text) + len(out), len(text), 0x4E4F534A) + text + struct.pack("<II", len(out), 0x004E4942) + out, sum(len(m["primitives"]) * 1 for n in doc["nodes"] if "mesh" in n for m in [doc["meshes"][n["mesh"]]]), len(prims)


NOT_THERE = {"blanket_ladder", "chest_of_drawers_tall", "king_bed", "walk_in_shelf", "wardrobe_sliding"}  # in the maker's list, but not in the repo on 2027-01-01


if __name__ == "__main__":
    where = Path(sys.argv[1]); items = [json.loads(l) for l in (where / "metadata.jsonl").read_text("utf-8").splitlines()]; gone = {i["name"] for i in items if not (where / i["files"]["glb"]).exists()}; total = [0, 0, 0]
    assert gone <= NOT_THERE, f"missing from the download: {sorted(gone - NOT_THERE)}"; print("not in the maker's repo yet:", sorted(gone)); items = [i for i in items if i["name"] not in gone]
    for pack, (title, about, tags, rooms) in PACKS.items():
        to = ROOT / "clean" / f"tao__{pack}"; shutil.rmtree(to, ignore_errors=True); seen = set()
        for i in (i for i in items if i["room"] in rooms):
            n = name(i["name"]); f = to / rooms[i["room"]] / f"{n}.glb"; assert n not in seen, n; seen.add(n); f.parent.mkdir(parents=True, exist_ok=True)
            data, before, after = joined((where / i["files"]["glb"]).read_bytes(), n); f.write_bytes(data); total = [total[0] + 1, total[1] + before, total[2] + after]
        card = {"title": title, "maker": "Tao", "page": PAGE, "license": "CC-BY 4.0", "kind": "3D models", "about": about.format(n=len(seen)), "tags": tags, "ai": "The maker doesn't mention AI",
            "credit": f"{title} (part of Scandi Home Low-Poly) by Tao / Low Poly Builder, CC-BY 4.0, {PAGE}", "asks": "Credit is needed: use the line above.",
            "changes": ["Each model is one mesh with one part for each color, instead of up to 67 parts, so a room full of them draws about three times as fast. The maker's page has the models with separate parts.", "Plain names, sorted by room.",
                "The colors keep the maker's names, such as wood_light and fabric_main: change one color in your game and all the furniture changes with it."]}
        (to / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8")
        (to / "LICENSE.txt").write_text(f"{title} by Tao / Low Poly Builder, CC-BY 4.0\nhttps://creativecommons.org/licenses/by/4.0/\n{PAGE}\nChanged for games by Rare Works: parts joined, files renamed.\n", "utf-8")
        print(pack, len(seen), len(card["about"]), len(tags), sorted(seen), flush=True)
    print("models, parts before, parts now:", total); assert total[0] == len(items)
