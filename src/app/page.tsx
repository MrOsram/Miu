import Link from "next/link";
import { getManifest, fmtDur, fa } from "@/lib/manifest";
import { Player, DownloadButton } from "@/components/Player";
import { ArtworkPlaceholder } from "@/components/ArtworkPlaceholder";

export default function Home() {
  const m = getManifest();
  const s00 = m.shots.find((s) => s.id === "S00")!;
  const s35 = m.shots.find((s) => s.id === "S35")!;
  const frames = m.sequences.reduce((a, s) => a + s.frames, 0);
  return (
    <main className="mx-auto max-w-7xl px-5 pt-10">
      <section className="grid gap-8 lg:grid-cols-[1.6fr_1fr]">
        <div>
          <Player label="مستر نهایی" />
          <div className="mt-4 flex flex-wrap items-center gap-3">
            <DownloadButton primary label="دانلود مستر کامل" />
            <span className="text-xs text-moon/60">مستر ثبت‌شده در manifest · {m.master.codec}</span>
          </div>
        </div>
        <div className="flex flex-col justify-between gap-6">
          <div>
            <p className="text-xs font-bold tracking-widest text-crimson">خروجی نهایی</p>
            <h1 className="mt-2 text-3xl font-bold leading-snug text-white md:text-4xl">نمایش پروژه‌ی انیمیشن دوبعدی، سکانس به سکانس</h1>
            <p className="mt-3 text-sm leading-7 text-moon/75">
              این صفحه از manifest و گزارش کنترل کیفیت استخراج شده است. فایل‌های رسانه‌ای رندرشده و تصاویر منبع داخل ZIP ورودی نبودند؛ بنابراین پیش‌نمایش و دانلود واقعی در این نسخه در دسترس نیست.
            </p>
          </div>
          <dl className="grid grid-cols-2 gap-3 text-center">
            {[
              [fmtDur(m.master.duration), "مدت مستر ثبت‌شده"],
              [`${m.master.width}×${m.master.height}`, "رزولوشن هدف"],
              [fa(m.master.fps), "فریم بر ثانیه"],
              [fa(frames), "تعداد فریم سکانس‌ها"],
              [fa(m.shots.length), "شات"],
              [fa(m.sequences.length), "سکانس"],
            ].map(([v, l]) => (
              <div key={l} className="rounded-xl border border-line bg-panel p-3">
                <dt className="ltr text-xl font-bold text-gold">{v}</dt>
                <dd className="mt-1 text-xs text-moon/60">{l}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <div className="glow-line my-12" />

      <section>
        <div className="mb-6 flex items-end justify-between">
          <div>
            <h2 className="text-2xl font-bold text-white">سکانس‌ها</h2>
            <p className="mt-1 text-sm text-moon/60">متادیتای سکانس‌ها در دسترس است؛ فایل‌های ویدیویی همراه آرشیو نبودند.</p>
          </div>
        </div>
        <div className="grid gap-6 md:grid-cols-2">
          {m.sequences.map((s, i) => (
            <article key={s.id} className="rounded-2xl border border-line bg-panel p-4">
              <Player label={s.fa} />
              <div className="mt-4 flex items-start justify-between gap-3">
                <div>
                  <p className="ltr text-xs font-bold text-crimson">{s.id} · {s.en}</p>
                  <h3 className="mt-1 text-lg font-bold text-white">{`${fa(i)}. ${s.fa}`}</h3>
                  <p className="mt-1 text-xs text-moon/60">
                    {fmtDur(s.duration)} · {fa(s.shots.length)} شات ({s.shots[0]}–{s.shots[s.shots.length - 1]})
                  </p>
                </div>
                <Link href={`/sequences/${s.id}`} className="shrink-0 rounded-full border border-line px-3 py-1.5 text-xs text-moon hover:border-gold hover:text-gold">
                  شات‌ها ←
                </Link>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                <DownloadButton label="دانلود سکانس" />
              </div>
            </article>
          ))}
        </div>
      </section>

      <div className="glow-line my-12" />

      <section className="grid gap-6 md:grid-cols-2">
        <div className="md:col-span-2">
          <h2 className="text-2xl font-bold text-white">یک قاب، دو بار — آغاز و شات ۳۵</h2>
          <p className="mt-1 text-sm leading-7 text-moon/65">
            طبق manifest، «گذر از توروی» (walking-past-the-torii) فیلم را باز می‌کند و دوباره در شات ۳۵ بازمی‌گردد. تصاویر زیر جایگزین‌اند، چون فایل‌های تصویری اصلی در آرشیو ورودی نبودند.
          </p>
        </div>
        {[s00, s35].map((s) => (
          <figure key={s.id} className="overflow-hidden rounded-2xl border border-line bg-panel">
            <ArtworkPlaceholder
              title={s.title}
              subtitle={`${s.id} · ${s.assets[0]}`}
              palette={m.assets.find((asset) => asset.slug === s.assets[0])?.palette}
              className="rounded-none border-0"
            />
            <figcaption className="flex items-center justify-between gap-3 p-4 text-sm">
              <span className="font-bold text-white">{s.id === "S00" ? "شات ۰ — قاب آغازین" : "شات ۳۵ — بازگشت"}</span>
              <DownloadButton label="دانلود شات" />
            </figcaption>
          </figure>
        ))}
      </section>
    </main>
  );
}
