import type { Metadata } from "next";
import type { ReactNode } from "react";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "استودیوی تولید انیمیشن دوبعدی — خروجی نهایی و سکانس‌ها",
  description: "مرور استاتیک فارسیِ اطلاعات ۳۶ اثر، سکانس‌ها، استوری‌بورد و کنترل کیفیت؛ فایل‌های رسانه‌ای در آرشیو ورودی نبودند.",
};

const links = [
  { href: "/", label: "خروجی نهایی" },
  { href: "/storyboard", label: "استوری‌بورد و شات‌لیست" },
  { href: "/assets", label: "دارایی‌های ۳۶‌گانه" },
  { href: "/pipeline", label: "خط تولید و کنترل کیفیت" },
];

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="fa" dir="rtl">
      <body className="min-h-screen antialiased">
        <header className="sticky top-0 z-40 border-b border-line bg-ink/85 backdrop-blur">
          <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-5 py-3">
            <Link href="/" className="flex items-center gap-3">
              <span className="grid h-9 w-9 place-items-center rounded-full bg-crimson/90 shadow-[0_0_24px_rgba(224,40,60,0.55)]">
                <span className="h-3 w-3 rounded-full bg-ink" />
              </span>
              <span className="text-sm font-bold tracking-wide text-moon">استودیوی تولید</span>
            </Link>
            <nav className="flex flex-wrap items-center gap-1 text-sm">
              {links.map((l) => (
                <Link key={l.href} href={l.href} className="rounded-full px-3 py-1.5 text-moon/80 transition hover:bg-panel2 hover:text-white">
                  {l.label}
                </Link>
              ))}
            </nav>
          </div>
        </header>
        <aside role="status" className="mx-auto mt-5 max-w-7xl px-5">
          <div className="rounded-xl border border-gold/25 bg-gold/5 px-4 py-3 text-xs leading-6 text-moon/75">
            آرشیو ورودی شامل فایل‌های تصویری، ویدیوهای MP4 و صداهای WAV نبود. بنابراین این نسخه‌ی GitHub Pages اطلاعات manifest و کنترل کیفیت را نمایش می‌دهد؛ پیش‌نمایش‌ها جایگزین‌اند و دانلود رسانه غیرفعال است.
          </div>
        </aside>
        {children}
        <footer className="mt-24 border-t border-line py-10 text-center text-xs text-moon/50">
          نمایش استاتیک پروژه بر پایه‌ی manifest · خروجی هدف: ۱۹۲۰×۱۰۸۰ · ۲۴ فریم بر ثانیه
        </footer>
      </body>
    </html>
  );
}
