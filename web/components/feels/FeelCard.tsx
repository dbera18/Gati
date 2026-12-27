"use client";

import { useEffect, useRef, useState } from "react";
import { Activity, findActivityType, videoUrl } from "@/lib/api";
import { DistanceUnit, formatDistance, formatDuration, formatPace } from "@/lib/format";
import { PlayIcon, SoundIcon, SoundOffIcon } from "@/components/ui/Icons";
import PurposeTag from "@/components/ui/PurposeTag";
import SampleTag from "@/components/ui/SampleTag";

type Props = {
  activity: Activity;
  unit: DistanceUnit;
  active: boolean; // the one on screen
  nearby: boolean; // on screen or next to it, so worth loading
  muted: boolean;
  onToggleMuted: () => void;
};

export default function FeelCard({ activity, unit, active, nearby, muted, onToggleMuted }: Props) {
  const video = useRef<HTMLVideoElement>(null);
  const [playing, setPlaying] = useState(false);
  const type = findActivityType(activity.activity_type);
  const author = activity.display_name || "Anonymous";
  const stats = [
    activity.distance_m ? formatDistance(activity.distance_m, unit) : null,
    formatDuration(activity.duration_s),
    activity.pace_s_per_km ? formatPace(activity.pace_s_per_km, unit) : null,
  ].filter(Boolean);

  // Play when this video comes on screen. Pause and rewind when it leaves.
  useEffect(() => {
    const element = video.current;
    if (!element) return;
    if (!active) {
      element.pause();
      element.currentTime = 0;
      return;
    }
    // People who ask their device for less motion press play themselves.
    const lessMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!lessMotion) element.play().catch(() => {}); // the browser said no, so the play button stays visible
    // Next.js keeps a page alive when you leave it, so stop the video and its sound.
    return () => element.pause();
  }, [active]);

  function togglePlay() {
    const element = video.current;
    if (!element) return;
    if (element.paused) element.play().catch(() => {});
    else element.pause();
  }

  return (
    <article className="relative mx-auto h-full w-full overflow-hidden bg-black text-white md:aspect-[9/16] md:w-auto md:rounded-[1.75rem]">
      <video
        ref={video}
        src={videoUrl(activity.video!)}
        muted={muted}
        loop
        playsInline
        preload={nearby ? "auto" : "none"}
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
        aria-label={`Video from ${author}, who ${type.phrase}`}
        className="size-full object-contain"
      />

      {/* The whole video is a play/pause button */}
      <button
        type="button"
        tabIndex={active ? 0 : -1}
        onClick={togglePlay}
        aria-label={playing ? "Pause" : "Play"}
        className="absolute inset-0 flex items-center justify-center"
      >
        {!playing && (
          <span className="flex size-20 items-center justify-center rounded-full bg-black/50 backdrop-blur-sm">
            <PlayIcon width={36} height={36} />
          </span>
        )}
      </button>

      <button
        type="button"
        tabIndex={active ? 0 : -1}
        onClick={onToggleMuted}
        aria-label={muted ? "Turn sound on" : "Turn sound off"}
        className="absolute right-4 top-4 flex size-11 items-center justify-center rounded-full bg-black/50 backdrop-blur-sm transition active:scale-95"
      >
        {muted ? <SoundOffIcon width={22} height={22} /> : <SoundIcon width={22} height={22} />}
      </button>

      <div className="pointer-events-none absolute inset-x-0 bottom-0 bg-linear-to-t from-black/85 via-black/50 to-transparent px-5 pb-5 pt-20">
        <p className="font-semibold">
          <span aria-hidden className="mr-1.5">{type.emoji}</span>
          {author} <span className="font-normal text-white/80">{type.phrase}</span>
        </p>
        <p className="mt-1 text-lg font-semibold tabular-nums">{stats.join(" · ")}</p>
        {activity.note && <p className="mt-1.5 line-clamp-2 break-words text-[0.9375rem] text-white/90">{activity.note}</p>}
        {(activity.purpose || activity.is_sample) && (
          <div className="mt-3 flex flex-wrap gap-2">
            <PurposeTag value={activity.purpose} size="sm" />
            {activity.is_sample && <SampleTag />}
          </div>
        )}
      </div>
    </article>
  );
}
