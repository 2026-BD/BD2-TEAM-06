import { motion } from 'framer-motion'

const navItems = ['Overview', 'Upload', 'Support']

export function Navbar() {
  return (
    <motion.header
      initial={{ opacity: 0, y: -12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45 }}
      className="sticky top-4 z-20"
    >
      <nav className="mx-auto flex max-w-5xl items-center justify-between rounded-[26px] border border-black/10 bg-white/65 px-5 py-3 shadow-[0_18px_38px_rgba(14,14,14,0.08)] backdrop-blur-xl sm:px-7">
        <div className="flex items-center gap-3">
          <span className="grid h-9 w-9 place-items-center rounded-2xl bg-black text-sm font-semibold text-white">
            F
          </span>
          <span className="text-sm font-semibold tracking-tight text-black sm:text-base">Flowspace</span>
        </div>

        <ul className="hidden items-center gap-6 sm:flex">
          {navItems.map((item) => (
            <li key={item}>
              <a href="#" className="text-sm text-black/65 transition-colors duration-300 hover:text-black">
                {item}
              </a>
            </li>
          ))}
        </ul>
      </nav>
    </motion.header>
  )
}
