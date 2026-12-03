'use client';

import { AnimatePresence, motion } from 'motion/react';
import { useSessionContext } from '@livekit/components-react';
import { WelcomeView } from '@/components/app/welcome-view';
import { BankDashboard } from '@/components/bank/bank-dashboard';

const MotionWelcomeView = motion.create(WelcomeView);
const MotionDashboard = motion.create(BankDashboard);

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
};

export function ViewController() {
  const { isConnected, start } = useSessionContext();

  return (
    <AnimatePresence mode="wait">
      {/* Welcome view */}
      {!isConnected && (
        <MotionWelcomeView
          key="welcome"
          {...VIEW_MOTION_PROPS}
          startButtonText="Start call"
          onStartCall={start}
        />
      )}
      {/* Call, customer record and agent activity */}
      {isConnected && (
        <MotionDashboard key="session-view" {...VIEW_MOTION_PROPS} className="fixed inset-0" />
      )}
    </AnimatePresence>
  );
}
