'use client';

import { useEffect, useRef, useState } from 'react';
import type { ComponentProps } from 'react';
import Link from 'next/link';
import { Track } from 'livekit-client';
import { motion } from 'motion/react';
import { toast } from 'sonner';
import {
  useAgent,
  useLocalParticipant,
  useSessionMessages,
  useVoiceAssistant,
} from '@livekit/components-react';
import {
  ArrowClockwise,
  ChatText,
  Check,
  CheckCircle,
  ClipboardText,
  Copy,
  CurrencyDollar,
  Microphone,
  MicrophoneSlash,
  PaperPlaneRight,
  Quotes,
  Robot,
  ShieldCheck,
  ShieldWarning,
  Sparkle,
  SpeakerHigh,
  Storefront,
  User,
  Waveform,
} from '@phosphor-icons/react';
import { AgentAudioVisualizerWave } from '@/components/agents-ui/agent-audio-visualizer-wave';
import { Button } from '@/components/ui/button';

export type AssistantUiState =
  'ready' | 'connecting' | 'listening' | 'speaking' | 'ended' | 'permission';

function VoiceWaveVisualizer({ state, accent }: { state: AssistantUiState; accent: string }) {
  const { localParticipant } = useLocalParticipant();
  const { audioTrack: agentAudioTrack } = useVoiceAssistant();

  const localMicPub = localParticipant?.getTrackPublication(Track.Source.Microphone);

  const activeAudioTrack =
    state === 'listening'
      ? localMicPub && localParticipant
        ? {
            source: Track.Source.Microphone,
            participant: localParticipant,
            publication: localMicPub,
          }
        : undefined
      : agentAudioTrack;

  return (
    <div className="relative flex w-full flex-col items-center justify-center overflow-hidden rounded-2xl border border-slate-200/80 bg-white p-4 shadow-xs">
      <div className="relative flex h-24 w-full max-w-sm items-center justify-center">
        <AgentAudioVisualizerWave
          state={
            state === 'speaking' ? 'speaking' : state === 'listening' ? 'listening' : 'connecting'
          }
          audioTrack={activeAudioTrack}
          color={accent as `#${string}`}
          colorShift={0.25}
          lineWidth={3}
          className="h-full w-full"
        />
      </div>
    </div>
  );
}

