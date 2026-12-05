'use client';

import { useState } from 'react';
import {
  useAgent,
  useSessionContext,
  useSessionMessages,
  useVoiceAssistant,
} from '@livekit/components-react';
import { EyeIcon, EyeSlashIcon } from '@phosphor-icons/react/dist/ssr';
import { AgentAudioVisualizerBar } from '@/components/agents-ui/agent-audio-visualizer-bar';
import { AgentChatTranscript } from '@/components/agents-ui/agent-chat-transcript';
import { AgentControlBar } from '@/components/agents-ui/agent-control-bar';
import type { HandoffEvent } from '@/hooks/useBankEvents';
import { StatusPill } from './panel';

const LANGUAGE_BADGES: { [code: string]: string } = {
  'en-IN': 'EN · English',
  'hi-IN': 'हिं · Hindi',
  'mr-IN': 'मरा · Marathi',
  'gu-IN': 'ગુજ · Gujarati',
};

const AGENT_STATE_LABELS: { [state: string]: string } = {
  listening: 'Listening',
  thinking: 'Thinking…',
  speaking: 'Speaking',
};

function CallerNumber({ number }: { number: string }) {
  const [isMasked, setIsMasked] = useState(true);
  const Icon = isMasked ? EyeIcon : EyeSlashIcon;

  return (
    <p className="text-muted-foreground mt-1 flex items-center gap-1.5 text-xs">
      Caller
      <span className="text-foreground font-mono">
        +91 {isMasked ? `••••••${number.slice(-4)}` : number}
      </span>
      <button
        type="button"
        onClick={() => setIsMasked(!isMasked)}
        aria-label={isMasked ? 'Show caller number' : 'Hide caller number'}
        title={isMasked ? 'Show caller number' : 'Hide caller number'}
        className="hover:text-foreground rounded p-0.5"
      >
        <Icon weight="bold" className="size-3.5" />
      </button>
    </p>
  );
}

export function CallPanel({
  bankName,
  language,
  callerNumber,
  handoff,
}: {
  bankName: string;
  language: string;
  callerNumber: string;
  handoff: HandoffEvent | null;
}) {
  const session = useSessionContext();
  const { messages } = useSessionMessages(session);
  const agent = useAgent();
  const { state, audioTrack } = useVoiceAssistant();
  const [isChatOpen, setIsChatOpen] = useState(false);
  // the agent's name changes once a transferred call is picked up
  const agentName = handoff?.status === 'connected' ? handoff.agent_name : 'Priya';

  return (
    <section className="bg-card flex min-h-[36rem] flex-col overflow-hidden rounded-xl border lg:min-h-0">
      <header className="flex items-start justify-between gap-3 border-b p-5">
        <div>
          <h2 className="text-lg font-semibold">{agentName}</h2>
          <p className="text-muted-foreground text-xs">
            {bankName} · {AGENT_STATE_LABELS[agent.state] ?? 'Connecting…'}
          </p>
          {callerNumber && <CallerNumber number={callerNumber} />}
        </div>
        <div className="flex flex-col items-end gap-1.5">
          <StatusPill tone={agent.isConnected ? 'green' : 'amber'}>
            {agent.isConnected ? 'Connected' : 'Waiting for agent'}
          </StatusPill>
          <StatusPill tone="blue">{LANGUAGE_BADGES[language] ?? language}</StatusPill>
          {handoff && (
            <StatusPill tone="amber">
              {handoff.status === 'connected'
                ? `Transferred to ${handoff.agent_name}`
                : 'Transferring…'}
            </StatusPill>
          )}
        </div>
      </header>

      <div className="flex h-24 shrink-0 items-center justify-center border-b">
        <AgentAudioVisualizerBar size="sm" state={state} audioTrack={audioTrack} barCount={5}>
          <span className="min-h-2.5 w-2.5 rounded-full bg-current/10 transition-colors duration-250 ease-linear data-[lk-highlighted=true]:bg-current" />
        </AgentAudioVisualizerBar>
      </div>

      {/* Live transcript of the call */}
      <div className="relative min-h-0 flex-1">
        {messages.length === 0 ? (
          <p className="text-muted-foreground shimmer shimmer-duration-2000 p-6 text-center text-sm">
            {agent.isConnected ? `${agentName} is listening, say hello` : 'Waiting for agent'}
          </p>
        ) : (
          <AgentChatTranscript
            agentState={state}
            messages={messages}
            className="absolute inset-0 **:data-[slot=message-scroller-content]:p-4"
          />
        )}
      </div>

      <div className="border-t p-3">
        <AgentControlBar
          variant="livekit"
          controls={{
            leave: true,
            microphone: true,
            chat: true,
            camera: false,
            screenShare: false,
          }}
          isChatOpen={isChatOpen}
          isConnected={session.isConnected}
          onDisconnect={session.end}
          onIsChatOpenChange={setIsChatOpen}
        />
      </div>
    </section>
  );
}
