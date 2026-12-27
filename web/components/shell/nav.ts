import { HomeIcon, PulseIcon, ReelsIcon } from "@/components/ui/Icons";

// Profile (/profile) is hidden until it is built.
// To bring it back, add it here and to BottomNav.tsx.
export const NAV_ITEMS = [
  { href: "/", label: "Home", Icon: HomeIcon },
  // Only shown when the backend has video uploads turned on.
  { href: "/feels", label: "Feels", Icon: ReelsIcon },
  { href: "/activities", label: "Activities", Icon: PulseIcon },
] as const;
