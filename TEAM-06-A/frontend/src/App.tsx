import { useCallback, useState } from 'react'
import { motion } from 'framer-motion'
import { FileUploadCard } from './components/FileUploadCard'
import { Navbar } from './components/Navbar'
import { PrimaryButton } from './components/PrimaryButton'

function App() {
  const [selectedFiles, setSelectedFiles] = useState<File[]>([])

  const handleFilesSelected = useCallback((files: File[]) => {
    setSelectedFiles(files)
  }, [])

  return (
    <div className="relative min-h-screen overflow-hidden bg-canvas text-ink antialiased">
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute -left-24 top-16 h-64 w-64 rounded-full bg-accent/15 blur-3xl" />
        <div className="absolute -right-20 bottom-8 h-72 w-72 rounded-full bg-zinc-200/70 blur-3xl" />
      </div>

      <div className="relative mx-auto flex min-h-screen w-full max-w-6xl flex-col px-4 pb-8 pt-4 sm:px-8 sm:pb-12 sm:pt-6 lg:px-12">
        <Navbar />

        <main className="mt-10 flex flex-1 flex-col items-center justify-center gap-12 sm:gap-16">
          <motion.section
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}
            className="w-full max-w-4xl text-center"
          >
            <p className="mx-auto inline-flex items-center rounded-full border border-black/10 bg-white/65 px-4 py-2 text-xs font-medium tracking-wide text-black/70 backdrop-blur-xl">
              Databases 2 Project
            </p>
            <h1 className="mt-5 text-balance text-4xl font-semibold tracking-tight text-black sm:text-5xl lg:text-6xl">
              Turn product data into content. Automatically.
            </h1>
            <p className="mx-auto mt-4 max-w-2xl text-pretty text-sm text-black/60 sm:text-base">
              An AI based enrichment pipeline that turns structured feeds into polished CMS-ready thematic articles, ready for seamless WordPress import.
            </p>
          </motion.section>

          <FileUploadCard files={selectedFiles} onFilesSelected={handleFilesSelected} />

          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.18, duration: 0.6 }}
            className="flex w-full max-w-xl flex-col items-center gap-3 sm:flex-row sm:justify-center"
          >
            <PrimaryButton className="w-full sm:w-auto">Start Processing</PrimaryButton>
            <PrimaryButton variant="ghost" className="w-full sm:w-auto">
              View Guidelines
            </PrimaryButton>
          </motion.div>
        </main>
      </div>
    </div>
  )
}

export default App
