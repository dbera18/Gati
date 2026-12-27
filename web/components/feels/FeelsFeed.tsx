"use client";

import { KeyboardEvent, useEffect, useRef, useState } from "react";
import EmptyFeed from "@/components/feed/EmptyFeed";
import { useFeed } from "@/components/feed/useFeed";
import { useApp } from "@/components/shell/AppProvider";
import Button from "@/components/ui/Button";
import { ArrowIcon } from "@/components/ui/Icons";
import FeelCard from "./FeelCard";

// Fills the space between the top bar and, on phones, the bottom bar.
const area = "fixed inset-x-0 top-16 bottom-[calc(3.8rem+env(safe-area-inset-bottom))] md:bottom-0";

const arrowButton =
  "flex size-12 items-center justify-center rounded-full bg-surface-2 text-text transition hover:bg-line active:scale-95 disabled:pointer-events-none disabled:opacity-30";

// Workout videos, one per screen. Scroll or swipe to move to the next one.
export default function FeelsFeed() {
  const { unit } = useApp();
  const { items, error, loaded, retry } = useFeed({ stories: false });
  const videos = items.flatMap((item) => (item.kind === "activity" && item.data.video ? [item.data] : []));
  const scroller = useRef<HTMLUListElement>(null);
  const [current, setCurrent] = useState(0);
  const [muted, setMuted] = useState(true); // browsers only autoplay videos that start silent

  // Watch which video is mostly on screen. Only that one plays.
  useEffect(() => {
    const list = scroller.current;
    if (!list) return;
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) setCurrent(Number((entry.target as HTMLElement).dataset.index));
        }
      },
      { root: list, threshold: 0.6 },
    );
    for (const child of list.children) observer.observe(child);
    return () => observer.disconnect();
  }, [videos.length]);

  function goTo(index: number) {
    scroller.current?.children[index]?.scrollIntoView({ block: "start" });
  }

  function onKeyDown(event: KeyboardEvent) {
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    if (!step) return;
    event.preventDefault();
    goTo(current + step);
  }

  if (!loaded) return <main className={`${area} bg-bg`} aria-busy="true" aria-label="Loading videos" />;

  if (videos.length === 0) {
    return (
      <main className="mx-auto w-full max-w-2xl px-4 pt-14 sm:px-6">
        <h1 className="sr-only">Feels</h1>
        {error ? (
          <div role="alert" className="flex flex-col items-start gap-4 rounded-3xl bg-danger-bg p-6 text-text">
            <p>{error}</p>
            <Button variant="secondary" onClick={retry}>Try again</Button>
          </div>
        ) : (
          <EmptyFeed
            emoji="🎬"
            title="No videos yet"
            text="Log an activity and add a video to see it here."
            action="Log an activity"
            kind="activity"
          />
        )}
      </main>
    );
  }

  return (
    <main className={`${area} bg-bg`}>
      <h1 className="sr-only">Feels</h1>
      <ul
        ref={scroller}
        tabIndex={0}
        aria-label="Workout videos"
        onKeyDown={onKeyDown}
        className="h-full snap-y snap-mandatory overflow-y-auto overscroll-contain motion-safe:scroll-smooth [scrollbar-width:none] focus:outline-none"
      >
        {videos.map((activity, i) => (
          <li key={activity.id} data-index={i} className="h-full snap-start snap-always md:py-5">
            <FeelCard
              activity={activity}
              unit={unit}
              active={i === current}
              nearby={Math.abs(i - current) <= 1}
              muted={muted}
              onToggleMuted={() => setMuted((m) => !m)}
            />
          </li>
        ))}
      </ul>

      {/* Arrows for people using a mouse */}
      <div className="absolute right-6 top-1/2 hidden -translate-y-1/2 flex-col gap-3 md:flex">
        <button type="button" aria-label="Previous video" disabled={current === 0} onClick={() => goTo(current - 1)} className={arrowButton}>
          <ArrowIcon className="rotate-180" />
        </button>
        <button type="button" aria-label="Next video" disabled={current >= videos.length - 1} onClick={() => goTo(current + 1)} className={arrowButton}>
          <ArrowIcon />
        </button>
      </div>
    </main>
  );
}
