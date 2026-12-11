import Link from "next/link";
import { notFound } from "next/navigation";
import { getManifest, fmtDur, fa } from "@/lib/manifest";
import { Player, DownloadButton } from "@/components/Player";

export function generateStaticParams() {
  return getManifest().sequences.map((sequence) => ({ id: sequence.id }));
}

export const dynamicParams = false;

export default async function SequencePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const m = getManifest();
  const seq = m.sequences.find((s) => s.id === id);
  if (!seq) notFound();

  const idx = m.sequences.findIndex((s) => s.id === id);
  const shots = m.shots.filter((s) => seq.shots.includes(s.id));
  const prev = m.sequences[idx - 1];
  const next = m.sequences[idx + 1];
  return (
    <main className="mx-auto max-w-7xl px-5 pt-10">
      <nav className="mb-6 text-xs text-moon/60">
        <Link href="/" className="hover:text-white">خروجی نهایی</Link> / <span className="ltr">{seq.id}</span>
      </nav>
      <div className="grid gap-8 lg:grid-cols-[1.5fr_1fr]">
        <div>
          <Player label={seq.fa} />
          <div className="mt-4 flex flex-wrap items-center gap-3">
            <DownloadButton primary label="دانلود این سکانس" />
          </div>
        </div>
        <div>
          <p className="ltr text-xs font-bold text-crimson">{seq.id} · {seq.en}</p>
          <h1 className="mt-2 text-3xl font-bold text-white">{seq.fa}</h1>
          <p className="mt-3 text-sm leading-7 text-moon/70">
            {fmtDur(seq.duration)} · {fa(seq.frames)} فریم در ۲۴ fps · {fa(shots.length)} شات. اطلاعات هر شات در manifest موجود است، اما فایل ویدیویی همراه آرشیو ورودی نبود.
          </p>
          <div className="mt-5 flex gap-3 text-sm">
            {prev && <Link href={`/sequences/${prev.id}`} className="rounded-full border border-line px-4 py-2 hover:border-gold">→ {prev.fa}</Link>}
            {next && <Link href={`/sequences/${next.id}`} className="rounded-full border border-line px-4 py-2 hover:border-gold">{next.fa} ←</Link>}
          </div>
        </div>
      </div>

      <h2 className="mb-5 mt-14 text-xl font-bold text-white">شات‌های این سکانس</h2>
      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
        {shots.map((s) => (
          <article key={s.id} className="rounded-2xl border border-line bg-panel p-3">
            <Player label={s.title} />
            <div className="mt-3 flex items-start justify-between gap-2 px-1">
              <div>
                <p className="ltr text-xs font-bold text-crimson">{s.id} · {s.assets.join(" + ")}</p>
                <h3 className="mt-1 font-bold text-white">{s.title}</h3>
                <p className="mt-1 text-xs text-moon/60">{s.dur.toLocaleString("fa-IR")} ثانیه · ورودی: {s.transition_in}</p>
              </div>
              <DownloadButton label="دانلود" />
            </div>
          </article>
        ))}
      </div>
    </main>
  );
}
