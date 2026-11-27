import * as React from "react";
import * as ProgressPrimitive from "@radix-ui/react-progress";
import { cn } from "@/lib/utils";

/* shadcn-style Progress (Radix). Track uses the raised surface + inner hairline,
   indicator is the single accent unless `tone` overrides; animated width via expo-out. */

const progressTone: Record<string, string> = {
  default: "bg-accent",
  neutral: "bg-white/55",
  warn: "bg-warning",
  danger: "bg-danger",
  info: "bg-info",
};

const Progress = React.forwardRef<
  React.ElementRef<typeof ProgressPrimitive.Root>,
  React.ComponentPropsWithoutRef<typeof ProgressPrimitive.Root> & {
    tone?: keyof typeof progressTone;
    instant?: boolean;
  }
>(({ className, value, tone = "default", instant, ...props }, ref) => (
  <ProgressPrimitive.Root
    ref={ref}
    className={cn(
      "relative h-1.5 w-full overflow-hidden rounded-full bg-raised ring-1 ring-inset ring-line",
      className,
    )}
    value={value ?? 0}
    {...props}
  >
    <ProgressPrimitive.Indicator
      className={cn("h-full rounded-full", progressTone[tone])}
      style={{
        width: `${Math.min(100, Math.max(0, value ?? 0))}%`,
        transition: instant ? undefined : "width .6s cubic-bezier(.16,1,.3,1)",
      }}
    />
  </ProgressPrimitive.Root>
));
Progress.displayName = "Progress";

export { Progress };
