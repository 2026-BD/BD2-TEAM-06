import { useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'

const navItems = ['Upload', 'Reviews', 'Content', 'Dashboard']

const mobileNavItems = [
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
    label: 'Reviews',
    icon: (
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8">
        <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
        <path d="M12 7v4" />
        <path d="M12 11h.01" />
      </svg>
    ),
  },
  {
    label: 'Content',
    icon: (
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8">
        <path d="M12 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
        <path d="M18.375 2.625a2.121 2.121 0 1 1 3 3L12 15l-4 1 1-4Z" />
      </svg>
    ),
  },
  {
    label: 'Dashboard',
    icon: (
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8">
        <rect x="3" y="3" width="7" height="7" />
        <rect x="14" y="3" width="7" height="7" />
        <rect x="14" y="14" width="7" height="7" />
        <rect x="3" y="14" width="7" height="7" />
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
      {/* DESKTOP NAVBAR */}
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
                  className={`text-sm transition-all duration-300 px-3 py-1.5 rounded-xl ${
                    currentRoute === item 
                      ? 'text-indigo-600 bg-indigo-50 font-bold' 
                      : 'text-black/65 hover:text-black hover:bg-black/5'
                  }`}
                >
                  {item}
                </button>
              </li>
            ))}
          </ul>
        </nav>
      </motion.header>

      {/* MOBILE NAVBAR */}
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
              <span className="text-sm font-semibold tracking-tight text-black">Flowspace</span>
            </div>

            <button
              type="button"
              onClick={() => setMobileMenuOpen((prev) => !prev)}
              className="grid h-9 w-9 place-items-center rounded-xl border border-black/10 bg-white/80 text-black shadow-sm active:scale-95 transition-all"
            >
              <span className="relative block h-4 w-4">
                <motion.span
                  className="absolute left-0 top-1/2 h-[1.6px] w-4 -translate-y-1/2 rounded-full bg-current"
                  animate={mobileMenuOpen ? { y: 0, rotate: 45 } : { y: -4.5, rotate: 0 }}
                />
                <motion.span
                  className="absolute left-0 top-1/2 h-[1.6px] w-4 -translate-y-1/2 rounded-full bg-current"
                  animate={mobileMenuOpen ? { opacity: 0 } : { opacity: 1 }}
                />
                <motion.span
                  className="absolute left-0 top-1/2 h-[1.6px] w-4 -translate-y-1/2 rounded-full bg-current"
                  animate={mobileMenuOpen ? { y: 0, rotate: -45 } : { y: 4.5, rotate: 0 }}
                />
              </span>
            </button>
          </div>

          <AnimatePresence>
            {mobileMenuOpen && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
                exit={{ opacity: 0, height: 0 }}
                className="overflow-hidden"
              >
                {}
                <ul className="mt-3 grid grid-cols-4 gap-1 border-t border-black/10 pt-3">
                  {mobileNavItems.map((item) => (
                    <li key={item.label}>
                      <button
                        type="button"
                        onClick={() => {
                          onNavigate(item.label);
                          setMobileMenuOpen(false);
                        }}
                        className={`flex w-full flex-col items-center justify-center rounded-2xl py-2 transition-all ${
                          currentRoute === item.label 
                            ? 'bg-indigo-50 text-indigo-600 font-bold' 
                            : 'text-black/60 active:bg-black/5'
                        }`}
                      >
                        <span>{item.icon}</span>
                        <span className="mt-1 text-[9px] font-bold uppercase tracking-tighter">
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