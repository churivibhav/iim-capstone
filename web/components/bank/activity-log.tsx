'use client';

import { useEffect, useRef } from 'react';
import { motion } from 'motion/react';
import type { ActivityEvent } from '@/hooks/useBankEvents';
import { cn } from '@/lib/shadcn/utils';
import { Panel } from './panel';

const MAX_ROWS = 50;

const STATUS_STYLES: { [status in ActivityEvent['status']]: string } = {
  started: 'text-muted-foreground',
  ok: 'text-emerald-600 dark:text-emerald-400',
  error: 'text-red-600 dark:text-red-400',
};

export function ActivityLog({ activity }: { activity: ActivityEvent[] }) {
  const scrollRef = useRef<HTMLDivElement>(null);

  // keep the newest row in view
  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' });
  }, [activity.length]);

  return (
    <Panel
      title="Activity"
      badge={
        <span className="text-muted-foreground font-mono text-xs">
          {activity.length}/{MAX_ROWS}
        </span>
      }
      className="flex-1"
    >
      <div ref={scrollRef} className="min-h-0 flex-1 overflow-y-auto rounded-lg border">
        {activity.length === 0 ? (
          <p className="text-muted-foreground py-8 text-center text-sm">
            The agent&apos;s actions will appear here.
          </p>
        ) : (
          <table className="w-full font-mono text-xs">
            <tbody className="divide-border divide-y">
              {activity.map((event) => (
                <motion.tr
                  key={`${event.id}-${event.status}`}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.25 }}
                >
                  <td className={cn('w-16 px-3 py-2 align-top', STATUS_STYLES[event.status])}>
                    {event.status}
                  </td>
                  <td className="w-48 px-3 py-2 align-top whitespace-nowrap">{event.tool}</td>
                  <td className="px-3 py-2 align-top break-words">{event.summary}</td>
                  <td className="text-muted-foreground w-16 px-3 py-2 text-right align-top whitespace-nowrap">
                    {event.duration_ms === undefined ? '–' : `${event.duration_ms} ms`}
                  </td>
                </motion.tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </Panel>
  );
}
