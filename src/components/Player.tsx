export function Player({ label, className = "" }: { label: string; className?: string }) {
  return (
    <div
      role="img"
      aria-label={`${label} — فایل ویدیویی در آرشیو ورودی موجود نبود`}
      className={`relative grid aspect-video place-items-center overflow-hidden rounded-xl border border-line bg-black text-center ${className}`}
    >
      <div aria-hidden="true" className="absolute inset-0 bg-[radial-gradient(ellipse_at_72%_28%,rgba(224,40,60,0.24),transparent_42%),linear-gradient(135deg,#171116,#07070a_68%)]" />
      <div aria-hidden="true" className="absolute h-36 w-36 rounded-full border border-crimson/30 shadow-[0_0_80px_rgba(224,40,60,0.15),inset_0_0_48px_rgba(224,40,60,0.1)]" />
      <div className="relative mx-auto max-w-lg px-5 py-7">
        <span className="mx-auto grid h-12 w-12 place-items-center rounded-full border border-white/15 bg-white/5 text-moon/70" aria-hidden="true">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
            <path d="m9 6 10 6-10 6z" />
          </svg>
        </span>
        <p className="mt-3 text-sm font-bold text-white">{label}</p>
        <p className="mt-1 text-xs leading-6 text-moon/55">فایل MP4 در ZIP ورودی وجود نداشت؛ این نسخه فقط اطلاعات و گزارش پروژه را نمایش می‌دهد.</p>
      </div>
    </div>
  );
}

export function DownloadButton({ label, primary = false }: { label: string; primary?: boolean }) {
  return (
    <button
      type="button"
      disabled
      title="فایل رسانه‌ای در آرشیو ورودی وجود نداشت"
      className={`inline-flex cursor-not-allowed items-center gap-2 rounded-full px-4 py-2 text-sm font-bold opacity-60 ${
        primary ? "bg-crimson text-white shadow-[0_0_28px_rgba(224,40,60,0.2)]" : "border border-line bg-panel2 text-moon"
      }`}
    >
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M12 3v12m0 0 5-5m-5 5-5-5M4 21h16" />
      </svg>
      <span>{label}</span>
      <span className="text-[10px] font-normal opacity-70">فایل موجود نیست</span>
    </button>
  );
}
