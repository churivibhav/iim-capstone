'use client';

import { useBankEvents } from '@/hooks/useBankEvents';
import { cn } from '@/lib/shadcn/utils';
import { ActivityLog } from './activity-log';
import { CallPanel } from './call-panel';
import { CustomerRecord } from './customer-record';

export const BANK_NAME = 'Sahyadri Bank';

export function BankDashboard({ className, ref, ...props }: React.ComponentProps<'div'>) {
  const { customer, activity, language } = useBankEvents();

  return (
    <div
      ref={ref}
      className={cn(
        // top padding clears the fixed LiveKit header from app/layout.tsx
        'bg-muted/40 flex flex-col gap-4 overflow-y-auto p-4 md:pt-20 lg:overflow-hidden lg:px-6 lg:pb-6',
        className
      )}
      {...props}
    >
      <h1 className="text-2xl font-bold tracking-tight">
        {BANK_NAME}{' '}
        <span className="text-muted-foreground font-normal">· Customer Service Demo</span>
      </h1>

      {/* one row that fills the remaining height, so panels scroll inside rather than grow */}
      <div className="grid gap-4 lg:min-h-0 lg:flex-1 lg:grid-cols-3 lg:grid-rows-[minmax(0,1fr)]">
        <CallPanel bankName={BANK_NAME} language={language} />

        <div className="flex min-h-[36rem] flex-col gap-4 lg:col-span-2 lg:min-h-0">
          <CustomerRecord customer={customer} />
          <ActivityLog activity={activity} />
        </div>
      </div>
    </div>
  );
}
