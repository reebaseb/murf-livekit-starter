'use client';

import { motion } from 'motion/react';
import type { ComponentProps } from 'react';
import {
    ArrowClockwise,
    CheckCircle,
    ClipboardText,
    CurrencyDollar,
    Microphone,
    MicrophoneSlash,
    Play,
    ShieldCheck,
    Sparkle,
    SpeakerHigh,
    Storefront,
    Waveform,
} from '@phosphor-icons/react';
import { Track } from 'livekit-client';
import { useLocalParticipant, useVoiceAssistant } from '@livekit/components-react';
import { AgentAudioVisualizerWave } from '@/components/agents-ui/agent-audio-visualizer-wave';
import { Button } from '@/components/ui/button';

export type AssistantUiState =
    | 'ready'
    | 'connecting'
    | 'listening'
    | 'speaking'
    | 'ended'
    | 'permission';

function VoiceWaveVisualizer({
    state,
    accent,
}: {
    state: AssistantUiState;
    accent: string;
}) {
    const { localParticipant } = useLocalParticipant();
    const { audioTrack: agentAudioTrack } = useVoiceAssistant();

    const localMicPub = localParticipant?.getTrackPublication(Track.Source.Microphone);
    const localMicTrack = localMicPub?.track ?? localMicPub?.audioTrack;

    const activeAudioTrack = state === 'listening'
        ? (localMicPub && localParticipant ? { source: Track.Source.Microphone, participant: localParticipant, publication: localMicPub } : undefined)
        : agentAudioTrack;

    return (
        <div className="relative flex flex-col items-center justify-center w-full overflow-hidden rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm">
            <div className="relative h-28 w-full max-w-sm flex items-center justify-center">
                <AgentAudioVisualizerWave
                    state={state === 'speaking' ? 'speaking' : state === 'listening' ? 'listening' : 'connecting'}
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

function WaveformBars({ accent }: { accent: string }) {
    const heights = [28, 44, 24, 56, 32, 48, 26, 60];

    return (
        <div className="flex items-end gap-2" aria-hidden="true">
            {heights.map((height, index) => (
                <motion.span
                    key={`${height}-${index}`}
                    className="w-2 rounded-full"
                    animate={{ height: [`${height}%`, `${Math.min(82, height + 14)}%`, `${height}%`] }}
                    transition={{
                        duration: 1.1 + index * 0.08,
                        repeat: Number.POSITIVE_INFINITY,
                        ease: 'easeInOut',
                    }}
                    style={{ height: `${height}%`, backgroundColor: accent }}
                />
            ))}
        </div>
    );
}

function StatusBadge({ label }: { label: string }) {
    return (
        <div className="inline-flex items-center gap-2 rounded-full border border-[#2E7D32]/15 bg-[#2E7D32]/8 px-3 py-1 text-sm font-medium text-[#2E7D32]">
            <span className="h-2.5 w-2.5 rounded-full bg-[#2E7D32]" />
            {label}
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
    const content = (() => {
        switch (state) {
            case 'connecting':
                return {
                    title: 'Connecting...',
                    subtitle: 'Joining your assistant. This usually takes a few seconds.',
                    icon: <div className="rounded-full border border-[#2E7D32]/20 bg-[#2E7D32]/10 p-6 text-[#2E7D32]">
                        <motion.div
                            animate={{ rotate: 360 }}
                            transition={{ duration: 1.2, repeat: Number.POSITIVE_INFINITY, ease: 'linear' }}
                        >
                            <Waveform size={44} weight="fill" />
                        </motion.div>
                    </div>,
                    helper: 'Please wait while your assistant is being prepared.',
                    stateLabel: 'Connecting',
                    accent: '#2E7D32',
                    cta: primaryLabel ? (
                        <Button onClick={onPrimaryAction} className="w-full rounded-full bg-[#2E7D32] px-6 py-3 text-sm font-semibold text-white hover:bg-[#24672A] sm:w-auto">
                            {primaryLabel}
                        </Button>
                    ) : null,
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
                        <div className="mt-6 space-y-4">
                            <VoiceWaveVisualizer state="listening" accent="#2E7D32" />
                            <div className="grid gap-3 sm:grid-cols-3">
                                {[
                                    'Add a new product',
                                    'Update product price',
                                    'Record a customer order',
                                ].map((item) => (
                                    <div key={item} className="rounded-2xl border border-slate-200 bg-[#FAFAF7] px-4 py-3 text-sm font-medium text-slate-700">
                                        {item}
                                    </div>
                                ))}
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
                        <div className="mt-6 space-y-4">
                            <VoiceWaveVisualizer state="speaking" accent="#F59E0B" />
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
                                className="w-full flex items-center justify-center gap-2 rounded-full bg-[#2E7D32] px-6 py-4 text-lg font-semibold text-white hover:bg-[#24672A]"
                            >
                                <ArrowClockwise size={22} weight="bold" />
                                Start Again
                            </Button>
                        </div>
                    ),
                    extra: (
                        <div className="space-y-4">
                            <div className="mb-4">
                                <h3 className="text-base font-semibold text-slate-900">Session Summary</h3>
                                <p className="text-sm text-slate-600">Your voice session has ended cleanly.</p>
                            </div>
                            <div className="space-y-3">
                                <div className="flex items-start gap-3 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm">
                                    <div className="rounded-xl bg-[#2E7D32]/10 p-2 text-[#2E7D32]">
                                        <CheckCircle size={20} weight="fill" />
                                    </div>
                                    <div>
                                        <p className="text-sm font-semibold text-slate-900">Session Completed</p>
                                        <p className="text-xs text-slate-600">Click "Start Again" anytime to begin a new voice task.</p>
                                    </div>
                                </div>
                                <div className="flex items-start gap-3 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm">
                                    <div className="rounded-xl bg-[#2E7D32]/10 p-2 text-[#2E7D32]">
                                        <Storefront size={20} weight="fill" />
                                    </div>
                                    <div>
                                        <p className="text-sm font-semibold text-slate-900">Products & Orders</p>
                                        <p className="text-xs text-slate-600">All inventory and order voice updates were recorded.</p>
                                    </div>
                                </div>
                                <div className="flex items-start gap-3 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm">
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
                    icon: <div className="rounded-full bg-[#DC2626] p-6 text-white shadow-[0_20px_45px_rgba(220,38,38,0.25)]">
                        <MicrophoneSlash size={44} weight="fill" />
                    </div>,
                    helper: 'Enable microphone access from your browser settings, then try again.',
                    stateLabel: 'Permission needed',
                    accent: '#DC2626',
                    extra: (
                        <div className="mt-6 rounded-2xl border border-[#DC2626]/15 bg-[#FEF2F2] p-4 text-sm leading-6 text-slate-700">
                            Click the browser lock icon, allow microphone access, and refresh the page to continue.
                        </div>
                    ),
                    cta: (
                        <Button onClick={onPrimaryAction} className="w-full rounded-full bg-[#DC2626] px-6 py-3 text-sm font-semibold text-white hover:bg-[#B91C1C] sm:w-auto">
                            {primaryLabel ?? 'Try Again'}
                        </Button>
                    ),
                };
            case 'ready':
            default:
                return {
                    title: 'Vyapaar Voice Assistant',
                    subtitle: 'Manage your products and customer orders using your voice.',
                    icon: <div className="rounded-full bg-[#2E7D32] p-6 text-white shadow-[0_20px_45px_rgba(46,125,50,0.28)]">
                        <Storefront size={44} weight="fill" />
                    </div>,
                    helper: 'Your data is private and secure.',
                    stateLabel: 'Ready',
                    accent: '#2E7D32',
                    cta: (
                        <Button onClick={onPrimaryAction} className="w-full rounded-full bg-[#2E7D32] px-6 py-3 text-sm font-semibold text-white hover:bg-[#24672A] sm:w-auto">
                            {primaryLabel ?? 'Start Voice Assistant'}
                        </Button>
                    ),
                    extra: (
                        <div className="mt-8 grid gap-4 md:grid-cols-3">
                            <FeatureCard title="Add Products" description="Capture new stock entries as you speak." icon={Storefront} />
                            <FeatureCard title="Update Prices" description="Adjust your pricing in seconds without touching a screen." icon={CurrencyDollar} />
                            <FeatureCard title="Record Orders" description="Log customer orders clearly while you work." icon={ClipboardText} />
                        </div>
                    ),
                };
        }
    })();

    return (
        <section className={['min-h-screen bg-[#FAFAF7] px-4 py-6 text-slate-900 sm:px-6 lg:px-8', className].filter(Boolean).join(' ')} {...props}>
            <div className="mx-auto flex min-h-[calc(100vh-3rem)] max-w-6xl flex-col">
                {/* <header className="mb-6 flex flex-wrap items-center justify-between gap-4 rounded-full border border-slate-200/80 bg-white/80 px-4 py-3 shadow-[0_10px_30px_rgba(15,23,42,0.06)] backdrop-blur">
                    <div className="flex items-center gap-3">
                        <div className="rounded-full bg-[#2E7D32]/10 p-2 text-[#2E7D32]">
                            <Sparkle size={20} weight="fill" />
                        </div>
                        <div>
                            <p className="text-sm font-semibold text-slate-900">Vyapaar Voice Assistant</p>
                            <p className="text-xs text-slate-500">Voice-first support for growing businesses</p>
                        </div>
                    </div>
                    {showLanguageSelector && (
                        <button
                            type="button"
                            className="rounded-full border border-[#2E7D32]/15 bg-[#2E7D32]/8 px-3 py-2 text-sm font-semibold text-[#2E7D32]"
                        >
                            Hindi
                        </button>
                    )}
                </header> */}

                <div className="flex flex-1 items-center justify-center">
                    <div className="w-full rounded-[32px] border border-slate-200/80 bg-white/85 p-6 shadow-[0_25px_80px_rgba(15,23,42,0.08)] backdrop-blur sm:p-8 lg:p-10">
                        <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:gap-10">
                            <div className="flex-1">
                                <div className="mb-5 flex flex-wrap items-center gap-3">
                                    {/* <StatusBadge label={content.stateLabel} /> */}
                                    {/* {state === 'ready' && (
                                        <div className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-[#FAFAF7] px-3 py-1 text-sm font-medium text-slate-600">
                                            <ShieldCheck size={16} className="text-[#2E7D32]" />
                                            Private and secure
                                        </div>
                                    )} */}
                                </div>

                                <div className="mb-4 flex items-center justify-center lg:justify-start">{content.icon}</div>
                                <h1 className="text-center text-3xl font-semibold tracking-tight text-slate-900 sm:text-4xl lg:text-left">
                                    {content.title}
                                </h1>
                                <p className="mx-auto mt-3 max-w-2xl text-center text-base leading-7 text-slate-600 lg:mx-0 lg:text-left">
                                    {content.subtitle}
                                </p>

                                {content.cta && <div className="mt-6 flex justify-center lg:justify-start">{content.cta}</div>}

                                {onSecondaryAction && state !== 'ready' && state !== 'permission' && state !== 'ended' && (
                                    <div className="mt-3 flex justify-center lg:justify-start">
                                        <Button onClick={onSecondaryAction} className="w-full rounded-full bg-white border border-red-500 px-4 py-2 text-sm font-semibold text-red-600 hover:bg-red-50 sm:w-auto">
                                            End Call
                                        </Button>
                                    </div>
                                )}

                                {/* {state === 'ready' && (
                                    <div className="mt-6 flex items-center gap-2 justify-center rounded-2xl border border-[#2E7D32]/15 bg-[#F4FBF4] px-4 py-3 text-sm font-medium text-[#2E7D32] lg:justify-start">
                                        <ShieldCheck size={18} weight="fill" />
                                        {content.helper}
                                    </div>
                                )}

                                {state !== 'ready' && (
                                    <div className="mt-5 flex items-center justify-center rounded-2xl border border-slate-200 bg-[#FAFAF7] px-4 py-3 text-sm text-slate-600 lg:justify-start">
                                        {content.helper}
                                    </div>
                                )} */}
                            </div>

                            {content.extra ? (
                                <div className="flex-1 rounded-[28px] border border-slate-200/80 bg-[#FAFAF7] p-6">
                                    {state === 'ready' && (
                                        <div className="mb-6 flex items-center gap-3">
                                            <div>
                                                <p className="text-sm font-semibold text-slate-900">Start with a simple command</p>
                                                <p className="text-sm text-slate-600">Speak naturally and let the assistant guide you.</p>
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
