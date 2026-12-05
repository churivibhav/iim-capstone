'use client';

import { useMemo } from 'react';
import { useSessionContext, useTextStream } from '@livekit/components-react';

// Live events the agent publishes on this topic (see agent/src/ui_events.py)
const TOPIC = 'bank.events';
const MAX_ACTIVITY = 50;

export type CardStatus = 'active' | 'blocked' | string;

export interface CustomerCard {
  last4: string;
  network: string;
  variant: string;
  status: CardStatus;
  issued_on: string;
}

export interface CustomerRecord {
  type: 'customer';
  verified: boolean;
  name: string;
  customer_id: string;
  account_masked: string;
  account_type: string;
  branch: string;
  mobile_masked: string;
  address: string;
  language_pref: string;
  /** only present once the caller has asked for their balance */
  balance?: string;
  cards: CustomerCard[];
}

export interface ActivityEvent {
  type: 'activity';
  id: string;
  tool: string;
  status: 'started' | 'ok' | 'error';
  summary: string;
  duration_ms?: number;
  ts: number;
}

interface LanguageEvent {
  type: 'language';
  code: string;
}

/** A simulated SMS to the registered mobile when the caller is on another number */
export interface OtpEvent {
  type: 'otp';
  status: 'sent' | 'verified';
  to_masked?: string;
  code?: string;
  ts: number;
}

export interface HandoffEvent {
  type: 'handoff';
  status: 'transferring' | 'connected';
  agent_name: string;
  reason?: string;
}

interface CallEndedEvent {
  type: 'call_ended';
  reason: string;
}

type BankEvent =
  | CustomerRecord
  | ActivityEvent
  | LanguageEvent
  | OtpEvent
  | HandoffEvent
  | CallEndedEvent;

export function useBankEvents() {
  const { room } = useSessionContext();
  const { textStreams } = useTextStream(TOPIC, { room });

  return useMemo(() => {
    let customer: CustomerRecord | null = null;
    let language = 'en-IN';
    let otp: OtpEvent | null = null;
    let otpVerified = false;
    let handoff: HandoffEvent | null = null;
    let callEnded: CallEndedEvent | null = null;
    const activity: ActivityEvent[] = [];

    for (const stream of textStreams) {
      let event: BankEvent;
      try {
        event = JSON.parse(stream.text);
      } catch {
        continue; // a partial or malformed message; skip it
      }
      if (event.type === 'customer') customer = event;
      else if (event.type === 'language') language = event.code;
      else if (event.type === 'activity') activity.push(event);
      else if (event.type === 'handoff') handoff = event;
      else if (event.type === 'call_ended') callEnded = event;
      else if (event.type === 'otp') {
        // a 'verified' event marks the last SMS sent as verified
        if (event.status === 'sent') otp = event;
        otpVerified = event.status === 'verified';
      }
    }

    return {
      customer,
      language,
      otp: otp && otpVerified ? { ...otp, status: 'verified' as const } : otp,
      handoff,
      callEnded,
      activity: activity.slice(-MAX_ACTIVITY),
    };
  }, [textStreams]);
}
