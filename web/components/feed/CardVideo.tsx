"use client";

import { useEffect, useRef } from "react";

// A normal video player inside an activity card.
export default function CardVideo({ src, label }: { src: string; label: string }) {
  const video = useRef<HTMLVideoElement>(null);

  // Next.js keeps a page alive when you leave it, so stop the video and its sound.
  useEffect(() => {
    const element = video.current;
    return () => element?.pause();
  }, []);

  return (
    <video
      ref={video}
      // "#t=0.1" makes the browser show an early frame instead of a blank box
      src={`${src}#t=0.1`}
      controls
      playsInline
      preload="metadata"
      aria-label={label}
      className="mx-auto mt-6 max-h-[36rem] max-w-full rounded-2xl bg-black"
    />
  );
}
