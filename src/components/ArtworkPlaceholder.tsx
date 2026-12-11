import type { CSSProperties } from "react";

type ArtworkPlaceholderProps = {
  title: string;
  subtitle?: string;
  palette?: string[];
  className?: string;
};

const FALLBACK_PALETTE = ["#111116", "#26151a", "#71332e", "#e0283c"];

function safeColor(value: string | undefined, fallback: string) {
  return value && /^#[\da-f]{6}$/i.test(value) ? value : fallback;
}

export function ArtworkPlaceholder({ title, subtitle, palette = [], className = "" }: ArtworkPlaceholderProps) {
  const colors = FALLBACK_PALETTE.map((fallback, index) => safeColor(palette[index], fallback));
  const style: CSSProperties = {
    backgroundImage: `radial-gradient(ellipse at 78% 24%, ${colors[3]}99 0%, transparent 34%), radial-gradient(ellipse at 18% 84%, ${colors[2]}88 0%, transparent 38%), linear-gradient(135deg, ${colors[0]} 0%, ${colors[1]} 52%, #08080b 100%)`,
  };

  return (
    <div
      role="img"
      aria-label={`${title} — تصویر اصلی در آرشیو ورودی موجود نبود`}
      className={`relative isolate flex aspect-video w-full overflow-hidden border border-line bg-black ${className}`}
      style={style}
    >
      <div aria-hidden="true" className="absolute inset-0 opacity-25 [background-image:linear-gradient(rgba(255,255,255,0.12)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.12)_1px,transparent_1px)] [background-size:32px_32px]" />
      <div
        aria-hidden="true"
        className="absolute -left-12 top-1/2 h-44 w-44 -translate-y-1/2 rounded-full border opacity-40"
        style={{ borderColor: `${colors[3]}99`, boxShadow: `0 0 70px ${colors[3]}44, inset 0 0 45px ${colors[2]}44` }}
      />
      <div className="relative flex min-h-0 w-full flex-col justify-between gap-3 p-4 sm:p-5">
        <div className="flex items-start justify-between gap-3">
          {subtitle && <span className="ltr max-w-[75%] truncate text-[10px] font-semibold tracking-wide text-white/60">{subtitle}</span>}
          <span className="shrink-0 rounded-full border border-white/15 bg-black/30 px-2.5 py-1 text-[10px] text-white/75 backdrop-blur">پیش‌نمایش جایگزین</span>
        </div>
        <div className="max-w-[90%]">
          <h3 className="line-clamp-2 text-sm font-bold leading-6 text-white sm:text-base">{title}</h3>
          <p className="mt-1 text-[10px] text-white/55">فایل تصویر در آرشیو ورودی نبود</p>
        </div>
      </div>
    </div>
  );
}
