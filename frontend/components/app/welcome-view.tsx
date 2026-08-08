import { VoiceAssistantStateScreen } from '@/components/app/voice-assistant-state-screen';

interface WelcomeViewProps {
  startButtonText: string;
  onStartCall: () => void;
}

export const WelcomeView = ({
  startButtonText,
  onStartCall,
  ref,
}: React.ComponentProps<'div'> & WelcomeViewProps) => {
  return (
    <div ref={ref}>
      <VoiceAssistantStateScreen
        state="ready"
        onPrimaryAction={onStartCall}
        primaryLabel={startButtonText}
        showLanguageSelector
      />
    </div>
  );
};
