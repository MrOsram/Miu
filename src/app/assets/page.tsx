import { ArtworkPlaceholder } from "@/components/ArtworkPlaceholder";
import { getManifest, fa } from "@/lib/manifest";

export default function Assets() {
  const m = getManifest();
  return (
    <main className="mx-auto max-w-7xl px-5 pt-10">
      <h1 className="text-3xl font-bold text-white">پایگاه بصری: ۳۶ دارایی منبع</h1>
      <div className="mt-4 rounded-xl border border-gold/30 bg-gold/5 p-4 text-sm leading-7 text-moon/80">
        <b className="text-gold">وضعیت فایل‌های منبع:</b> ZIP ورودی شامل تصویرهای اصلی نبود؛ اطلاعات ۳۶ دارایی از manifest حفظ شده است. کارت‌های رنگی زیر صرفاً جایگزین بصری بر اساس پالت metadata هستند و تصویر اصلی محسوب نمی‌شوند. خروجی هدف ۱۹۲۰×۱۰۸۰ و آرشیوهای P2/P4/P5/P7/P9 نیز در بسته موجود نیستند.
      </div>
      <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {m.assets.map((a) => (
          <article key={a.slug} className="overflow-hidden rounded-2xl border border-line bg-panel">
            <ArtworkPlaceholder title={a.title_fa} subtitle={a.title_en} palette={a.palette} className="rounded-none border-0" />
            <div className="space-y-2 p-4 text-sm">
              <div className="flex items-start justify-between gap-2">
                <h2 className="font-bold text-white">{fa(a.order)}. {a.title_fa}</h2>
                <span className="ltr shrink-0 text-xs text-moon/50">{a.repo_size[0]}×{a.repo_size[1]}</span>
              </div>
              <p className="ltr text-xs text-crimson">{a.slug}</p>
              <p className="text-xs text-moon/60">{a.chapter}</p>
              <div className="flex gap-1">{a.palette.map((c) => <span key={c} title={c} className="h-4 w-8 rounded" style={{ background: c }} />)}</div>
              <dl className="space-y-1 text-xs leading-6">
                <div><dt className="inline text-moon/50">نقش تولیدی: </dt><dd className="inline">{a.roles}</dd></div>
                <div><dt className="inline text-moon/50">شخصیت‌ها: </dt><dd className="inline">{a.characters}</dd></div>
                <div><dt className="inline text-moon/50">ترکیب‌بندی/پس‌زمینه: </dt><dd className="inline">{a.composition}</dd></div>
                <div><dt className="inline text-moon/50">کارکرد روایی: </dt><dd className="inline">{a.narrative}</dd></div>
                <div><dt className="inline text-moon/50">فرصت‌های انیمیشن: </dt><dd className="inline">{a.animation}</dd></div>
                <div><dt className="inline text-moon/50">پیوستگی: </dt><dd className="inline">{a.continuity}</dd></div>
                <div><dt className="inline text-moon/50">جهت نور (محاسبه‌شده): </dt><dd className="inline">{a.light_from}</dd></div>
                {a.text_on_image && <div><dt className="inline text-moon/50">متن روی تصویر: </dt><dd className="ltr inline">{a.text_on_image}</dd></div>}
              </dl>
              <div className="flex flex-wrap gap-1 pt-1">
                {a.shots.map((s) => <span key={s} className="ltr rounded-full bg-crimson/15 px-2 py-0.5 text-xs text-crimson">{s}</span>)}
              </div>
              <p className="ltr break-all text-[10px] text-moon/35">sha256 {a.sha256.slice(0, 24)}…</p>
            </div>
          </article>
        ))}
      </div>
    </main>
  );
}
