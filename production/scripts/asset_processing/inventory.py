"""Stage A: build the asset inventory (all 36 images inspected at full available resolution).
Computed: sha256, decoded dimensions, zip-duplicate check, palette (k-means), light direction, mean luminance.
Authored: role, characters, composition/background, narrative purpose, animation opportunities, continuity."""
import os, sys, json, hashlib, zipfile
import numpy as np, cv2
import pillow_avif  # noqa
from PIL import Image
Image.MAX_IMAGE_PIPS = None
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from story import SHOTS

O = "/app/production/assets/originals"
meta = json.load(open(f"{O}/metadata.json"))
zf = zipfile.ZipFile(f"{O}/gallery-36-items-2026-12-10.zip")
zhash = {os.path.basename(n): hashlib.sha256(zf.read(n)).hexdigest() for n in zf.namelist() if n.startswith("images/")}
shot_of = {}
for s in SHOTS:
    for a in s["assets"]:
        shot_of.setdefault(a, []).append(s["id"])

# slug -> (roles, characters, composition/background, narrative purpose, animation opportunities, continuity)
R = {
    "moon-over-the-sleeping-city": ("پانورامای توالی + پس‌زمینه", "—", "پانوراما ۲.۷:۱، برج‌های چندطبقه، دود آبی", "آغاز توالی آتش؛ آرام‌ترین قاب", "دود، جرقه، آتش‌های کوچک، تپش ماه", "۱ از ۶ — هندسه‌ی دوربین مشترک"),
    "one-window-lit": ("پانورامای توالی", "—", "همان نما، پنجره‌ی روشن برج راست", "آتش از درون خانه‌ها", "ظهور نور پنجره، دود", "۲ از ۶ — هم‌تراز با ۱"),
    "flames-climb-the-pagoda": ("پانورامای توالی", "—", "آتش از طبقات پایین بالا می‌رود", "گسترش آتش", "شعله‌ی تک‌تک، دود ضخیم", "۳ از ۶"),
    "burning-from-within": ("پانورامای توالی", "—", "ساختمان راست از درون شعله‌ور", "اوج‌گیری", "جرقه، پنجره‌های روشن", "۴ از ۶"),
    "columns-of-smoke": ("پانورامای توالی", "—", "ستون‌های دود، ماه محو", "اوج آتش", "دود عمودی، ماه در دود", "۵ از ۶"),
    "the-city-consumed": ("پانورامای توالی", "—", "پیش‌زمینه در حال فروریختن", "قاب پایانی توالی", "ذرات نور، فروریزش", "۶ از ۶"),
    "13-burning-city-companions": ("کی‌فریم، مرجع شخصیت", "پسر + دختر (پشت، نیم‌رخ)", "توروی شکسته چپ، شهر سوزان", "پایان فصل ۳: سوگ و تصمیم", "مو، پرچم، شعله، چرخش سر", "هم‌خانواده‌ی ۰۵-burning-castle"),
    "05-burning-castle": ("کی‌فریم، مرجع شخصیت", "پسر + دختر (ترس/حیرت)", "پیش‌زمینه‌ی سیاه، معبدهای در آتش", "پسر و دختر در برابر شهر", "مو، شنل، شعله", "هم‌ترکیب با ۱۳"),
    "04-the-red-eyed-entity": ("کی‌فریم، مرجع آنتاگونیست", "موجود چشم‌سرخ (لبخند دندان‌دار)", "کلوزآپ، کوه سرخ", "تجسم تهدید", "سر، چشم‌ها، مو، زوائد", "مرتبط با 08 و giant-hand (همان موجود)"),
    "girl-in-tears": ("مرجع حالت چهره، کی‌فریم", "دختر", "کلوزآپ پانورامیک، آتش پشت", "بازی عاطفی", "اشک، پلک، دهان، مو", "هم‌نور با final-close-up-girl"),
    "the-giant-hand": ("کی‌فریم", "موجود + دست غول‌آسا", "پرسپکتیو دست در پیش‌زمینه", "تهدید و بلعیده‌شدن", "نزدیک‌شدن دست، آوار", "همان موجود 04"),
    "final-close-up-girl": ("مرجع حالت چهره", "دختر", "کلوزآپ، جهت مو در حرکت", "واکنش", "اشک، مو، نفس", "جفت final-close-up-boy"),
    "frame-013": ("کی‌فریم اکشن", "پسر", "دست دراز به راست، معبد دود‌آلود", "نجات", "عقب‌کشیدن→پرتاب", "rescue-02-01 (آرشیو P7)"),
    "01-reaching-through-the-rift": ("کی‌فریم", "دو سایه (پسر + دختر)", "گرداب سرخ، افق سیاه", "نقطه‌ی صفر", "گرداب، دست", "اول فصل ۱"),
    "03-pulled-into-the-void": ("کی‌فریم", "دختر", "گرداب، دست پیش‌زمینه", "جدایی", "گرداب، مو، دست", "پس از 01"),
    "final-close-up-boy": ("مرجع حالت چهره", "پسر", "کلوزآپ، آتش پشت", "واکنش نهایی", "اشک، نفس", "جفت girl"),
    "02-system-awakening": ("کی‌فریم", "پسر (چشم گلیچ)", "پس‌زمینه‌ی سیاه", "بیداری", "رگه‌ها، گلیچ", "پس از 03"),
    "frame-031": ("گرافیک رابط", "—", "کارت هشدار", "«SYSTEM INITIALIZING…»", "گلیچ، تایپ", "quest-03-01"),
    "frame-012": ("کی‌فریم/رابط", "پسر نیم‌رخ", "ابر خاکستری", "بیداری قدرت", "چشم، ابر", "quest-03-02"),
    "frame-032": ("گرافیک رابط", "سیلوئت پسر", "کادر هشدار", "«SAVE HER…»", "تایپ", "quest-03-03"),
    "frame-033": ("کی‌فریم", "جنگاور شنل‌دار", "ماه سرخ، دژ", "آستانه‌ی حرکت", "شنل، مه", "rescue-03-01"),
    "08-hidden-in-the-shadows": ("کی‌فریم", "پوشیده (چشم)", "تیغه‌های مو، انعکاس معبد", "تعقیب", "مردمک، پلک", "فصل ۲"),
    "12-approach-to-the-fortress": ("پس‌زمینه", "سامورایی", "صخره، درفش‌ها", "ورود به قلمرو دشمن", "درفش، مه", "فصل ۳"),
    "11-katana-and-the-castle": ("پس‌زمینه/کی‌فریم", "جنگاور (دست)", "تیغه خط راهنما", "هدف", "درخشش تیغه", "فصل ۳"),
    "07-bridge-to-the-moon": ("پس‌زمینه", "سامورایی کلاه‌دار", "پل چوبی به ماه", "سفر", "مه، قدم", "فصل ۲"),
    "06-samurai-chase-sequence": ("شیت انیمیشن (۲۲ ژست)", "سامورایی", "۳ ردیف سیلوئت", "نقشه‌ی حرکت", "استخراج ژست", "مرجع S12"),
    "10-lone-warrior-and-patrol": ("پس‌زمینه/کی‌فریم", "سامورایی + ۳ سرباز", "سطح آب بازتابنده", "تنش پیش از حمله", "بازتاب، پرچم", "فصل ۳"),
    "hunter-walking-toward-patrol": ("کی‌فریم", "رونین", "از پشت شانه", "شکارچی", "شنل، آب", "فصل ۴ شروع"),
    "first-lunge": ("مرجع اکشن", "رونین", "لانج + پاشش", "حمله", "پاشش، خط سرعت", "پس از hunter"),
    "low-stance-blade-arc": ("مرجع اکشن", "رونین", "قوس افقی تیغه", "ضربه", "رد شمشیر", "پس از lunge"),
    "09-clash-under-the-moon": ("کی‌فریم", "دو سامورایی", "دریاچه‌ی کم‌عمق", "برخورد", "جرقه، ریپل", "فصل ۳"),
    "blades-meeting": ("مرجع اکشن", "رونین + سرباز", "برخورد تیغه‌ها", "اوج", "جرقه، گلبرگ", "فصل ۴"),
    "leaping-strike": ("مرجع اکشن", "سرباز در هوا", "توروی و ماه", "ضربه‌ی هوایی", "جهش", "فصل ۴"),
    "full-moon-slash": ("مرجع اکشن، کی‌فریم", "رونین + سرباز", "دایره‌ی نور هم‌مرکز ماه", "اوج نبرد", "رد دایره‌ای", "فصل ۴"),
    "walking-past-the-torii": ("کی‌فریم، شروع و شات ۳۵", "رونین", "توروی، افرا، ماه", "آغاز و بازگشت", "قدم، شنل", "دو بار استفاده"),
    "aftermath-lone-stand": ("کی‌فریم", "رونین", "سربازان افتاده، مه", "سکوت", "چکه، ریپل", "پایان"),
}


