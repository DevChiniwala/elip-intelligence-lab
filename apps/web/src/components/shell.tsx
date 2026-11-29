"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ArrowUpRight,
  BriefcaseBusiness,
  FlaskConical,
  House,
  MessageSquare,
  FileCheck2,
  Layers3,
  PanelLeftClose,
  Settings2,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { useState } from "react";
import { BrowserRuntimeBanner } from "@/components/browser-runtime-banner";
const routes = [
  { path: "/", label: "Overview", icon: House },
  { path: "/chat", label: "Career Chat", icon: MessageSquare },
  { path: "/memory", label: "Career Memory", icon: Layers3 },
  { path: "/matches", label: "Job Matches", icon: Sparkles },
  {
    path: "/applications",
    label: "Application Tracker",
    icon: BriefcaseBusiness,
  },
  { path: "/insights", label: "Insights", icon: TrendingUp },
  { path: "/resume", label: "Resume Review", icon: FileCheck2 },
  { path: "/evaluations", label: "Evaluation Lab", icon: FlaskConical },
  { path: "/settings", label: "Settings", icon: Settings2 },
];
export function Shell({ children }: { children: React.ReactNode }) {
  const rawPathname = usePathname();
  const prefix = process.env.NEXT_PUBLIC_BASE_PATH ?? "";
  const pathname =
    (prefix && rawPathname.startsWith(prefix)
      ? rawPathname.slice(prefix.length)
      : rawPathname
    ).replace(/\/$/, "") || "/";
  const [expanded, setExpanded] = useState(false);
  return (
    <div className="workspace">
      <a className="skip" href="#main">
        Skip to content
      </a>
      <aside className={expanded ? "sidebar expanded" : "sidebar"}>
        <Link href="/" className="brand">
          <span className="brand-mark">
            e<span>↗</span>
          </span>
          <span>
            elip<span className="brand-sub">INTELLIGENCE LAB</span>
          </span>
        </Link>
        <button
          className="mobile-toggle button button-ghost"
          onClick={() => setExpanded(!expanded)}
          aria-label="Toggle navigation"
        >
          <PanelLeftClose size={20} />
        </button>
        <div className="workspace-name">
          <span className="avatar-small">A</span>
          <span>
            Alex’s workspace<small>Synthetic candidate</small>
          </span>
        </div>
        <p className="nav-label">WORKSPACE</p>
        <nav aria-label="Main navigation">
          {routes.map(({ path, label, icon: Icon }) => (
            <Link
              key={path}
              href={path}
              onClick={() => setExpanded(false)}
              className={pathname === path ? "nav-item active" : "nav-item"}
              aria-current={pathname === path ? "page" : undefined}
            >
              <Icon size={17} />
              {label}
            </Link>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="lab-note">
            <FlaskConical size={16} />
            <strong>A space to explore</strong>
            <p>
              Real logic. Synthetic opportunities. Your next move, understood.
            </p>
            <Link href="/evaluations">
              Explore the evaluation lab <ArrowUpRight size={13} />
            </Link>
          </div>
          <div className="profile-mini">
            <span className="avatar">AM</span>
            <div>
              Alex Morgan<small>Demo workspace</small>
            </div>
            <span className="online-dot" />
          </div>
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <span>
            Workspace <span className="crumb">/</span>{" "}
            <strong>
              {routes.find((r) => r.path === pathname)?.label ?? "Overview"}
            </strong>
          </span>
          <div className="topbar-right">
            <span className="demo-pill">
              <span />
              Synthetic demo
            </span>
            <a
              href={
                process.env.NEXT_PUBLIC_RUNTIME === "browser"
                  ? `${prefix}/openapi.json`
                  : "/api/v1/docs"
              }
              target="_blank"
              rel="noreferrer"
            >
              API reference <ArrowUpRight size={13} />
            </a>
          </div>
        </header>
        {process.env.NEXT_PUBLIC_RUNTIME === "browser" && (
          <BrowserRuntimeBanner />
        )}
        <main id="main" tabIndex={-1}>
          {children}
        </main>
        <footer>
          Independent research prototype · Not affiliated with Elip AI or Tsenta
          · No external applications submitted
        </footer>
      </div>
    </div>
  );
}
