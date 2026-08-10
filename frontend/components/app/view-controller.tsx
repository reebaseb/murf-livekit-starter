'use client';

import { useEffect, useRef, useState } from 'react';
import { ConnectionState } from 'livekit-client';
import { AnimatePresence, motion } from 'motion/react';
import { useAgent, useSessionContext } from '@livekit/components-react';
import type { AppConfig } from '@/app-config';
import {
  type AssistantUiState,
  VoiceAssistantStateScreen,
} from '@/components/app/voice-assistant-state-screen';
import { WelcomeView } from '@/components/app/welcome-view';

const MotionWelcomeView = motion.create(WelcomeView);
const MotionStateView = motion.create(VoiceAssistantStateScreen);

const VIEW_MOTION_PROPS = {
  variants: {
    visible: {
      opacity: 1,
    },
    hidden: {
      opacity: 0,
    },
  },
  initial: 'hidden',
  animate: 'visible',
  exit: 'hidden',
  transition: {
    duration: 0.5,
    ease: 'linear',
  },
} as const;

interface ViewControllerProps {
  appConfig: AppConfig;
}

type PermissionState = 'granted' | 'denied' | 'prompt' | 'unknown';

function isPermissionError(error: unknown) {
  return (
    error instanceof DOMException ||
    (typeof error === 'object' &&
      error !== null &&
      'name' in error &&
      typeof error.name === 'string' &&
      /NotAllowed|permission|denied/i.test(error.name))
  );
}

export function ViewController({ appConfig }: ViewControllerProps) {
  const { start, connectionState, isConnected, end } = useSessionContext();
  const { state: agentState } = useAgent();
  const [uiState, setUiState] = useState<AssistantUiState>('ready');
  const [permissionState, setPermissionState] = useState<PermissionState>('unknown');
  const hasConnectedBeforeRef = useRef(false);

  useEffect(() => {
    if (
      typeof window === 'undefined' ||
      !('permissions' in navigator) ||
      !navigator.permissions?.query
    ) {
      setPermissionState('unknown');
      return;
    }

    let active = true;
    let cleanup: (() => void) | undefined;

    navigator.permissions
      .query({ name: 'microphone' as PermissionName })
      .then((status) => {
        if (!active) return;
        const handleChange = () => {
          setPermissionState(status.state as PermissionState);
        };
        status.addEventListener('change', handleChange);
        setPermissionState(status.state as PermissionState);
        cleanup = () => status.removeEventListener('change', handleChange);
      })
      .catch(() => {
        if (active) {
          setPermissionState('unknown');
        }
      });

    return () => {
      active = false;
      cleanup?.();
    };
  }, []);

  useEffect(() => {
    // Permission error takes precedence
    if (permissionState === 'denied') {
      if (uiState !== 'permission') setUiState('permission');
      return;
    }

    // If the connection or agent initialization is in progress, show connecting
    if (
      connectionState === ConnectionState.Connecting ||
      (uiState === 'connecting' &&
        (!isConnected || agentState === 'initializing' || agentState === 'connecting'))
    ) {
      if (uiState !== 'connecting') setUiState('connecting');
      return;
    }

    // If we've been connected before and now disconnected, mark ended
    if (connectionState === ConnectionState.Disconnected && hasConnectedBeforeRef.current) {
      if (uiState !== 'ended') setUiState('ended');
      return;
    }

    // When connected, map agentState to listening/speaking once agent is ready
    if (isConnected) {
      if (agentState === 'speaking' || agentState === 'thinking') {
        if (uiState !== 'speaking') setUiState('speaking');
        return;
      }

      if (agentState === 'listening') {
        if (uiState !== 'listening') setUiState('listening');
        return;
      }

      // If agent is still initializing or connecting, keep connecting screen visible
      if (agentState === 'initializing' || agentState === 'connecting' || !agentState) {
        if (uiState !== 'connecting') setUiState('connecting');
        return;
      }

      // Default to listening once connected
      if (uiState !== 'listening') setUiState('listening');
      return;
    }

    // Fallback: remain or return to ready
    if (
      uiState !== 'ready' &&
      uiState !== 'permission' &&
      uiState !== 'ended' &&
      uiState !== 'connecting'
    ) {
      setUiState('ready');
    }
  }, [agentState, connectionState, isConnected, permissionState, uiState]);

  useEffect(() => {
    if (isConnected) {
      hasConnectedBeforeRef.current = true;
    }
  }, [isConnected]);

  const handleStartCall = async () => {
    if (permissionState === 'denied') {
      setUiState('permission');
      return;
    }

    setUiState('connecting');
    hasConnectedBeforeRef.current = false;

    try {
      await start();
    } catch (error) {
      if (isPermissionError(error)) {
        setUiState('permission');
      } else {
        setUiState('ended');
      }
    }
  };

  const handlePrimaryAction = async () => {
    // From permission error or ended, primary action should return to ready
    if (uiState === 'permission' || uiState === 'ended') {
      hasConnectedBeforeRef.current = false;
      setUiState('ready');
      return;
    }

    // Otherwise, attempt to (re)start the call flow
    await handleStartCall();
  };

  const handleEndCall = async () => {
    try {
      if (typeof end === 'function') await end();
    } catch (e) {
      // ignore errors from end()
    } finally {
      setUiState('ended');
    }
  };

  const showWelcome = uiState === 'ready';

  return (
    <AnimatePresence mode="wait">
      {showWelcome && (
        <MotionWelcomeView
          key="welcome"
          {...VIEW_MOTION_PROPS}
          startButtonText={appConfig.startButtonText}
          onStartCall={handleStartCall}
        />
      )}
      {!showWelcome && (
        <MotionStateView
          key="session-state"
          {...VIEW_MOTION_PROPS}
          state={uiState}
          onPrimaryAction={handlePrimaryAction}
          onSecondaryAction={handleEndCall}
          primaryLabel={uiState === 'ended' ? 'Start Again' : 'Try Again'}
          showLanguageSelector
        />
      )}
    </AnimatePresence>
  );
}
