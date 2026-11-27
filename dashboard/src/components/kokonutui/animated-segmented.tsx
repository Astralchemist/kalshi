import * as React from "react";
import { cn } from "@/lib/utils";

/* KokonutUI-style AnimatedSegmented — pill indicator slides between options
   using absolute-positioned measurement + expo-out motion.
   (Kokonut "AnimatedTabs" pattern applied as a lightweight control.) */

export function AnimatedSegmented<T extends string>({
  options,
  value,
  onChange,
  className,
  size = "sm",
}: {
  options: { value: T; label: React.ReactNode; disabled?: boolean }[];
  value: T;
  onChange: (v: T) => void;
  className?: string;
  size?: "sm" | "xs";
}) {
  const refs = React.useRef<Record<string, HTMLButtonElement | null>>({});
  const [ind, setInd] = React.useState({ left: 0, width: 0 });

  React.useLayoutEffect(() => {
    const el = refs.current[value];
    if (!el) return;
    setInd({ left: el.offsetLeft, width: el.offsetWidth });
  }, [value, options.length, size]);

  return (
    <div
      className={cn(
        "relative inline-flex items-center rounded-full bg-raised ring-1 ring-line p-0.5",
        className,
      )}
      role="tablist"
    >
      <span
        aria-hidden
        className="absolute bottom-0.5 top-0.5 rounded-full bg-white/10 ring-1 ring-white/15"
        style={{
          left: ind.left,
          width: ind.width,
          transition: "left .35s cubic-bezier(.16,1,.3,1), width .35s cubic-bezier(.16,1,.3,1)",
        }}
      />
      {options.map((o) => (
        <button
          key={o.value}
          ref={(r) => { refs.current[o.value] = r; }}
          role="tab"
          aria-selected={o.value === value}
          disabled={o.disabled}
          onClick={() => !o.disabled && onChange(o.value)}
          className={cn(
            "relative z-10 rounded-full font-medium transition-colors",
            size === "xs" ? "px-2 py-0.5 text-[10px]" : "px-2.5 py-0.5 text-[11px]",
            o.disabled ? "text-fg-dim" : o.value === value ? "text-foreground" : "text-fg-muted hover:text-foreground",
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}
