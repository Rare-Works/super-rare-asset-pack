"""Fish of the world by CodePawl (huggingface.co/datasets/codepawl/world-fish-glb, CC0), made after Nachat's method: the same bones and clips as in scripts/github/nachat.py.
uv run --with numpy --with pillow --with meshoptimizer python -X utf8 scripts/huggingface/worldfish.py <folder with metadata.jsonl, engine/>  [ids to try]"""
import json, re, shutil, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "scripts" / "github"))
import nachat  # noqa: E402

PAGE = "https://huggingface.co/datasets/codepawl/world-fish-glb"
# what a kind needs: "lengthCm" where the list has the length of the tiny male
MORE = {"raja_clavata": {"wings": 1}, "torpedo_marmorata": {"wings": 1}, "lophius_piscatorius": {"flat": 1, "still fins": 1}, "hippocampus_kuda": {"stands": "in the water", "tilt": 50}, "himantolophus_groenlandicus": {"lengthCm": [35, 45]}}
NAMES = {"huso_huso": "beluga sturgeon", "chimaera_monstrosa": "rabbit fish chimaera", "regalecus_glesne": "oarfish", "lophius_piscatorius": "monkfish", "opisthoproctus_soleatus": "tube-eye barreleye", "himantolophus_groenlandicus": "deep-sea anglerfish", "chauliodus_sloani": "viperfish",
    "scleropages_formosus": "gold arowana", "anoplogaster_cornuta": "fangtooth", "psychrolutes_marcidus": "blobfish", "argyropelecus_aculeatus": "deep-sea hatchetfish", "alepisaurus_ferox": "lancetfish", "istiophorus_platypterus": "sailfish", "exocoetus_volitans": "flying fish", "polyodon_spathula": "paddlefish", "perca_fluviatilis": "perch", "odonus_niger": "redtooth triggerfish"}
BROKEN = {"mobula_birostris", "chlamydoselachus_anguineus", "betta_splendens"}  # a wing cut off, folded double, fins like a balloon
HAVE = set("""balistoides_conspicillum carassius_auratus channa_argus chaetodon_auriga cheilinus_undulatus coryphaena_hippurus cyprinus_carpio danio_rerio diodon_holocanthus katsuwonus_pelamis lepomis_macrochirus micropterus_salmoides oncorhynchus_mykiss
    pagrus_major paracanthurus_hepatus paracheirodon_innesi platax_teira poecilia_reticulata pomacanthus_imperator pterois_volitans pterophyllum_scalare pygocentrus_nattereri symphysodon_aequifasciatus synchiropus_splendidus takifugu_rubripes thunnus_albacares zebrasoma_flavescens""".split())  # Nachat's own are in already
SHARKS = set("carcharodon_carcharias galeocerdo_cuvier prionace_glauca rhincodon_typus sphyrna_mokarran mitsukurina_owstoni somniosus_microcephalus heterodontus_portusjacksoni mustelus_mustelus raja_clavata torpedo_marmorata chimaera_monstrosa".split())
CLIPS = "Each swims: a skeleton and the clips swim, swim fast and idle."
CARDS = {
    "sharks-and-rays": ("Swimming Sharks and Rays", "{n} sharks and their family in real sizes: great white, tiger shark, hammerhead, blue shark, goblin shark, Greenland shark, a 10 meter whale shark, two small sharks, two rays that flap and a chimaera. " + CLIPS, ["shark", "ray", "sea", "ocean", "underwater", "animals", "animated", "rigged", "great white", "hammerhead", "whale shark", "realistic", "swimming", "danger"]),
    "deep-sea-fish": ("Swimming Deep-Sea Fish", "{n} strange fish from the dark: an anglerfish with its lamp, fangtooth, viperfish, dragonfish, barreleyes, hatchetfish, lanternfish, blobfish, a long red oarfish and a coelacanth. " + CLIPS, ["deep sea", "fish", "ocean", "underwater", "monster", "anglerfish", "abyss", "animals", "animated", "rigged", "coelacanth", "horror", "realistic", "swimming"]),
    "ocean-fish": ("Swimming Ocean Fish of the World", "{n} fish of open seas, coasts and reefs: marlin, swordfish, sailfish, an ocean sunfish, flying fish, barracuda, cod, halibut, herring, a giant grouper, a seahorse and more. " + CLIPS, ["fish", "sea", "ocean", "underwater", "fishing", "swordfish", "marlin", "sunfish", "seahorse", "reef", "animals", "animated", "rigged", "realistic", "swimming"]),
    "freshwater-fish": ("Swimming River and Lake Fish of the World", "{n} fish of rivers and lakes: pike, perch, trout, salmon, catfish, sturgeon, paddlefish, gar, lungfish, tilapia, a gold arowana and an elephantnose fish. " + CLIPS, ["fish", "river", "lake", "freshwater", "fishing", "pike", "catfish", "trout", "salmon", "sturgeon", "underwater", "animals", "animated", "rigged", "realistic", "swimming"])}
