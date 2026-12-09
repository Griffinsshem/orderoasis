import type { ReactNode } from "react";
import { Footer } from "@/components/layout/footer";

export interface StaticSection {
  heading: string;
  body: string[];
}

interface Props {
  eyebrow: string;
  title: string;
  intro: string;
  sections: StaticSection[];
  updated?: string;
  children?: ReactNode;
}

export function StaticPage({ eyebrow, title, intro, sections, updated, children }: Props) {
  return (
    <>
      <main className="min-h-screen bg-obsidian-950 pt-32 pb-24 px-6">
        <article className="max-w-3xl mx-auto">
          <p className="text-gold-500 text-xs font-semibold tracking-widest uppercase mb-3">{eyebrow}</p>
          <h1 className="font-display font-bold text-4xl sm:text-5xl mb-5">{title}</h1>
          <p className="text-white/60 text-lg leading-relaxed mb-4">{intro}</p>
          {updated && <p className="text-white/30 text-xs mb-12">Last updated {updated}</p>}
          {!updated && <div className="mb-12" />}

          <div className="space-y-10">
            {sections.map((s) => (
              <section key={s.heading}>
                <h2 className="font-display font-semibold text-xl mb-3">{s.heading}</h2>
                <div className="space-y-3 text-white/55 leading-relaxed">
                  {s.body.map((p, i) => (
                    <p key={i}>{p}</p>
                  ))}
                </div>
              </section>
            ))}
          </div>
          {children && <div className="mt-12">{children}</div>}
        </article>
      </main>
      <Footer />
    </>
  );
}
