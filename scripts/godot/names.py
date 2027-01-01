"""What the numbered pictures of Dumivid show, and what VVaytoyek's Chinese file and part names mean. Read off the pictures by eye. Used by clean.py and blend.py."""
import re

people = ["person with ribs", "smiling person with ribs", "skeleton"]; users = ["user", "user smiling", "user skull"]
ends = ["octagon", "smiley", "skull", *users]; arrows = ["down", "up", "left", "right", "right 2", "gear"]; marks = ["minus", "exclamation", "plus", "pause", "cross", *arrows]
things = ["crown", "home", "gamepad", "helmet", "helmet 2", "podium"]
bright = ["moon and planet", "star half", "body", "chat", "heart empty", "star empty", "heart red half", "star yellow half", "heart red", "star yellow", "heart outline", "star outline", "heart half", "heart", "heart 2", "star", "star 2", *things,
          "coin green dollar", "coin split", "coin green ring", "coin green", "coin", "exclamation sign", "question sign", "moon", "sun", "shard left", "shard right", "crystals", "paw", "forbidden", "check", "cart", "ribs", *people, *ends, "trophy", *marks]
solid = [f"{s} dark" for s in ("heart left half", "heart right half", "star right half", "star left half")] + ["heart left half", "heart right half", "star right half", "star left half", *bright[:10], "heart", "star", "heart half", "heart 2", "heart 3", "star 2", "star 3", *things,
         "coin green dollar", "coin split", "coin green ring", "coin dark", *bright[27:]]
flat = ["moon and planet", "heart", "star", *things, "coin", "exclamation sign", "question sign", "moon", "sun", "forbidden", "cart", "trophy", "gear", "star right half", "star left half", "chat", "check", *marks[:-1],
        "heart left half dark", "heart right half dark", "star right half dark", "star left half dark", "heart left half", "heart right half", "body", "heart 2", "star 2", "coin split", "shard left", "shard right", "crystals", "paw", "ribs", *people, *ends]
shapes = ["cut", "notched", "rounded", "square"]; forms = ["circle", "octagon", "square", "diamond"]
bars = [f"slider {way}{line} {n}" for way in ("vertical", "horizontal") for line in ("", " outline") for n in range(1, 5)]
both = lambda n: [f"button {s}{line}{n}" for s in shapes for line in ("", " outline")]
plates = ["corners", "shield right", "pin up", "tab tall", "tab tall 2", "tag down", "octagon wide", "bar vertical rounded", "shield", "line", "pin down", "tab thin", "tab", "bar vertical", "tag right", "octagon tall", "bar rounded", "octagon button"]
low = [f"{p} pressed" for p in plates if p != "line"]
plain = ["corner top right", "corner top left", "corner bottom right", "corner bottom left", "shield", "line", "tab thin", "tab", "bar vertical", "tag right", "octagon tall", "bar rounded", "bar rounded 2", "octagon button", "octagon button 2", *both(""), *both(" 2"), *forms,
         *[f"{f}{r}" for f in forms for r in (" 2", " ring")], "pin down", *bars]
framed = [*bars, *[f"button {s} framed" for s in shapes], *[f"button {s} outline" for s in shapes], *[f"button {s}" for s in shapes], *[f"{f} framed" for f in forms], *[f"{f} ring" for f in forms], *forms, *plates, *low]
dark = [*bars, "line thin", *[f"button {s} framed" for s in shapes], *both(""), "circle framed", "square framed", "diamond framed", *[f"{f}{r}" for f in forms for r in ("", " ring")], "octagon framed", *plates, *low]
signs = ["dice", "target", "chat", "exclamation", "question", "moon", "sun", "forbidden", "angry", "pained", "heart", "coin", "star", "obelisk", "axe", "hammer", "fire magic", "yellow orb", "purple gem", "blue gem", "green gem", "orange gem", "red gem", "blank", "swirl", "dizzy", "star eyes kiss", "gloomy", "dead"]
moods = ["kiss", "money eyes", "heart eyes", "neutral", "shocked", "surprised", "smirk", "smile", "sad"]
UI = {"icons_bright": bright, "icons_dark": [n for n in bright if n != "coin green"], "icons_default": [n for i, n in enumerate(bright) if not 4 <= i < 10 and n != "coin green"], "icons_flat_gray": flat, "icons_isometric_gray": solid, "icons_perspective_gray": solid,
      "HUD_black": plain, "HUD_white": plain, "HUD_default_bright": framed, "HUD_default_gold": framed, "HUD_default_dark": dark,
      **dict.fromkeys(("emojis_black_outline", "emojis_white_outline"), ["annoyed", "crying", *signs, *moods, "happy"]), **dict.fromkeys(("emojis_black_transparent", "emojis_white_transparent"), [*signs, "annoyed", *moods, "crying", "happy"]),
      "emojis_health_bar": [f"{style} {n}" for style in ("black", "white", "clear") for n in ("star eyes kiss", "gloomy", "dead", "annoyed", "neutral", "smile")]}
for key, count in {"icons_bright": 61, "icons_dark": 60, "icons_default": 54, "icons_flat_gray": 56, "icons_isometric_gray": 69, "HUD_black": 60, "HUD_default_bright": 75, "HUD_default_dark": 76, "emojis_black_outline": 41, "emojis_black_transparent": 41}.items():
    assert len(UI[key]) == count == len(set(UI[key])), (key, len(UI[key]), count)