def palette(im, k=4):
    s = cv2.resize(im, (96, 54), interpolation=cv2.INTER_AREA).reshape(-1, 3).astype(np.float32)
    _, lab, cen = cv2.kmeans(s, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 3, cv2.KMEANS_PP_CENTERS)
    cnt = np.bincount(lab.ravel(), minlength=k)
    order = np.argsort(-cnt)
    return ["#%02x%02x%02x" % tuple(int(v) for v in cen[i][::-1]) for i in order]


def light_dir(g):
    h, w = g.shape
    ys, xs = np.mgrid[0:h, 0:w]
    wgt = np.clip(g.astype(np.float32) - np.percentile(g, 92), 0, None)
    if wgt.sum() < 1:
        return "پراکنده"
    cx, cy = (xs * wgt).sum() / wgt.sum() / w, (ys * wgt).sum() / wgt.sum() / h
    return f"{'راست' if cx > .6 else 'چپ' if cx < .4 else 'مرکز'}-{'بالا' if cy < .4 else 'پایین' if cy > .6 else 'میانه'}"


inv = []
for it in meta["images"]:
    fn = os.path.basename(it["zip_file"]).replace(".webp", "")
    cands = [f for f in os.listdir(f"{O}/images") if f.split(".")[0].split("-", 1)[1] == it["slug"] or f.rsplit(".", 1)[0].endswith(it["slug"])]
    f = cands[0]
    p = f"{O}/images/{f}"
    im = Image.open(p).convert("RGB")
    arr = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
    g = cv2.cvtColor(arr, cv2.COLOR_BGR2GRAY)
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    r = R[it["slug"]]
    inv.append(dict(order=it["order"], slug=it["slug"], file=f, title_fa=it["title"], title_en=it["title_en"], chapter=it["chapter"],
                    repo_size=list(im.size), declared_original=[it["width"], it["height"]], repo_bytes=os.path.getsize(p), sha256=h,
                    zip_identical=zhash.get(f) == h, declared_duplicates=it.get("duplicate_files") or [],
                    text_on_image=it.get("text_on_image"), palette=palette(arr), mean_luma=round(float(g.mean()), 1), light_from=light_dir(g),
                    aspect=round(im.size[0] / im.size[1], 3), roles=r[0], characters=r[1], composition=r[2], narrative=r[3], animation=r[4], continuity=r[5],
                    shots=shot_of.get(it["slug"], []), description=it["description"], tags=it["tags"]))
inv.sort(key=lambda x: x["order"])
os.makedirs("/app/production/story/continuity", exist_ok=True)
json.dump(inv, open("/app/production/assets/inventory.json", "w"), ensure_ascii=False, indent=1)
print("inventory", len(inv), "assets; zip-identical:", sum(i["zip_identical"] for i in inv))
