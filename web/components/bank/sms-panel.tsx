'use client';

import { motion } from 'motion/react';
import { DeviceMobileIcon } from '@phosphor-icons/react/dist/ssr';
import type { OtpEvent } from '@/hooks/useBankEvents';
import { Panel, StatusPill } from './panel';

const TIME = new Intl.DateTimeFormat('en-IN', { hour: '2-digit', minute: '2-digit' });

// Stands in for the customer's registered phone: shows the OTP SMS the bank "sent"
export function SmsPanel({ bankName, otp }: { bankName: string; otp: OtpEvent }) {
  return (
    <Panel
      title="Registered mobile · SMS"
      badge={
        otp.status === 'verified' ? (
          <StatusPill tone="green">OTP verified</StatusPill>
        ) : (
          <StatusPill tone="amber">awaiting OTP</StatusPill>
        )
      }
    >
      <motion.div
        key={otp.code}
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-start gap-3"
      >
        <div className="bg-muted text-muted-foreground flex shrink-0 flex-col items-center gap-1 rounded-lg px-3 py-2">
          <DeviceMobileIcon weight="bold" className="size-5" />
          <span className="font-mono text-xs">{otp.to_masked}</span>
        </div>
        <div className="bg-muted/60 max-w-md rounded-2xl rounded-tl-sm px-4 py-2.5 text-sm">
          <p className="text-muted-foreground mb-1 text-xs font-semibold">
            {bankName} · {TIME.format(new Date(otp.ts * 1000))}
          </p>
          <p>
            <span className="font-mono text-base font-bold tracking-[0.3em]">{otp.code}</span> is
            your OTP for {bankName} phone banking verification. Do not share it with anyone except
            the bank&apos;s call centre agent on this call.
          </p>
        </div>
      </motion.div>
    </Panel>
  );
}