SAMPLES = {"icons_flat": ["moon and planet", "cart", "chat"], "icons_isometric": ["moon and planet", "chat", "cart"], "icons_perspective": ["moon and planet", "chat", "cart"], "HUD_default": ["button", "octagon", "pin down"], "emojis": ["annoyed", "heart eyes", "smirk"]}

emblems = ["target", "axe", "obelisk", "fire magic", "dice", "hammer"]; gems = ["green triangle", "orange square", "red octagon", "yellow circle", "purple pentagon", "blue diamond"]
CARDS = {"contrast emblem": ["hammer", "dice", "fire magic", "obelisk"], "neutral emblem": ["hammer", "dice", "fire magic", "obelisk"], "crystal": ["blue diamond", "purple pentagon", "yellow circle", "red octagon", "orange square", "green triangle"],
         "key crystal": gems, "key emblem": emblems, "emblem": emblems, "rarity": [*gems, "blue star", "pink star"], "minion": ["base", "text box", "type bar", "portrait ring", "portrait glass", "ribbon gray", "ribbon blue", "gems"], "Alternate": ["green", "gray", "purple"]}

WORDS = {  # longest first when used
    "元素之力": "elemental power", "元素增幅": "elemental boost", "元素弹": "elemental bullet", "元素掌控者": "elemental master", "元素鞋": "elemental boots", "元素": "element", "吸血": "life steal", "增速鞋": "speed boots", "强心脏": "strong heart", "快速弹": "fast bullet", "愤怒": "rage",
    "枪支幻象": "gun illusion", "气量手套": "power glove", "瞄准镜": "scope", "神速鞋": "lightning speed boots", "穿透弹": "piercing bullet", "血瓶": "health potion", "追踪弹": "homing bullet", "防护罩": "shield", "反射型": "reflecting", "普通": "normal", "衰减型": "weakening",
    "水": "water", "火": "fire", "雷": "lightning", "彩": "rainbow", "金": "gold", "银": "silver",
    "围墙": "wall", "方形门": "square gate", "月洞门": "moon gate ", "匾额": "plaque ", "空窗": "open window ", "花窗": "lattice window ", "转角": "corner ", "末端": "end ", "段": " sections", "超高": "very high", "高": "high", "中": "middle", "矮": "low", "材质": "", "白": "white", "黑": "black",
    "桃木剑": "peach wood sword", "窥月剑": "moon gazing sword", "阳魂剑": "sun soul sword", "阴魄剑": "moon soul sword", "木剑": "wooden sword", "剑": "sword ", "鸡蛋": "egg", "黄": "yellow", "棕": "brown", "灰": "gray", "红": "red", "橙": "orange", "铜": "brass", "金属": "metal",
    "仔角梁由戗": "upper corner beam", "老角梁": "lower corner beam", "四角亭轴点": "pavilion", "坐凳": "bench", "垂脊": "roof ridge", "套兽": "beast head", "对联": "couplet board", "扶手": "backrest", "抹角梁": "corner tie beam", "挂落": "hanging lattice", "檐柱": "column", "檐椽": "eave rafter",
    "檐檩垫板": "eave purlin board", "牌匾": "name board", "瓦面": "roof tiles", "脑椽": "top rafter", "衬头木": "filler wood", "角云": "corner cloud", "金檩金枋": "inner purlin", "雷公柱宝顶": "roof finial", "雷公柱": "finial post", "额枋": "lintel", "飞椽": "flying rafter",
    "缝纫机": "sewing machine ", "上盖": "top cover ", "取出放置位": " taken off", "扳手": " lever", "压脚": "presser foot", "杆": " rod", "调节螺栓": " screw", "台": "platform", "侧板": " side plate", "旋转槽": " hinge", "后盖": "back cover", "底部框架": "bottom frame", "手轮": "hand wheel", "抽屉": "drawer ", "滑轨": " rail",
    "挑线杆": "thread lever", "桌腿": "table leg ", "桌面": "table top", "延长支撑杆": " support rod ", "皮带轮": "belt wheel", "皮带": "belt", "箱": "box", "洞门": " door", "绕线器": "bobbin winder", "脚踏板": "pedal", "连杆": " rod", "转轴": "axle", "送布牙": "feed dog", "针杆针头": "needle", "针距": "stitch length",
    "木柜": "wood cabinet ", "柜门锁扣": "cabinet latch", "柜门玻璃": "glass", "柜门": "cabinet door ", "玻璃门": "glass door ", "亮色组": "light set", "深色组": "dark set", "纯色组": "plain set", "石凳": "stone stool", "石桌": "stone table", "红棋": "red", "黑棋": "black",
    "兵": "soldier ", "卒": "soldier ", "士": "guard ", "帅": "general", "将": "general", "炮": "cannon ", "相": "elephant ", "象": "elephant ", "车": "chariot ", "马": "horse "}


def english(name):
    name = re.sub(r"\.00\d$", "", name)
    for zh in sorted(WORDS, key=len, reverse=True): name = name.replace(zh, f" {WORDS[zh]} ")
    name = re.sub(r"[_\-\s]+", " ", name).strip()
    assert name.isascii(), name
    return name
