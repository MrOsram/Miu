import { getManifest, fa } from "@/lib/manifest";
import { DownloadButton } from "@/components/Player";

const EXEC = [
  ["Python 3.11 + NumPy + SciPy", "ریگ تغییرشکل، نویز، ذرات، گرید رنگ، صدا (اجراشده)"],
  ["OpenCV 5.1 (headless)", "remap/warpAffine، جریان نوری DIS، inpaint، کامپوننت‌های متصل، رمزگشایی QC (اجراشده)"],
  ["FFmpeg 9.0 (imageio-ffmpeg)", "کدگذاری H.264/AAC، ترکیب صدا، برش کلیپ شات‌ها، الحاق مستر (اجراشده)"],
  ["Pillow + pillow-avif-plugin", "رمزگشایی AVIF/WebP، رندر متن فارسی با Vazirmatn (اجراشده)"],
  ["Piper TTS 1.9 + مدل fa_IR-amir-medium", "صدای راوی جمله‌ی آغازین (اجراشده؛ مجوز مطابق model card مخزن rhasspy/piper-voices)"],
];
const NOT = [
  ["Blender / Grease Pencil، OpenToonz، Krita", "در این محیط اجرا نشدند؛ معادل‌های لازم با پایتون/OpenCV ساخته شد."],
  ["مدل‌های مولد تصویر/ویدیو (دیفیوژن و…)", "هیچ مدل مولدی اجرا نشد؛ هیچ پیکسل جدیدی توسط هوش مصنوعی مولد ساخته نشده است."],
  ["نقاشی دستی فریم‌به‌فریم", "انجام نشده؛ درون‌یابی‌ها محاسباتی‌اند (جریان نوری روی نقاشی‌های کلیدی واقعی)، نه ترسیم دستی."],
];
const TREE = `production/
  assets/{originals(immutable, read-only), characters/ronin_poses, references, inventory.json}
  story/{shot_list, storyboard, continuity, animatic}
  animation/{keyframes, inbetweens, character_rigs, effects}
  compositing/{layers, lighting, camera, final_shots}
  audio/{narration, music, sound_effects, mixes}
  renders/{sequences, shots, final, previews, logs}
  quality_control/{anatomy, consistency, temporal_review}
  scripts/{asset_processing, animation, compositing, rendering, validation, lib}`;

