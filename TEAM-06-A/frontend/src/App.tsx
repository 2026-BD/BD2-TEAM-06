import { useCallback, useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { FileUploadCard } from './components/FileUploadCard'
import { Navbar } from './components/Navbar'
import { PrimaryButton } from './components/PrimaryButton'
import { ReviewSimulator } from './components/ReviewSimulator'

function App() {
  const [selectedFiles, setSelectedFiles] = useState<File[]>([])
  const [toast, setToast] = useState<{ message: string; kind: 'success' | 'error' } | null>(null)
  const toastTimeoutRef = useRef<number | null>(null)

  const [currentRoute, setCurrentRoute] = useState('Upload')

  const showToast = useCallback((message: string, kind: 'success' | 'error' = 'success') => {
    if (toastTimeoutRef.current !== null) {
      window.clearTimeout(toastTimeoutRef.current)
    }

    setToast({ message, kind })
    toastTimeoutRef.current = window.setTimeout(() => {
      setToast(null)
      toastTimeoutRef.current = null
    }, 2600)
  }, [])

  useEffect(() => {
    return () => {
      if (toastTimeoutRef.current !== null) {
        window.clearTimeout(toastTimeoutRef.current)
      }
    }
  }, [])

  const handleFilesSelected = useCallback(async (files: File[]) => {
    setSelectedFiles(files)

    if (files.length === 0) {
      return
    }

    const selectedFile = files[0]
    const extension = selectedFile.name.split('.').pop()?.toLowerCase()

    if (extension !== 'csv' && extension !== 'xml') {
      showToast('Formato non supportato. Carica solo file .csv o .xml.', 'error')
      return
    }

    try {
      const response = await fetch(`http://localhost:3001/upload?ext=${extension}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/octet-stream',
          'X-Original-Name': selectedFile.name,
        },
        body: selectedFile,
      })

      const payload = (await response.json()) as { fileName?: string; error?: string }

      if (!response.ok) {
        throw new Error(payload.error ?? 'Upload non riuscito')
      }

      showToast(`file ${extension.toUpperCase()} caricato correttamente.`, 'success')
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Errore durante il caricamento'
      showToast(message, 'error')
    }
  }, [showToast])

  // return (
  //   <div className="relative min-h-screen overflow-hidden bg-canvas text-ink antialiased">
  //     <AnimatePresence>
  //       {toast && (
  //         <motion.div
  //           initial={{ opacity: 0, y: -18, scale: 0.98 }}
  //           animate={{ opacity: 1, y: 0, scale: 1 }}
  //           exit={{ opacity: 0, y: -14, scale: 0.98 }}
  //           transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
  //           className="pointer-events-none fixed left-1/2 top-4 z-50 w-[calc(100%-1.5rem)] max-w-lg -translate-x-1/2"
  //         >
  //           <div
  //             className={`rounded-3xl border px-5 py-3 text-center text-sm font-medium shadow-[0_20px_40px_rgba(15,15,15,0.15)] backdrop-blur-2xl sm:text-base ${
  //               toast.kind === 'success'
  //                 ? 'border-emerald-200/80 bg-white/85 text-emerald-700'
  //                 : 'border-red-200/80 bg-white/85 text-red-700'
  //             }`}
  //           >
  //             {toast.message}
  //           </div>
  //         </motion.div>
  //       )}
  //     </AnimatePresence>

  //     <div className="pointer-events-none absolute inset-0">
  //       <div className="absolute -left-24 top-16 h-64 w-64 rounded-full bg-accent/15 blur-3xl" />
  //       <div className="absolute -right-20 bottom-8 h-72 w-72 rounded-full bg-zinc-200/70 blur-3xl" />
  //     </div>

  //     <div className="relative mx-auto flex min-h-screen w-full max-w-6xl flex-col px-4 pb-28 pt-4 sm:px-8 sm:pb-12 sm:pt-6 lg:px-12">
  //       <Navbar currentRoute={currentRoute} onNavigate={setCurrentRoute} />

  //       <main className="mt-10 flex flex-1 flex-col items-center justify-center gap-12 sm:gap-16">
  //         <motion.section
  //           initial={{ opacity: 0, y: 24 }}
  //           animate={{ opacity: 1, y: 0 }}
  //           transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}
  //           className="w-full max-w-4xl text-center"
  //         >
  //           <p className="mx-auto inline-flex items-center rounded-full border border-black/10 bg-white/65 px-4 py-2 text-xs font-medium tracking-wide text-black/70 backdrop-blur-xl">
  //             Databases 2 Project
  //           </p>
  //           <h1 className="mt-5 text-balance text-4xl font-semibold tracking-tight text-black sm:text-5xl lg:text-6xl">
  //             Turn product data into content. Automatically.
  //           </h1>
  //           <p className="mx-auto mt-4 max-w-2xl text-pretty text-sm text-black/60 sm:text-base">
  //             An AI based enrichment pipeline that turns structured feeds into polished CMS-ready thematic articles, ready for seamless WordPress import.
  //           </p>
  //         </motion.section>

  //         <FileUploadCard files={selectedFiles} onFilesSelected={handleFilesSelected} />

  //         <motion.div
  //           initial={{ opacity: 0, y: 18 }}
  //           animate={{ opacity: 1, y: 0 }}
  //           transition={{ delay: 0.18, duration: 0.6 }}
  //           className="flex w-full max-w-xl flex-col items-center gap-3 sm:flex-row sm:justify-center"
  //         >
  //           <PrimaryButton className="w-full sm:w-auto">Start Processing</PrimaryButton>
  //           <PrimaryButton variant="ghost" className="w-full sm:w-auto">
  //             View Guidelines
  //           </PrimaryButton>
  //         </motion.div>
  //       </main>
  //     </div>
  //   </div>
  // )

  return (
    <div className="relative min-h-screen overflow-hidden bg-canvas text-ink antialiased">
      <AnimatePresence>
        {toast && (
          <motion.div
            initial={{ opacity: 0, y: -18, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -14, scale: 0.98 }}
            transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
            className="pointer-events-none fixed left-1/2 top-4 z-50 w-[calc(100%-1.5rem)] max-w-lg -translate-x-1/2"
          >
            <div
              className={`rounded-3xl border px-5 py-3 text-center text-sm font-medium shadow-[0_20px_40px_rgba(15,15,15,0.15)] backdrop-blur-2xl sm:text-base ${
                toast.kind === 'success'
                  ? 'border-emerald-200/80 bg-white/85 text-emerald-700'
                  : 'border-red-200/80 bg-white/85 text-red-700'
              }`}
            >
              {toast.message}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="pointer-events-none absolute inset-0">
        <div className="absolute -left-24 top-16 h-64 w-64 rounded-full bg-accent/15 blur-3xl" />
        <div className="absolute -right-20 bottom-8 h-72 w-72 rounded-full bg-zinc-200/70 blur-3xl" />
      </div>

      <div className="relative mx-auto flex min-h-screen w-full max-w-6xl flex-col px-4 pb-28 pt-4 sm:px-8 sm:pb-12 sm:pt-6 lg:px-12">
        
        <Navbar currentRoute={currentRoute} onNavigate={setCurrentRoute} />

        <main className="mt-10 flex flex-1 flex-col items-center justify-start gap-12 sm:gap-16">
          
          {/* 3. LOGICA DI CAMBIO PAGINA */}
          <AnimatePresence mode="wait">
            
            {/* --- PAGINA 1: UPLOAD --- */}
            {currentRoute === 'Upload' && (
              <motion.div
                key="upload"
                className="flex w-full flex-col items-center gap-12 sm:gap-16"
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 20 }}
              >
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
              </motion.div>
            )}

            {/* --- PAGINA 2: REVIEWS  --- */}
            {currentRoute === 'Reviews' && (
              <motion.div
                key="reviews"
                className="flex w-full justify-center"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
              >
                <ReviewSimulator />
              </motion.div>
            )}

          </AnimatePresence>
        </main>
      </div>
    </div>
  )
}

export default App
