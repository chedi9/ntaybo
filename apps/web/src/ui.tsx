import { ReactNode } from "react";

export type Lang = "fr" | "ar";

/* One consistent outline icon family: 24px grid, 2px stroke, round caps and joins. */
export type IconName =
  | "arrow" | "chevron" | "check" | "plus" | "clock" | "users" | "level" | "wallet"
  | "globe" | "search" | "alert" | "checkCircle" | "play" | "pin" | "bolt" | "cupcake"
  | "x" | "swap" | "calendar" | "sun" | "moon" | "coffee" | "list" | "copy" | "share" | "book";

const ICON_PATHS: Record<IconName, ReactNode> = {
  x: <path d="M6 6l12 12M18 6L6 18" />,
  swap: <path d="M4 8h14l-3-3M20 16H6l3 3" />,
  calendar: (<><rect x="3.5" y="5" width="17" height="15" rx="3" /><path d="M3.5 10h17M8 3v4M16 3v4" /></>),
  sun: (<><circle cx="12" cy="12" r="3.8" /><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6L7 7M17 17l1.4 1.4M18.4 5.6L17 7M7 17l-1.4 1.4" /></>),
  moon: <path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.500 10.500z" />,
  coffee: (<><path d="M5 9h11v5a5 5 0 0 1-5 5h-1a5 5 0 0 1-5-5z" /><path d="M16 10.5h1.500a2.500 2.500 0 0 1 0 5H16M8.500 3.500v2M12 3.500v2" /></>),
  list: (<><rect x="4" y="3.5" width="16" height="17" rx="3" /><path d="M8 9l1.500 1.500L12 8M8 15l1.500 1.500L12 14M14.500 9.500H17M14.500 15.500H17" /></>),
  copy: (<><rect x="8.500" y="8.500" width="11" height="11" rx="2.500" /><path d="M15.500 8.500V7A2.500 2.500 0 0 0 13 4.500H7A2.500 2.500 0 0 0 4.500 7v6A2.500 2.500 0 0 0 7 15.500h1.500" /></>),
  share: (<><circle cx="6.500" cy="12" r="2.500" /><circle cx="17.500" cy="6" r="2.500" /><circle cx="17.500" cy="18" r="2.500" /><path d="M8.700 10.800l6.600-3.600M8.700 13.200l6.600 3.600" /></>),
  book: (<><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H12v16H6.5A2.5 2.5 0 0 0 4 21zM20 5.5A2.5 2.5 0 0 0 17.5 3H12v16h5.5A2.5 2.5 0 0 1 20 21z" /></>),
  arrow: <path d="M5 12h14M13 6l6 6-6 6" />,
  chevron: <path d="M15 6l-6 6 6 6" />,
  check: <path d="M5 12.5l4.5 4.5L19 7.5" />,
  plus: <path d="M12 5v14M5 12h14" />,
  clock: (<><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>),
  users: (<><circle cx="9.5" cy="8" r="3.2" /><path d="M3.5 20v-1.5A3.5 3.5 0 0 1 7 15h5a3.5 3.5 0 0 1 3.5 3.5V20" /><path d="M16 5.3a3.2 3.2 0 0 1 0 5.4M20.5 20v-1.2a3.2 3.2 0 0 0-2.4-3.1" /></>),
  level: <path d="M6 20v-5M12 20V10M18 20V4" />,
  wallet: (<><rect x="3" y="6" width="18" height="13" rx="3" /><path d="M21 12.5h-4.5a1.5 1.5 0 0 0 0 3H21M6 6l9-2.5V6" /></>),
  globe: (<><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18" /></>),
  search: (<><circle cx="11" cy="11" r="6.5" /><path d="M16 16l4.5 4.5" /></>),
  alert: (<><circle cx="12" cy="12" r="9" /><path d="M12 7.5v5.5M12 16.5h.01" /></>),
  checkCircle: (<><circle cx="12" cy="12" r="9" /><path d="M8.5 12.5l2.5 2.5 4.5-5" /></>),
  play: (<><circle cx="12" cy="12" r="9" /><path d="M10 8.5v7l6-3.5z" /></>),
  pin: (<><path d="M12 21s6.5-5.6 6.5-11a6.5 6.5 0 1 0-13 0c0 5.4 6.5 11 6.5 11z" /><circle cx="12" cy="10" r="2.3" /></>),
  bolt: <path d="M13 3L5.5 13.5H12L11 21l7.5-10.5H12z" />,
  cupcake: (<><path d="M6.5 13h11l-1.2 7H7.7zM10 14.5l.4 4M14 14.5l-.4 4" /><path d="M6 13a3 3 0 0 1 1.3-2.5A4.7 4.7 0 0 1 12 6a4.7 4.7 0 0 1 4.700 4.500A3 3 0 0 1 18 13M12 6V4" /></>),
};

const DIRECTIONAL: IconName[] = ["arrow", "chevron"];

export function Icon({ name }: { name: IconName }) {
  return (
    <svg
      className={`icon${DIRECTIONAL.includes(name) ? " icon-dir" : ""}`}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {ICON_PATHS[name]}
    </svg>
  );
}


export function otherLang(lang: Lang): Lang {
  return lang === "ar" ? "fr" : "ar";
}

/* The "other" language shown as a secondary line. It is an inline, bidi-isolated run so the
   block itself keeps the page's start alignment instead of jumping to the opposite edge. */
export function Alt({ lang, children }: { lang: Lang; children: ReactNode }) {
  return (
    <span lang={otherLang(lang)} dir={lang === "ar" ? "ltr" : "rtl"}>
      {children}
    </span>
  );
}

/* Numbers + units keep their own order inside RTL text ("30 min", "≈ 6.5 TND"). */
export function Num({ children }: { children: ReactNode }) {
  return <bdi dir="ltr">{children}</bdi>;
}
