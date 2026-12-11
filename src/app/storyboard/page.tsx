import Link from "next/link";
import { ArtworkPlaceholder } from "@/components/ArtworkPlaceholder";
import { getManifest, fa } from "@/lib/manifest";

const FIELDS: [keyof import("@/lib/manifest").Shot, string][] = [
  ["context", "زمینه‌ی روایی"], ["angle", "زاویه و اندازه‌ی نما"], ["move", "حرکت دوربین"], ["pos", "موقعیت شخصیت"],
  ["start", "ژست آغاز"], ["end", "ژست پایان"], ["primary", "حرکت اصلی"], ["secondary", "حرکت ثانویه"],
  ["face", "انیمیشن چهره"], ["env", "انیمیشن محیط"], ["light", "نور و تغییر نور"],
];

export default function Storyboard() {
  const m = getManifest();
  return (
    <main className="mx-auto max-w-7xl px-5 pt-10">
      <h1 className="text-3xl font-bold text-white">استوری‌بورد و شات‌لیست</h1>
      <p className="mt-3 max-w-3xl text-sm leading-7 text-moon/70">
        ترتیب روایت از روی شماره‌ی فصل‌ها در README، پیوستگی بصری شخصیت‌ها و دستورالعمل مخزن ساخته شد؛ ترتیب انتخاب در metadata ترتیب داستان فرض نشده است. شات ۰ آغاز است؛ شات‌های ۱ تا ۳۶ هر کدام یکی از ۳۶ آثار را ارجاع می‌دهند و «گذر از توروی» دقیقاً شات ۳۵ است. اتصال‌های نامطمئن (فصل‌های ۵ و ۶ در مجموعه نیستند) با کم‌تهاجمی‌ترین گذار (کات، دیزالو یا محو به سیاهی) انجام شده و هیچ رویداد داستانی ساخته نشده است. تصاویر اصلی در ZIP ورودی نبودند؛ قاب‌های زیر جایگزین هستند.
      </p>
      <div className="mt-6 flex flex-wrap gap-2 text-xs">
        {m.sequences.map((s) => (
          <a key={s.id} href={`#${s.id}`} className="rounded-full border border-line px-3 py-1.5 text-moon hover:border-gold hover:text-gold">
            <span className="ltr">{s.id}</span> · {s.fa}
          </a>
        ))}
      </div>
      {m.sequences.map((s) => (
        <section key={s.id} id={s.id} className="mt-12 scroll-mt-24">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-xl font-bold text-white"><span className="ltr text-crimson">{s.id}</span> — {s.fa}</h2>
            <Link href={`/sequences/${s.id}`} className="text-sm text-gold hover:underline">پخش و اطلاعات ←</Link>
          </div>
          <div className="space-y-4">
            {m.shots.filter((x) => s.shots.includes(x.id)).map((sh) => (
              <article key={sh.id} className="rounded-2xl border border-line bg-panel p-4">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <h3 className="font-bold text-white"><span className="ltr ml-2 text-crimson">شات {fa(sh.number)}</span>{sh.title}</h3>
                  <p className="ltr text-xs text-moon/60">{sh.assets.join(" + ")} · {sh.dur}s · {sh.frames}f · t={sh.start_s}s</p>
                </div>
                <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-3">
                  {sh.stills.map((still, index) => (
                    <ArtworkPlaceholder
                      key={still}
                      title={sh.title}
                      subtitle={`${sh.assets[0]} · قاب ${fa(index + 1)}`}
                      palette={m.assets.find((asset) => asset.slug === sh.assets[0])?.palette}
                      className="rounded-lg"
                    />
                  ))}
                </div>
                <dl className="mt-3 grid gap-x-6 gap-y-2 text-sm md:grid-cols-2">
                  {FIELDS.filter(([k]) => sh[k] && sh[k] !== "—").map(([k, label]) => (
                    <div key={k} className="flex gap-2"><dt className="shrink-0 text-moon/50">{label}:</dt><dd className="text-moon">{String(sh[k])}</dd></div>
                  ))}
                  <div className="flex gap-2"><dt className="shrink-0 text-moon/50">گذار ورودی:</dt><dd>{sh.transition_in}</dd></div>
                  <div className="flex gap-2"><dt className="shrink-0 text-moon/50">گذار به شات بعد:</dt><dd>{sh.transition_out}</dd></div>
                  <div className="flex gap-2"><dt className="shrink-0 text-moon/50">صدا:</dt><dd className="ltr">{sh.audio.ambience} {sh.audio.sfx.length ? `+ ${[...new Set(sh.audio.sfx)].join(", ")}` : ""}</dd></div>
                </dl>
              </article>
            ))}
          </div>
        </section>
      ))}
    </main>
  );
}