export default function Pipeline() {
  const m = getManifest();
  const acc = (m.qc.acceptance ?? {}) as Record<string, unknown>;
  const labels: Record<string, string> = {
    all_36_assets_assigned: "هر ۳۶ دارایی نقش و شات دارد",
    opens_with_walking_past_the_torii: "فیلم با «walking-past-the-torii» شروع می‌شود",
    same_artwork_at_shot_35: "همان اثر در شات ۳۵ حضور دارد",
    master_1080p_24fps: "مستر ۱۹۲۰×۱۰۸۰ در ۲۴ fps رمزگشایی و تأیید شد",
    all_sequences_decodable: "همه‌ی سکانس‌ها کامل رمزگشایی شدند",
  };
  return (
    <main className="mx-auto max-w-6xl px-5 pt-10">
      <h1 className="text-3xl font-bold text-white">خط تولید، صداقت فنی و کنترل کیفیت</h1>
      <p className="mt-3 max-w-3xl text-sm leading-7 text-moon/70">
        این صفحه دقیقاً می‌گوید چه چیزی واقعاً اجرا شده است. هیچ ابزار یا مدلی که اجرا نشده به‌عنوان استفاده‌شده گزارش نمی‌شود.
      </p>

      <section className="mt-10 grid gap-6 md:grid-cols-2">
        <div className="rounded-2xl border border-line bg-panel p-5">
          <h2 className="font-bold text-white">روش انیمیشن (هیبریدی)</h2>
          <ul className="mt-3 list-disc space-y-2 pr-5 text-sm leading-7 text-moon/80">
            <li><b>ریگ دوبعدی بر پایه‌ی میدان جابجایی:</b> تنفس، تکان مو و شنل، چرخش سر، فک، لرزش مردمک، موج پرچم و آب، روی نقاشی اصلی.</li>
            <li><b>سکانس تعقیب سامورایی:</b> ۲۲ ژست واقعی از شیت استخراج شد (قطعه‌بندی + سیلوئت آلفا). حرکت با نگه‌داری (hold) و در‑بین بین ژست‌ها روی دوها و یک‌ها ساخته شد؛ مسیر رد شمشیر از نوک تیغه‌ی همان ژست‌ها حساب می‌شود و برخورد و فرود افکت دارند.</li>
            <li><b>رد شمشیر:</b> رد نورانیِ نقاشی‌شده شناسایی، از تصویر حذف (inpaint) و در امتداد حرکت واقعی شمشیر دوباره آشکار می‌شود؛ دایره‌ی «ماه‌شکل» با برازش دایره روی رد اصلی کامل می‌شود.</li>
            <li><b>توالی آتش‌سوزی:</b> شش پانوراما هم‌تراز و با نقشه‌ی زمان‌اشتعال (پنجره ← طبقات ← سقف‌ها ← ستون‌های دود) مورف می‌شوند؛ شعله‌های منفرد، دود، جرقه، خاکستر و قطعات در حال سقوط روی آن‌ها زنده‌اند.</li>
            <li><b>متن سامانه:</b> پیکسل‌های اصلی کارت‌ها حفظ شده و فقط با آشکارسازی تایپی و گلیچ زمان‌بندی‌شده (با ناحیه‌ی محافظ متن) پخش می‌شود؛ متن بازسازی/تغییر نمی‌یابد.</li>
          </ul>
        </div>
        <div className="space-y-6">
          <div className="rounded-2xl border border-line bg-panel p-5">
            <h2 className="font-bold text-white">ابزارهای اجراشده</h2>
            <ul className="mt-3 space-y-2 text-sm">
              {EXEC.map(([a, b]) => <li key={a}><span className="ltr font-bold text-gold">{a}</span> — <span className="text-moon/75">{b}</span></li>)}
            </ul>
          </div>
          <div className="rounded-2xl border border-crimson/30 bg-crimson/5 p-5">
            <h2 className="font-bold text-white">اجرا نشده / محدودیت‌ها</h2>
            <ul className="mt-3 space-y-2 text-sm">
              {NOT.map(([a, b]) => <li key={a}><b className="text-crimson">{a}</b> — <span className="text-moon/75">{b}</span></li>)}
              <li><b className="text-crimson">وضوح منبع</b> — <span className="text-moon/75">تصاویر مخزن ≤۱۸۰۰ پیکسل‌اند؛ خروجی ۱۰۸۰p بزرگ‌نمایی‌شده است.</span></li>
            </ul>
          </div>
        </div>
      </section>

      <section className="mt-10 rounded-2xl border border-line bg-panel p-5">
        <h2 className="font-bold text-white">گزارش تطبیق با پذیرش نهایی</h2>
        <ul className="mt-3 grid gap-2 text-sm md:grid-cols-2">
          {Object.entries(labels).map(([k, l]) => (
            <li key={k} className="flex items-center gap-2">
              <span className={acc[k] ? "text-emerald-400" : "text-crimson"}>{acc[k] ? "✔" : "✘"}</span>{l}
            </li>
          ))}
        </ul>
        {Array.isArray(acc.shots_flagged_for_review) && (
          <p className="mt-3 text-xs text-moon/60">شات‌های علامت‌خورده برای بازبینی دستی (برخورد/گلیچ عمدی): <span className="ltr">{(acc.shots_flagged_for_review as string[]).join(", ") || "—"}</span></p>
        )}
        <p className="mt-3 text-xs leading-6 text-moon/55">
          بازبینی چشمی روی فریم‌های نمونه‌ی هر شات (ابتدا/وسط/انتها) و شیت‌های تماس انجام شد؛ همه‌ی ۵٬۴۱۲ فریم یک‌به‌یک دیده نشده‌اند. بررسی خودکار شامل رمزگشایی کامل، فریم تکراری، جهش روشنایی و حرکت بین فریمی است.
        </p>
      </section>

      <section className="mt-10 overflow-x-auto rounded-2xl border border-line bg-panel p-5">
        <h2 className="font-bold text-white">اعتبارسنجی فنی فایل‌ها</h2>
        <table className="mt-3 w-full min-w-[640px] text-sm">
          <thead className="text-moon/50"><tr className="text-right"><th className="py-2">سکانس</th><th>فریم رمزگشایی‌شده / مورد انتظار</th><th>fps</th><th>ابعاد</th><th>فریم تکراری</th><th>وضعیت</th></tr></thead>
          <tbody>
            {(m.qc.files ?? []).map((f) => (
              <tr key={f.id} className="border-t border-line">
                <td className="ltr py-2 text-right">{f.id}</td><td className="ltr text-right">{f.decoded_frames} / {f.expected_frames}</td><td className="ltr">{f.fps}</td>
                <td className="ltr">{f.size.join("×")}</td><td>{fa(f.duplicated_frames)}</td><td className={f.decode_ok ? "text-emerald-400" : "text-crimson"}>{f.decode_ok ? "تأیید" : "خطا"}</td>
              </tr>
            ))}
            {m.qc.master && (
              <tr className="border-t border-line font-bold"><td className="py-2">مستر</td><td className="ltr text-right">{m.qc.master.frames}</td><td>24</td><td className="ltr">1920×1080</td><td>—</td><td className={m.qc.master.decode_ok ? "text-emerald-400" : "text-crimson"}>{m.qc.master.decode_ok ? "تأیید" : "خطا"}</td></tr>
            )}
          </tbody>
        </table>
      </section>

      <section className="mt-10 grid gap-6 md:grid-cols-2">
        <div className="rounded-2xl border border-line bg-panel p-5">
          <h2 className="font-bold text-white">صدا (استم‌های جدا)</h2>
          <p className="mt-2 text-sm leading-7 text-moon/70">روایت، موسیقی و افکت/آمبیانس روی مسیرهای جدا ذخیره شده‌اند. گفت‌وگوی ساختگی وجود ندارد؛ فقط همان یک جمله‌ی راوی (Piper). افکت‌ها و موسیقی پروسیجرال‌اند و مجموعه‌ی ضبط‌شده نیستند.</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {m.stems.map((s) => (
              <DownloadButton key={s.kind} label={s.kind === "narration" ? "روایت" : s.kind === "music" ? "موسیقی" : "افکت‌ها"} />
            ))}
          </div>
        </div>
        <div className="rounded-2xl border border-line bg-panel p-5">
          <h2 className="font-bold text-white">ساختار پروژه (قابل بازتولید)</h2>
          <pre className="ltr mt-3 overflow-x-auto text-[11px] leading-5 text-moon/75">{TREE}</pre>
          <pre className="ltr mt-3 overflow-x-auto rounded-lg bg-black/40 p-3 text-[11px] text-gold">{`python3 scripts/asset_processing/extract_poses.py
python3 scripts/rendering/render_sequence.py SEQ06
python3 scripts/rendering/build_audio.py
python3 scripts/validation/finalize.py`}</pre>
        </div>
      </section>
    </main>
  );
}