function LiveTranscript({ className }: { className?: string }) {
  const { messages, send } = useSessionMessages();
  const { state: agentState } = useAgent();
  const { agentAttributes } = useVoiceAssistant();
  const scrollRef = useRef<HTMLDivElement>(null);
  const [inputText, setInputText] = useState('');
  const [copied, setCopied] = useState(false);

  const activeAgentAttr = agentAttributes?.active_agent || 'Anisha';
  const speakerLabel = activeAgentAttr.includes('Karan')
    ? '🟠 Karan speaking'
    : '🟢 Anisha speaking';

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTo({
        top: scrollRef.current.scrollHeight,
        behavior: 'smooth',
      });
    }
  }, [messages, agentState]);

  const handleSendMessage = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const trimmed = inputText.trim();
    if (!trimmed || !send) return;
    setInputText('');
    try {
      await send(trimmed);
    } catch (err) {
      console.error('Failed to send text message:', err);
    }
  };

  const handleCopyTranscript = () => {
    if (messages.length === 0) return;
    const text = messages
      .map((m) => {
        const isUser = m.from?.isLocal || m.type === 'userTranscript';
        const speaker = isUser ? 'User' : 'Assistant';
        return `${speaker}: ${m.message}`;
      })
      .join('\n\n');

    navigator.clipboard.writeText(text);
    setCopied(true);
    toast.success('Transcript copied to clipboard');
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-center justify-between px-1 text-xs">
        <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-800 shadow-2xs">
          {speakerLabel}
        </span>
      </div>
      <div
        className={[
          'flex h-[360px] flex-col overflow-hidden rounded-2xl border border-slate-200/80 bg-white p-4 shadow-xs',
          className,
        ]
          .filter(Boolean)
          .join(' ')}
      >
        <div className="mb-3 flex shrink-0 items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <div className="rounded-lg bg-[#2E7D32]/10 p-1.5 text-[#2E7D32]">
              <ChatText size={18} weight="fill" />
            </div>
            <div>
              <h4 className="text-xs font-semibold text-slate-900">Live Transcript</h4>
              <p className="text-[10px] text-slate-500">Real-time conversation feed</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {messages.length > 0 && (
              <button
                type="button"
                onClick={handleCopyTranscript}
                className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-medium text-slate-600 transition-colors hover:bg-slate-100"
                title="Copy Transcript"
              >
                {copied ? <Check size={12} className="text-emerald-600" /> : <Copy size={12} />}
                <span>{copied ? 'Copied' : 'Copy'}</span>
              </button>
            )}

            {agentState === 'speaking' ? (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-200/60 bg-amber-50 px-2.5 py-1 text-[11px] font-medium text-amber-700">
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-amber-500" />
                Speaking
              </span>
            ) : agentState === 'listening' ? (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200/60 bg-emerald-50 px-2.5 py-1 text-[11px] font-medium text-emerald-700">
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-emerald-600" />
                Listening
              </span>
            ) : agentState === 'thinking' ? (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-200/60 bg-blue-50 px-2.5 py-1 text-[11px] font-medium text-blue-700">
                <Sparkle size={12} className="animate-spin text-blue-600" />
                Thinking
              </span>
            ) : (
              <span className="text-[11px] font-medium text-slate-400">
                {messages.length} messages
              </span>
            )}
          </div>
        </div>

        <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto pr-1 text-xs">
          {messages.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center p-4 text-center">
              <div className="mb-2 rounded-full bg-[#2E7D32]/10 p-3 text-[#2E7D32]">
                <Quotes size={24} weight="fill" />
              </div>
              <p className="text-xs font-medium text-slate-700">No conversation messages yet</p>
              <p className="mt-1 max-w-[220px] text-[11px] text-slate-500">
                Start speaking into your mic or type a message below to talk to the assistant.
              </p>
            </div>
          ) : (
            messages.map((item) => {
              const isUser = item.from?.isLocal || item.type === 'userTranscript';
              const timeStr = item.timestamp
                ? new Date(item.timestamp).toLocaleTimeString([], {
                    hour: '2-digit',
                    minute: '2-digit',
                    second: '2-digit',
                  })
                : '';

              return (
                <div
                  key={item.id}
                  className={`flex flex-col ${isUser ? 'items-end' : 'items-start'}`}
                >
                  <div className="mb-1 flex items-center gap-1.5 text-[10px] text-slate-400">
                    {isUser ? (
                      <>
                        <span>{timeStr}</span>
                        <span className="font-semibold text-slate-700">You</span>
                        <User size={12} weight="bold" className="text-slate-600" />
                      </>
                    ) : (
                      <>
                        <Robot size={12} weight="bold" className="text-[#2E7D32]" />
                        <span className="font-semibold text-[#2E7D32]">Assistant</span>
                        <span>{timeStr}</span>
                      </>
                    )}
                  </div>
                  <div
                    className={`max-w-[88%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed ${
                      isUser
                        ? 'rounded-tr-none bg-[#2E7D32] text-white shadow-xs'
                        : 'rounded-tl-none border border-slate-200/80 bg-slate-100 text-slate-900'
                    }`}
                  >
                    {item.message}
                  </div>
                </div>
              );
            })
          )}

          {agentState === 'thinking' && (
            <div className="flex flex-col items-start">
              <div className="mb-1 flex items-center gap-1.5 text-[10px] text-slate-400">
                <Robot size={12} weight="bold" className="text-[#2E7D32]" />
                <span className="font-semibold text-[#2E7D32]">Assistant</span>
              </div>
              <div className="flex items-center gap-2 rounded-2xl rounded-tl-none border border-slate-200/80 bg-slate-100 px-3.5 py-2.5 text-xs text-slate-600">
                <Sparkle size={14} className="animate-spin text-[#2E7D32]" />
                <span>Thinking of response...</span>
              </div>
            </div>
          )}
        </div>

        <form
          onSubmit={handleSendMessage}
          className="mt-3 flex shrink-0 items-center gap-2 border-t border-slate-100 pt-3"
        >
          <input
            type="text"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            placeholder="Type a message or speak..."
            className="flex-1 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900 placeholder-slate-400 focus:border-[#2E7D32] focus:ring-2 focus:ring-[#2E7D32]/30 focus:outline-none"
          />
          <button
            type="submit"
            disabled={!inputText.trim()}
            className="inline-flex cursor-pointer items-center justify-center rounded-xl bg-[#2E7D32] p-2 text-white transition-colors hover:bg-[#24672A] disabled:cursor-not-allowed disabled:opacity-50"
            title="Send Message"
          >
            <PaperPlaneRight size={14} weight="fill" />
          </button>
        </form>
      </div>
    </div>
  );
}

