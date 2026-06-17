"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV = [
  { href: "/", label: "Dashboard" },
  { href: "/market", label: "Market" },
  { href: "/contracts", label: "Contracts" },
  { href: "/database", label: "Database" },
];

export function Sidebar() {
  const pathname = usePathname();
  return (
    <aside className="w-48 shrink-0 bg-zinc-900 text-white flex flex-col min-h-screen border-r border-zinc-800">
      <div className="px-4 py-5 border-b border-zinc-800">
        <p className="text-xs font-bold tracking-widest text-zinc-500 uppercase">
          ProjectX
        </p>
        <h1 className="text-sm font-semibold text-zinc-100 mt-0.5">
          Market Data
        </h1>
      </div>
      <nav className="flex-1 py-3 px-2 space-y-0.5">
        {NAV.map(({ href, label }) => (
          <Link
            key={href}
            href={href}
            className={`flex items-center px-3 py-2 rounded text-sm transition-colors ${
              pathname === href
                ? "bg-blue-600 text-white"
                : "text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100"
            }`}
          >
            {label}
          </Link>
        ))}
      </nav>
      <div className="px-4 py-3 border-t border-zinc-800 text-xs text-zinc-600">
        Phase 1
      </div>
    </aside>
  );
}
