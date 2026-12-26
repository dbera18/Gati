"use client";

import { useEffect, useState } from "react";
import { checkVideoFile, getFeatures } from "@/lib/api";
import Button from "@/components/ui/Button";
import Field from "@/components/ui/Field";
import { input } from "@/components/ui/styles";

type Props = {
  id: string;
  file: File | null;
  onChange: (file: File | null) => void;
  disabled?: boolean;
};

// Choose a workout video. Shows nothing when the backend has video uploads turned off.
export default function VideoField({ id, file, onChange, disabled }: Props) {
  const [enabled, setEnabled] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    getFeatures()
      .then((features) => !cancelled && setEnabled(features.video_uploads))
      .catch(() => {}); // can't ask, so leave the field hidden
    return () => {
      cancelled = true;
    };
  }, []);

  if (!enabled) return null;

  return (
    <Field
      id={id}
      label="A video"
      optional
      error={error}
      footer={!error && !file && <p className="text-sm text-muted">MP4 or MOV, up to 200 MB</p>}
    >
      {file ? (
        <div className="flex items-center gap-3 rounded-2xl border border-line bg-surface-2/60 p-2 pl-4">
          <p className="min-w-0 flex-1 truncate text-[0.9375rem] font-medium text-text">
            <span aria-hidden className="mr-2">🎬</span>
            {file.name}
            <span className="ml-2 text-muted">{(file.size / 1024 / 1024).toFixed(1)} MB</span>
          </p>
          <Button variant="ghost" disabled={disabled} onClick={() => onChange(null)}>
            Remove
          </Button>
        </div>
      ) : (
        <input
          id={id}
          type="file"
          accept="video/mp4,video/quicktime,.mp4,.mov"
          aria-invalid={!!error}
          aria-describedby={`${id}-error`}
          className={input + " cursor-pointer file:mr-4 file:rounded-full file:border-0 file:bg-surface file:px-4 file:py-1.5 file:text-sm file:font-semibold file:text-text"}
          onChange={(e) => {
            const chosen = e.target.files?.[0] ?? null;
            const problem = chosen && checkVideoFile(chosen);
            setError(problem);
            if (problem) e.target.value = "";
            onChange(problem ? null : chosen);
          }}
        />
      )}
    </Field>
  );
}