interface VoiceAssistantStateScreenProps extends ComponentProps<'section'> {
  state: AssistantUiState;
  onPrimaryAction?: () => void;
  onSecondaryAction?: () => void;
  primaryLabel?: string;
  secondaryLabel?: string;
  showLanguageSelector?: boolean;
}

function FeatureCard({
  title,
  description,
  icon: Icon,
}: {
  title: string;
  description: string;
  icon: typeof Storefront;
}) {
  return (
    <div className="rounded-2xl border border-[#2E7D32]/12 bg-white/90 p-4 shadow-[0_10px_30px_rgba(46,125,50,0.08)]">
      <div className="mb-3 inline-flex rounded-xl bg-[#2E7D32]/10 p-2 text-[#2E7D32]">
        <Icon size={20} weight="fill" />
      </div>
      <h3 className="text-base font-semibold text-slate-900">{title}</h3>
      <p className="mt-1 text-sm leading-6 text-slate-600">{description}</p>
    </div>
  );
}

export function VoiceAssistantStateScreen({
  state,
  onPrimaryAction,
  onSecondaryAction,
  primaryLabel,
  secondaryLabel,
  showLanguageSelector = false,
  className,
  ...props
}: VoiceAssistantStateScreenProps) {
  const { agentAttributes } = useVoiceAssistant();
  const activeAgent = agentAttributes?.active_agent || 'Vyapaar Voice Assistant';

  const content = (() => {
    switch (state) {
      case 'connecting':
        return {
          title: 'Connecting...',
          subtitle: 'Joining your assistant. This usually takes a few seconds.',
          icon: (
            <div className="rounded-full border border-[#2E7D32]/20 bg-[#2E7D32]/10 p-6 text-[#2E7D32]">
              <motion.div
                animate={{ rotate: 360 }}
                transition={{ duration: 1.2, repeat: Number.POSITIVE_INFINITY, ease: 'linear' }}
              >
                <Waveform size={44} weight="fill" />
              </motion.div>
            </div>
          ),
          helper: 'Please wait while your assistant is being prepared.',
          stateLabel: 'Connecting',
          accent: '#2E7D32',
          cta: primaryLabel ? (
            <Button
              onClick={onPrimaryAction}
              className="w-full rounded-full bg-[#2E7D32] px-6 py-3 text-sm font-semibold text-white hover:bg-[#24672A] sm:w-auto"
            >
              {primaryLabel}
            </Button>
          ) : null,
          extra: (
            <div className="mt-4 space-y-4">
              <LiveTranscript />
            </div>
          ),
        };
      case 'listening':
        return {
          title: 'Listening...',
          subtitle: 'Tell me what you would like to do.',
          icon: (
            <div className="rounded-full bg-[#2E7D32] p-6 text-white shadow-[0_20px_45px_rgba(46,125,50,0.28)]">
              <Microphone size={44} weight="fill" />
            </div>
          ),
          helper: 'Try one of these voice commands:',
          stateLabel: 'Listening to you',
          accent: '#2E7D32',
          extra: (
            <div className="mt-4 space-y-4">
              <VoiceWaveVisualizer state="listening" accent="#2E7D32" />
              <LiveTranscript />
              <div className="grid gap-2 sm:grid-cols-3">
                {['Add a new product', 'Update product price', 'Record a customer order'].map(
                  (item) => (
                    <div
                      key={item}
                      className="rounded-xl border border-slate-200/80 bg-white px-3 py-2 text-center text-xs font-medium text-slate-700 shadow-2xs"
                    >
                      "{item}"
                    </div>
                  )
                )}
              </div>
            </div>
          ),
        };
      case 'speaking':
        return {
          title: 'Assistant is speaking...',
          subtitle: 'Please wait while I respond.',
          icon: (
            <div className="rounded-full bg-[#F59E0B] p-6 text-white shadow-[0_20px_45px_rgba(245,158,11,0.28)]">
              <SpeakerHigh size={44} weight="fill" />
            </div>
          ),
          helper: 'You can interrupt the assistant simply by speaking again.',
          stateLabel: 'Assistant speaking',
          accent: '#F59E0B',
          extra: (
            <div className="mt-4 space-y-4">
              <VoiceWaveVisualizer state="speaking" accent="#F59E0B" />
              <LiveTranscript />
            </div>
          ),
        };
      case 'ended':
        return {
          title: 'Conversation Ended',
          subtitle: 'Thanks for using Vyapaar Voice Assistant.',
          icon: (
            <div className="rounded-full bg-[#2E7D32] p-6 text-white shadow-[0_20px_45px_rgba(46,125,50,0.28)]">
              <CheckCircle size={44} weight="fill" />
            </div>
          ),
          helper: 'Start again whenever you want to manage another task.',
          stateLabel: 'Ended',
          accent: '#2E7D32',
          cta: (
            <div className="mt-6">
              <Button
                onClick={() => onPrimaryAction?.()}
                className="flex w-full items-center justify-center gap-2 rounded-full bg-[#2E7D32] px-6 py-4 text-lg font-semibold text-white hover:bg-[#24672A]"
              >
                <ArrowClockwise size={22} weight="bold" />
                Start Again
              </Button>
            </div>
          ),
          extra: (
            <div className="space-y-4">
              <div className="mb-2">
                <h3 className="text-base font-semibold text-slate-900">
                  Session Transcript & Summary
                </h3>
                <p className="text-sm text-slate-600">Review your voice conversation below.</p>
              </div>
              <LiveTranscript className="h-[240px]" />
              <div className="space-y-3">
                <div className="flex items-start gap-3 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-xs">
                  <div className="rounded-xl bg-[#2E7D32]/10 p-2 text-[#2E7D32]">
                    <CheckCircle size={20} weight="fill" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-slate-900">Session Completed</p>
                    <p className="text-xs text-slate-600">
                      Click "Start Again" anytime to begin a new voice task.
                    </p>
                  </div>
                </div>
                <div className="flex items-start gap-3 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-xs">
                  <div className="rounded-xl bg-[#2E7D32]/10 p-2 text-[#2E7D32]">
                    <Storefront size={20} weight="fill" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-slate-900">Products & Orders</p>
                    <p className="text-xs text-slate-600">
                      All inventory and order voice updates were recorded.
                    </p>
                  </div>
                </div>
                <div className="flex items-start gap-3 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-xs">
                  <div className="rounded-xl bg-[#2E7D32]/10 p-2 text-[#2E7D32]">
                    <ShieldCheck size={20} weight="fill" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-slate-900">Data Saved & Secured</p>
                    <p className="text-xs text-slate-600">Your session was saved securely.</p>
                  </div>
                </div>
              </div>
            </div>
          ),
        };
      case 'permission':
        return {
          title: 'Microphone access is required',
          subtitle: 'We need microphone access to hear you.',
          icon: (
            <div className="rounded-full bg-[#DC2626] p-6 text-white shadow-[0_20px_45px_rgba(220,38,38,0.25)]">
              <MicrophoneSlash size={44} weight="fill" />
            </div>
          ),
          helper: 'Enable microphone access from your browser settings, then try again.',
          stateLabel: 'Permission needed',
          accent: '#DC2626',
          extra: (
            <div className="mt-6 rounded-2xl border border-[#DC2626]/15 bg-[#FEF2F2] p-4 text-sm leading-6 text-slate-700">
              Click the browser lock icon, allow microphone access, and refresh the page to
              continue.
            </div>
          ),
          cta: (
            <Button
              onClick={onPrimaryAction}
              className="w-full rounded-full bg-[#DC2626] px-6 py-3 text-sm font-semibold text-white hover:bg-[#B91C1C] sm:w-auto"
            >
              {primaryLabel ?? 'Try Again'}
            </Button>
          ),
        };
      case 'ready':
      default:
        return {
          title: 'Vyapaar Voice Assistant',
          subtitle: 'Manage your products and customer orders using your voice.',
          icon: (
            <div className="rounded-full bg-[#2E7D32] p-6 text-white shadow-[0_20px_45px_rgba(46,125,50,0.28)]">
              <Storefront size={44} weight="fill" />
            </div>
          ),
          helper: 'Your data is private and secure.',
          stateLabel: 'Ready',
          accent: '#2E7D32',
          cta: (
            <Button
              onClick={onPrimaryAction}
              className="w-full rounded-full bg-[#2E7D32] px-6 py-3 text-sm font-semibold text-white hover:bg-[#24672A] sm:w-auto"
            >
              {primaryLabel ?? 'Start Voice Assistant'}
            </Button>
          ),
          extra: (
            <div className="mt-8 grid gap-4 md:grid-cols-3">
              <FeatureCard
                title="Add Products"
                description="Capture new stock entries as you speak."
                icon={Storefront}
              />
              <FeatureCard
                title="Update Prices"
                description="Adjust your pricing in seconds without touching a screen."
                icon={CurrencyDollar}
              />
              <FeatureCard
                title="Record Orders"
                description="Log customer orders clearly while you work."
                icon={ClipboardText}
              />
            </div>
          ),
        };
    }
  })();

  return (
    <section
      className={['min-h-screen bg-[#FAFAF7] px-4 py-6 text-slate-900 sm:px-6 lg:px-8', className]
        .filter(Boolean)
        .join(' ')}
      {...props}
    >
      <div className="mx-auto flex min-h-[calc(100vh-3rem)] max-w-6xl flex-col">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="rounded-lg bg-[#2E7D32]/10 p-2 text-[#2E7D32]">
              <Storefront size={20} weight="fill" />
            </div>
            <span className="text-sm font-semibold text-slate-900">Vyapaar Voice AI</span>
          </div>
          {/* {(state === 'listening' || state === 'speaking' || state === 'connecting') && (
            <div className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-slate-800 shadow-2xs">
              <span>
                Talking to{' '}
                {activeAgent.includes('Connecting') ? (
                  <span className="font-bold text-blue-700">🔄 {activeAgent}</span>
                ) : activeAgent.includes('Returning') ? (
                  <span className="font-bold text-blue-700">🔄 {activeAgent}</span>
                ) : activeAgent.includes('Karan') ? (
                  <span className="font-bold text-amber-700">🟠 {activeAgent}</span>
                ) : (
                  <span className="font-bold text-emerald-700">🟢 {activeAgent}</span>
                )}
              </span>
            </div>
          )} */}
          <div className="flex items-center gap-2">
            <Link
              href="/analytics"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-2xs transition-all hover:border-slate-300 hover:bg-slate-50"
            >
              <Sparkle size={16} weight="fill" className="text-[#2E7D32]" />
              <span>Call Analytics</span>
            </Link>
            <Link
              href="/escalations"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-2xs transition-all hover:border-slate-300 hover:bg-slate-50"
            >
              <ShieldWarning size={16} weight="fill" className="text-amber-600" />
              <span>Escalation Dashboard</span>
            </Link>
          </div>
        </div>

        <div className="flex flex-1 items-center justify-center">
          <div className="w-full rounded-[32px] border border-slate-200/80 bg-white/85 p-6 shadow-[0_25px_80px_rgba(15,23,42,0.08)] backdrop-blur sm:p-8 lg:p-10">
            <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:gap-10">
              <div className="flex-1">
                <div className="mb-4 flex items-center justify-center lg:justify-start">
                  {content.icon}
                </div>
                <h1 className="text-center text-3xl font-semibold tracking-tight text-slate-900 sm:text-4xl lg:text-left">
                  {content.title}
                </h1>
                <p className="mx-auto mt-3 max-w-2xl text-center text-base leading-7 text-slate-600 lg:mx-0 lg:text-left">
                  {content.subtitle}
                </p>

                {content.cta && (
                  <div className="mt-6 flex justify-center lg:justify-start">{content.cta}</div>
                )}

                {onSecondaryAction &&
                  state !== 'ready' &&
                  state !== 'permission' &&
                  state !== 'ended' && (
                    <div className="mt-3 flex justify-center lg:justify-start">
                      <Button
                        onClick={onSecondaryAction}
                        className="w-full rounded-full border border-red-500 bg-white px-4 py-2 text-sm font-semibold text-red-600 hover:bg-red-50 sm:w-auto"
                      >
                        End Call
                      </Button>
                    </div>
                  )}
              </div>

              {content.extra ? (
                <div className="flex-1 rounded-[28px] border border-slate-200/80 bg-[#FAFAF7] p-6">
                  {state === 'ready' && (
                    <div className="mb-6 flex items-center gap-3">
                      <div>
                        <p className="text-sm font-semibold text-slate-900">
                          Start with a simple command
                        </p>
                        <p className="text-sm text-slate-600">
                          Speak naturally and let the assistant guide you.
                        </p>
                      </div>
                    </div>
                  )}
                  {content.extra}
                </div>
              ) : null}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
