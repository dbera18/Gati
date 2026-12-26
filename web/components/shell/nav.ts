import { HomeIcon, PulseIcon } from "@/components/ui/Icons";

// Reels (/reels) and Profile (/profile) are hidden until they are built.
// To bring one back, add it here and to BottomNav.tsx.
export const NAV_ITEMS = [
  { href: "/", label: "Home", Icon: HomeIcon },
  { href: "/activities", label: "Activities", Icon: PulseIcon },
] as const;
