import type { ReactNode } from 'react'
import { motion } from 'framer-motion'
import type { HTMLMotionProps } from 'framer-motion'

type PrimaryButtonProps = {
  children: ReactNode
  variant?: 'solid' | 'ghost'
} & HTMLMotionProps<'button'>

export function PrimaryButton({
  children,
  variant = 'solid',
  className = '',
  ...props
}: PrimaryButtonProps) {
  const variantClass =
    variant === 'solid'
      ? 'bg-accent text-white shadow-[0_12px_24px_rgba(39,91,255,0.22)] hover:bg-accent/90'
      : 'bg-white/70 text-black/80 border border-black/10 hover:bg-white'

  return (
    <motion.button
      whileHover={{ y: -2, scale: 1.01 }}
      whileTap={{ y: 0, scale: 0.99 }}
      transition={{ duration: 0.2, ease: 'easeOut' }}
      className={`rounded-2xl px-6 py-3 text-sm font-medium transition-all duration-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/50 ${variantClass} ${className}`}
      {...props}
    >
      {children}
    </motion.button>
  )
}
