import { useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'

const navItems = ['Reviews', 'Upload', 'Content', 'Support']

const mobileNavItems = [
  {
    label: 'Reviews',
    icon: (
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8">
        <rect x="3" y="4" width="18" height="16" rx="3" />
        <path d="M7 9h10M7 14h6" />
      </svg>
    ),
  },
  {
    label: 'Upload',
    icon: (
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8">
        <path d="M12 16V7" />
        <path d="m8.5 10.5 3.5-3.5 3.5 3.5" />
        <rect x="4" y="16" width="16" height="4" rx="2" />
      </svg>
    ),
  },
  {
    label: 'Content',
    icon: (
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8">
        <path d="M12 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
        <path d="M15 3l6 6-9 9H9v-3l9-9Z" />
      </svg>
    ),
  },
  {
    label: 'Support',
    icon: (
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8">
        <circle cx="12" cy="12" r="9" />
        <path d="M9.3 9a2.7 2.7 0 1 1 4.67 1.87c-.93.93-1.97 1.55-1.97 2.63" />
        <circle cx="12" cy="17" r=".8" fill="currentColor" stroke="none" />
      </svg>
    ),
  },
]

type NavbarProps = {
  currentRoute: string
  onNavigate: (route: string) => void
}

export function Navbar({ currentRoute, onNavigate }: NavbarProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  return (
    <>
      <motion.header
        initial={{ opacity: 0, y: -12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45 }}
        className="sticky top-4 z-20 hidden sm:block"
      >
        <nav className="mx-auto flex max-w-5xl items-center justify-between rounded-[26px] border border-black/10 bg-white/65 px-5 py-3 shadow-[0_18px_38px_rgba(14,14,14,0.08)] backdrop-blur-xl sm:px-7">
          <div className="flex items-center gap-3">
            <span className="grid h-9 w-9 place-items-center rounded-2xl bg-black text-sm font-semibold text-white">
              F
            </span>
            <span className="text-sm font-semibold tracking-tight text-black sm:text-base">Flowspace</span>
          </div>

          <ul className="flex items-center gap-6">
            {navItems.map((item) => (
              <li key={item}>
                <button
                  onClick={() => onNavigate(item)}
                  className={`text-sm transition-colors duration-300 ${
                    currentRoute === item ? 'text-accent font-medium' : 'text-black/65 hover:text-black'
                  }`}
                >
                  {item}
                </button>
              </li>
            ))}
          </ul>
        </nav>
      </motion.header>

      <motion.header
        initial={{ opacity: 0, y: 18 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45 }}
        className="fixed inset-x-0 bottom-4 z-40 px-4 sm:hidden"
      >
        <nav className="mx-auto max-w-md overflow-hidden rounded-[28px] border border-black/10 bg-white/78 p-3 shadow-[0_18px_36px_rgba(12,12,12,0.14)] backdrop-blur-2xl">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <span className="grid h-9 w-9 place-items-center rounded-2xl bg-black text-sm font-semibold text-white">
                F
              </span>
              <span className="text-sm font-semibold tracking-tight text-black sm:text-base">Flowspace</span>
            </div>

            <button
              type="button"
              onClick={() => setMobileMenuOpen((prev) => !prev)}
              className="grid h-9 w-9 place-items-center rounded-xl border border-black/10 bg-white/80 text-black transition-colors duration-300 active:bg-black/5"
              aria-label={mobileMenuOpen ? 'Chiudi menu mobile' : 'Apri menu mobile'}
              aria-expanded={mobileMenuOpen}
            >
              <span className="relative block h-4 w-4">
                <motion.span
                  className="absolute left-0 top-1/2 h-[1.6px] w-4 -translate-y-1/2 rounded-full bg-current"
                  initial={false}
                  animate={mobileMenuOpen ? { y: 0, rotate: 45 } : { y: -4.5, rotate: 0 }}
                  transition={{ duration: 0.32, ease: [0.22, 1, 0.36, 1] }}
                />
                <motion.span
                  className="absolute left-0 top-1/2 h-[1.6px] w-4 -translate-y-1/2 rounded-full bg-current"
                  initial={false}
                  animate={mobileMenuOpen ? { opacity: 0, scaleX: 0.35 } : { opacity: 1, scaleX: 1 }}
                  transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
                />
                <motion.span
                  className="absolute left-0 top-1/2 h-[1.6px] w-4 -translate-y-1/2 rounded-full bg-current"
                  initial={false}
                  animate={mobileMenuOpen ? { y: 0, rotate: -45 } : { y: 4.5, rotate: 0 }}
                  transition={{ duration: 0.32, ease: [0.22, 1, 0.36, 1] }}
                />
              </span>
            </button>
          </div>

          <AnimatePresence>
            {mobileMenuOpen && (
              <motion.div
                initial={{ opacity: 0, height: 0, y: 8 }}
                animate={{ opacity: 1, height: 'auto', y: 0 }}
                exit={{ opacity: 0, height: 0, y: 8 }}
                transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
                className="overflow-hidden"
              >
                <ul className="mt-3 grid grid-cols-3 gap-2 border-t border-black/10 pt-3">
                  {mobileNavItems.map((item) => (
                    <li key={item.label}>
                      <button
                        type="button"
                        onClick={() => {
                          onNavigate(item.label);
                          setMobileMenuOpen(false); // Chiude il menu dopo il click
                        }}
                        className={`flex w-full flex-col items-center justify-center rounded-2xl px-2 py-2 transition-colors duration-300 active:bg-black/5 ${
                          currentRoute === item.label ? 'text-black font-semibold' : 'text-black/75'
                        }`}
                      >
                        <span>{item.icon}</span>
                        <span className="mt-1 text-[11px] font-medium tracking-tight">
                          {item.label}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              </motion.div>
            )}
          </AnimatePresence>
        </nav>
      </motion.header>
    </>
  )
}
