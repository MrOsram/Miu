"""Writes story/shot_list/shots.json, notes.json (rich per-shot storyboard fields), storyboard.md and continuity notes."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from story import SHOTS, SEQS, SHOT, TRANS_FA, timeline, FPS
P = "/app/production"
N = {
 "S10": dict(pos="چشم تقریباً مرکز قاب، تیغه‌های مو دو سو", start="چشم باز، مردمک باریک چپ‌مرکز", end="مردمک لغزیده به راست", primary="لغزش مردمک شکافی و پلک‌زدن نیمه", secondary="انعکاس معبد روی عنبیه می‌لغزد؛ نوک موها تکان می‌خورند", face="پلک بالا تا ۷۸٪ می‌بندد (دوبار)", env="برگ‌های افرا دو سو و پیش‌زمینه", light="نور طلایی درون چشم در برابر سیاهی مطلق"),
 "S11": dict(pos="سامورایی روی پل، یک‌سوم چپ", start="قدم روی تخته‌های پل", end="چند قدم بالاتر به سمت ماه", primary="چرخه‌ی قدم‌زدن (نوسان بدن + حرکت پا)", secondary="شال و لبه‌ی شنل، شاخه‌ی افرا", env="مه رانده‌شده، برگ‌ها، غبار", light="ماه کامل طلایی؛ تپش ملایم هاله‌ی ماه"),
 "S12": dict(pos="رونین از چپ به راست روی خط زمین مرحله‌ی ساخته‌شده از پس‌زمینه‌ی خود شیت", start="ژست ۰ (ایستاده) — روی شیت مرجع ۳٫۶ ثانیه نمایش داده می‌شود", end="ژست ۲۱ (ایستادن نهایی) با ۱٫۸ ثانیه مکث", primary="۲۲ ژست واقعی: آماده‌سازی ← انتقال وزن ← دست به شمشیر ← کشیدن ← پیش‌حرکت ← شتاب ← مسیر شمشیر ← برخورد ← واکنش ← ادامه‌حرکت (جهش و معلق) ← فرود ← ژست نهایی", secondary="رد شمشیر از نوک تیغه‌ی واقعی ژست‌ها، شرر و حلقه‌ی ضربه در برخورد، گرد و خاک فرود، برگ افرا", face="— (سیلوئت)", env="مه، برگ، گرد و غبار؛ آسمان بالای باند شیت بازسازی شده", light="طلایی ماه، سیلوئت سیاه یکدست"),
 "S13": dict(pos="جنگاور شنل‌دار چپ، رو به ماه", start="ایستاده، شنل کشیده", end="همان؛ دوربین نزدیک‌تر", primary="تنفس و اهتزاز شنل", secondary="مه کف قاب، چشمک پنجره‌های دژ", env="مه، خاکستر، ماه سرخ", light="ماه سرخ بزرگ؛ نور پنجره‌ها نارنجی"),
 "S14": dict(pos="سامورایی لبه‌ی صخره", start="ایستاده، نگاه به دژ", end="همان", primary="جابجایی خفیف وزن", secondary="درفش‌های سرخ، شال، علف، شاخه‌ی افرا", env="مه دره‌ها، برگ‌ها", light="ماه طلایی پشت برج اصلی"),
 "S15": dict(pos="دست و تیغه، نمای اول‌شخص", start="تیغه افقی", end="تیغه افقی، دوربین نزدیک‌تر", primary="درخشش خطی که روی لبه‌ی فولاد می‌دود", secondary="لرزش دست، روبان، شاخه‌ی افرا", env="مه، برگ", light="نقره‌ای سرد؛ جرقه‌ی درخشش به‌عنوان تنها نقطه‌ی روشن"),
 "S16": dict(pos="جنگاور چپ، سه سرباز راست", start="قدم", end="قدم", primary="راه‌رفتن جنگاور", secondary="درفش‌های خانوادگی، بازتاب و موج روی آب", env="سطح آب بازتابنده، مه، برگ", light="ماه کامل نقره‌ای-آبی"),
 "S17": dict(pos="دو سامورایی روی آب کم‌عمق", start="نزدیک‌شدن به هم", end="تماس تیغه‌ها", primary="پیشروی و برخورد، لرزش در تماس", secondary="جرقه، حلقه‌ی ضربه، خطوط سرعت، پاشش و موج دایره‌ای", env="آب، گلبرگ", light="جرقه‌ی سفید مرکز قاب را روشن می‌کند؛ فلش ضربه"),
 "S18": dict(pos="دو همراه از پشت، شهر سوزان", start="ایستاده، نگاه به شهر", end="سر پسر کمی به سمت دختر می‌چرخد", primary="چرخش آرام سر پسر (تصمیم)", secondary="مو و شنل، پرچم پاره، شعله", face="دهان‌ها لرزان", env="شعله، جرقه، خاکستر", light="نارنجی آتش + ماه خونین"),
 "S19": dict(pos="پانوراما؛ هندسه‌ی دوربین مشترک با ۵ شات بعد", start="ماه سرخ آرام، آتش‌های کوچک", end="پنجره‌ی برج راست در آستانه‌ی روشن‌شدن", primary="پخش تدریجی آتش‌های کوچک، تپش ماه", secondary="دود آبی-خاکستری، جرقه‌های اندک", env="دود، غبار", light="سردترین قاب؛ آبی با لکه‌های نارنجی"),
 "S20": dict(end="آتش به طبقات پایین می‌رسد", primary="روشن‌شدن پنجره‌ی برج راست و گسترش از آن نقطه", secondary="جرقه، دود", light="نور نارنجی درون پنجره"),
 "S21": dict(primary="آتش از پایه به بالا (نقشه‌ی زمان‌اشتعال از پایین)", secondary="شعله‌های منفرد، دود ضخیم‌تر", light="چرخش رنگ از آبی به نارنجی"),
 "S22": dict(primary="اشتعال از پنجره‌ها و سقف‌ها", secondary="جرقه‌های شناور، قطعات سوزان در حال سقوط", light="قاب پنجره‌ها روشن؛ ماه کم‌رنگ"),
 "S23": dict(primary="ستون‌های دود عمودی ماه را می‌پوشانند", secondary="دود متلاطم، خاکستر", env="دود، آتش", light="ماه محو، نارنجی غالب"),
 "S24": dict(primary="فروریزش ساختمان‌های پیش‌زمینه (لرزش دوربین)", secondary="غبار، قطعات سوزان", end="شهر کاملاً در شعله و دود", light="تنها نور، آتش است"),
 "S25": dict(pos="کلوزآپ دختر، بیرون‌قاب چپ", start="چشم‌ها باز و تر", end="همان، نزدیک‌تر", primary="تنفس لرزان و هق‌هق", secondary="مو در باد، جرقه‌ها", face="پلک‌زدن طبیعی (۲×)، دانه‌ی اشک تشکیل می‌شود و روی گونه می‌لغزد (۳×)، دهان باز و بسته", env="آتش و دود پشت‌سر", light="اشک تنها نقطه‌ی سرد و روشن"),
 "S26": dict(pos="دست غول‌آسا پیش‌زمینه چپ، موجود پشت آن", start="دست دور", end="دست بزرگ‌تر و نزدیک‌تر به لنز", primary="نزدیک‌شدن دست با پرسپکتیو (مقیاس موضعی)، چهره‌ی موجود ثابت", secondary="تارهای مو، آوار پرنده", face="لبخند ثابت؛ چشم سرخ با تپش کم", env="آوار، سایه‌های کند", light="سرخ تیره"),
 "S27": dict(pos="کلوزآپ دختر، رو به بیرون", primary="هق‌هق، تنفس", secondary="تارهای مو در جهت حرکت", face="پلک، اشک، دهان", env="دود و آتش همسو با S25", light="هم‌نور و هم‌دود با S25 برای هم‌خوانی دو واکنش"),
 "S28": dict(pos="کلوزآپ پسر", primary="نفس سنگین", secondary="مو، جرقه", face="اشک بر رد زخم گونه می‌لغزد", env="آتش زرد-نارنجی، دود لبه‌ها", light="قاب واکنش نهایی پیش از نمای پایانی"),
 "S29": dict(pos="رونین چپ پیش‌زمینه، گشت راست", start="قدم", end="قدم، نزدیک‌تر", primary="راه‌رفتن (وزن و نوسان)", secondary="شنل پاره، روبان کلاه، درفش‌ها", env="مه، موج آب، برگ", light="ماه نقره‌ای"),
 "S30": dict(start="ژست قدم (S29)", end="لانج با شمشیر کشیده", primary="درون‌یابی هدایت‌شده با جریان نوری ۱۰ فریم روی یک‌ها از S29 به لانج", secondary="پاشش آب، خطوط سرعت، موج دایره‌ای", light="آبی-نقره‌ای"),
 "S31": dict(start="لانج", end="چرخش افقی شمشیر در نشست پایین", primary="رد نورانی تیغه از دست تا لبه‌ی قاب آشکار می‌شود (حرکت واقعی نوک شمشیر)", secondary="جرقه‌ی نوک، پاشش آب", light="سفید-آبی تیغه"),
 "S32": dict(pos="دو تیغه در مرکز، رونین چپ", start="تیغه‌ها نزدیک", end="تماس کامل", primary="رد تیغه → تماس → فلش و هیت‌استاپ", secondary="شرر، حلقه‌ی ضربه، خطوط سرعت، گلبرگ سرخ", light="هلال سفید میان تیغه‌ها"),
 "S33": dict(primary="جهش در قوس + رد تیغه‌ی بالای سر", secondary="گلبرگ‌ها، لرزش پیش‌زمینه", start="اوج جهش پایین", end="فرود نزدیک", light="ماه و توروی پشت صحنه"),
 "S34": dict(pos="رونین در نشست پایین، سرباز پرتاب‌شده راست", start="جمع‌شدن بدن", end="پایان ضربه، سرباز در هوا", primary="رد دایره‌ای از برازش دایره روی رد اصلی؛ سر نور تیغه را دنبال می‌کند و دایره هم‌مرکز ماه کامل می‌شود", secondary="قطره‌های سرخ، گلبرگ، پاشش آب", light="دو دایره‌ی هم‌مرکز: ماه واقعی و قوس نورانی"),
 "S35": dict(pos="همان قاب S00", move="پول‌بک ملایم؛ حرکت معکوس شات آغازین", primary="راه‌رفتن آرام از برابر توروی", end="قاب باز و آرام", env="همان مه، برگ و موج آب", light="همان ماه کامل؛ آرامش پس از نبرد", context="دومین استفاده‌ی عمدی از همان اثر (شات ۳۵ طبق README)؛ دوربین از حالت پایان شات آغازین شروع می‌کند و باز می‌شود"),
 "S36": dict(pos="رونین ایستاده میان سربازان افتاده", start="شمشیر پایین", end="همان؛ دوربین باز", primary="تنفس خسته‌ی بسیار آرام", secondary="شنل پاره، چکه از نوک تیغه و موج آب", env="مه کف قاب، گلبرگ", light="ماه بزرگ پشت معبد؛ سکوت بعد از خشونت؛ فید نهایی به سیاه"),
}
os.makedirs(f"{P}/story/shot_list", exist_ok=True)
json.dump(N, open(f"{P}/story/shot_list/notes.json", "w"), ensure_ascii=False, indent=1)
full = []
for s in SHOTS:
    d = dict(s); d.update(N.get(s["id"], {})); full.append(d)
json.dump(dict(fps=FPS, sequences=SEQS, shots=full), open(f"{P}/story/shot_list/shots.json", "w"), ensure_ascii=False, indent=1)
L = ["# استوری‌بورد و شات‌لیست", "", "ترتیب روایت: فصل ۱ → ۲ → ۳ → (توالی آتش، فصل ۷) → (فصل ۸) → فصل ۴. شات ۳۵ = walking-past-the-torii (README آیتم ۳۵) و شات ۰ آغاز با همان اثر.", ""]
for q in SEQS:
    tl, tot = timeline(q)
    L += [f"## {q['id']} — {q['fa']} ({tot / FPS:.1f}s)", ""]
    for sid in q["shots"]:
        d = next(x for x in full if x["id"] == sid)
        L.append(f"### {sid} — {d['title']}  ({d['dur']}s) — {', '.join(d['assets'])}")
        for k in ("context", "angle", "move", "pos", "start", "end", "primary", "secondary", "face", "env", "light"):
            if d.get(k) and d[k] != "—": L.append(f"- **{k}**: {d[k]}")
        L.append(f"- **transition-in**: {TRANS_FA[d['trans']['type']] if d['trans']['type'] in TRANS_FA else d['trans']['type']} ({d['trans']['frames']}f)")
        L.append("")
os.makedirs(f"{P}/story/storyboard", exist_ok=True)
open(f"{P}/story/storyboard/storyboard.md", "w").write("\n".join(L))
open(f"{P}/story/continuity/continuity_notes.md", "w").write("""# Continuity & editorial decisions
- Story order uses README chapter numbers (1,2,3 -> city-fire sequence (7) -> 8 -> 4); the metadata order is NOT used as story order.
- frame-013 (rescue-02-01) sits in chapter 2; the three system cards follow system-awakening; frame-033 (rescue-03-01) opens chapter 3.
- The README selection ends with chapter 4 (28..36): the hunter sequence is therefore the finale; the torii closing frame is shot 35, aftermath is 36.
- walking-past-the-torii is used twice on purpose: cold open (S00, with narration) and S35 (reverse camera, no narration).
- Chapters 5 and 6 are absent from the selection; transitions around gaps are the least intrusive (cuts / dissolves / dips); no story events were invented.
- City-fire six plates are one coordinated sequence (S19-S24) driven by one clock; buildings are never moved, plates are registered by phase correlation.
- Character identities are never merged: boy, girl, entity, ronin, soldiers each keep their own source plates; no face was regenerated.
""")
print("story docs written")
