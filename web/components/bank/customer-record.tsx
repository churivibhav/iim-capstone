'use client';

import { motion } from 'motion/react';
import type { CustomerCard, CustomerRecord as Record } from '@/hooks/useBankEvents';
import { cn } from '@/lib/shadcn/utils';
import { Panel, StatusPill } from './panel';

const LANGUAGE_NAMES: { [code: string]: string } = {
  'en-IN': 'English',
  'hi-IN': 'Hindi',
  'mr-IN': 'Marathi',
  'gu-IN': 'Gujarati',
};

// Briefly highlights its content whenever `value` changes, to draw the eye to updates
function Flash({
  value,
  className,
  children,
}: {
  value: string;
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <motion.div
      key={value}
      initial={{ backgroundColor: 'rgba(250, 204, 21, 0.35)' }}
      animate={{ backgroundColor: 'rgba(250, 204, 21, 0)' }}
      transition={{ duration: 2, ease: 'easeOut' }}
      className={cn('-mx-2 rounded-md px-2', className)}
    >
      {children}
    </motion.div>
  );
}

const INR = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' });

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="grid grid-cols-[7rem_1fr] items-baseline gap-3 py-1.5 text-sm">
      <span className="text-muted-foreground">{label}</span>
      <div className="font-medium">{children}</div>
    </div>
  );
}

function cardTone(card: CustomerCard, today: string) {
  if (card.status === 'blocked') return { tone: 'red', label: 'BLOCKED' } as const;
  if (card.issued_on === today) return { tone: 'blue', label: 'NEW · SHIPPING' } as const;
  return { tone: 'green', label: card.status.toUpperCase() } as const;
}

export function CustomerRecord({ customer }: { customer: Record | null }) {
  const today = new Date().toISOString().slice(0, 10);

  return (
    <Panel
      title="Customer Record"
      badge={
        customer ? (
          <StatusPill tone="green">verified</StatusPill>
        ) : (
          <StatusPill tone="muted">not verified</StatusPill>
        )
      }
    >
      {!customer ? (
        <p className="text-muted-foreground shimmer shimmer-duration-2000 py-8 text-center text-sm">
          Waiting for the caller to be verified…
        </p>
      ) : (
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="grid gap-x-8 md:grid-cols-2"
        >
          <div>
            <Field label="Name">{customer.name}</Field>
            <Field label="Customer ID">
              <span className="font-mono">{customer.customer_id}</span>
            </Field>
            <Field label="Account">
              <span className="font-mono">{customer.account_masked}</span>
              <span className="text-muted-foreground ml-2 font-normal">
                {customer.account_type}
              </span>
            </Field>
            <Field label="Branch">{customer.branch}</Field>
            <Field label="Mobile">
              <span className="font-mono">{customer.mobile_masked}</span>
            </Field>
            <Field label="Language">
              {LANGUAGE_NAMES[customer.language_pref] ?? customer.language_pref}
            </Field>
            {customer.balance !== undefined && (
              <Field label="Balance">
                <Flash value={customer.balance} className="font-mono text-base">
                  {INR.format(Number(customer.balance))}
                </Flash>
              </Field>
            )}
            <Field label="Address">
              <Flash value={customer.address}>{customer.address}</Flash>
            </Field>
          </div>

          <div className="mt-4 md:mt-0">
            <p className="text-muted-foreground mb-2 text-xs font-semibold tracking-wider uppercase">
              Credit cards
            </p>
            <ul className="divide-border divide-y rounded-lg border">
              {customer.cards.map((card) => {
                const { tone, label } = cardTone(card, today);
                return (
                  <li key={card.last4}>
                    <Flash
                      value={`${card.last4}:${card.status}`}
                      className="mx-0 flex items-center justify-between gap-3 rounded-none px-3 py-2.5"
                    >
                      <div>
                        <p className="font-mono text-sm">•••• {card.last4}</p>
                        <p className="text-muted-foreground text-xs">
                          {card.network} {card.variant}
                        </p>
                      </div>
                      <StatusPill tone={tone}>{label}</StatusPill>
                    </Flash>
                  </li>
                );
              })}
              {customer.cards.length === 0 && (
                <li className="text-muted-foreground px-3 py-2.5 text-sm">No credit cards</li>
              )}
            </ul>
          </div>
        </motion.div>
      )}
    </Panel>
  );
}