CHANGES = ["A skeleton and three clips that loop: swim, swim fast and idle. The maker's files have neither; they hold numbers for a program that bends the fish. The clips use these numbers.", "The fish look along +Z, in meters.", "About 5,000 triangles each instead of 20,000, with the picture where it was.",
    "PNG pictures, because many engines can't read WebP inside a model, and clear edges on the fins, so nothing is drawn in the wrong order."]
ONLY = {"sharks-and-rays": ["The rays lie flat and flap.", "Left out: a manta with half a wing and a folded frilled shark."],
    "deep-sea-fish": ["The anglerfish has the size of a female, the one with the lamp. The maker's list gives the size of the tiny male."],
    "ocean-fish": ["Flat fish lie flat, and the seahorse stands up.", "Left out: kinds that Nachat's packs have already."],
    "freshwater-fish": ["Left out: kinds that Nachat's packs have already, and a fighting fish with swollen fins."]}


def group(r):
    return "sharks-and-rays" if r["id"] in SHARKS else "deep-sea-fish" if r["zone"] in ("abyss", "twilight", "midnight") else "freshwater-fish" if r["zone"] == "freshwater" or r["id"] in ("oncorhynchus_nerka", "salmo_salar") else "ocean-fish"


if __name__ == "__main__":
    K = Path(sys.argv[1]); only = sys.argv[2:]; to = ROOT / ("work/fish-try" if only else "clean"); jobs = []
    for r in map(json.loads, (K / "metadata.jsonl").read_text("utf-8").splitlines()):
        if r["id"] in BROKEN | HAVE or only and r["id"] not in only: continue
        n = NAMES.get(r["id"]) or r["common"].lower().replace("'s", "s"); jobs.append((K / r["file_name"], to / f"codepawl__{group(r)}" / f"{n}.glb", {"id": r["id"], "triangles": 5000, **MORE.get(r["id"], {})}, n))
    if not only: [shutil.rmtree(to / f"codepawl__{g}", ignore_errors=True) for g in CARDS]
    with ProcessPoolExecutor(6) as ex: done = list(ex.map(nachat.one, jobs))
    print(len(done), sum(d[4] for d in done) >> 20, "MB", "see-through:", [d[0] for d in done if d[1] > .1], "triangles:", min(d[2] for d in done), max(d[2] for d in done)); assert only or len(done) == 121 - len(BROKEN | HAVE)
    for g, (title, about, tags) in ({} if only else CARDS).items():
        d = to / f"codepawl__{g}"; n = len(list(d.glob("*.glb")))
        card = {"title": title, "maker": "CodePawl", "page": PAGE, "license": "CC0", "kind": "3D models", "about": about.format(n=n), "tags": tags, "ai": "Made with AI: the maker used the method of Nachat's fish kit, in which Codex, an AI agent, generates the pictures and scripts build the models in Blender", "changes": CHANGES + ONLY[g]}
        (d / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8"); (d / "LICENSE.txt").write_text(f"{title} by CodePawl, CC0 1.0\nhttps://creativecommons.org/publicdomain/zero/1.0/\n{PAGE}\n", "utf-8"); print(g, n, len(card["about"]), sorted(f.stem for f in d.glob("*.glb")))
