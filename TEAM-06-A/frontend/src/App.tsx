import { useCallback, useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { FileUploadCard } from './components/FileUploadCard'
import { Navbar } from './components/Navbar'
import { PrimaryButton } from './components/PrimaryButton'
import { ReviewSimulator } from './components/ReviewSimulator'
import { ContentGenerator } from './components/ContentGenerator'
import { ProductDashboard } from './components/ProductDashboard'

type UploadSummary = {
  ingestedDocCount: number
  cleanedDocCount: number
  droppedDocCount: number
  fileName: string
}

function App() {
  const [selectedFiles, setSelectedFiles] = useState<File[]>([])
  const [toast, setToast] = useState<{ message: string; kind: 'success' | 'error' } | null>(null)
  const [uploadModal, setUploadModal] = useState<{
    status: 'idle' | 'loading' | 'success' | 'error'
    message: string
    summary: UploadSummary | null
  }>({
    status: 'idle',
    message: '',
    summary: null,
  })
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

    setUploadModal({
      status: 'loading',
      message: 'Sto leggendo, normalizzando e salvando il feed...',
      summary: null,
    })

    try {
      const response = await fetch(`http://localhost:3001/upload?ext=${extension}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/octet-stream',
          'X-Original-Name': selectedFile.name,
        },
        body: selectedFile,
      })

      const payload = (await response.json()) as {
        fileName?: string
        error?: string
        ingestedDocCount?: number
        cleanedDocCount?: number
        droppedDocCount?: number
      }

      if (!response.ok) {
        throw new Error(payload.error ?? 'Upload non riuscito')
      }

      setUploadModal({
        status: 'success',
        message: 'Caricamento completato con successo.',
        summary: {
          ingestedDocCount: payload.ingestedDocCount ?? 0,
          cleanedDocCount: payload.cleanedDocCount ?? 0,
          droppedDocCount: payload.droppedDocCount ?? 0,
          fileName: payload.fileName ?? selectedFile.name,
        },
      })
      showToast(`file ${extension.toUpperCase()} caricato correttamente.`, 'success')
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Errore durante il caricamento'
      setUploadModal({
        status: 'error',
        message,
        summary: null,
      })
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
        {uploadModal.status !== 'idle' && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/35 px-4 backdrop-blur-sm"
          >
            <motion.div
              initial={{ y: 18, scale: 0.98, opacity: 0 }}
              animate={{ y: 0, scale: 1, opacity: 1 }}
              exit={{ y: 10, scale: 0.98, opacity: 0 }}
              transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}
              className="w-full max-w-lg rounded-[28px] border border-black/10 bg-white/90 p-6 shadow-[0_30px_70px_rgba(15,15,15,0.22)] backdrop-blur-2xl"
            >
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="text-xs font-medium uppercase tracking-[0.28em] text-black/45">
                    {uploadModal.status === 'loading' ? 'Upload in corso' : 'Upload completato'}
                  </p>
                  <h2 className="mt-2 text-2xl font-semibold tracking-tight text-black">
                    {uploadModal.status === 'loading'
                      ? 'Elaborazione in corso'
                      : uploadModal.status === 'success'
                        ? 'Feed processato con successo'
                        : 'Feed non processato'}
                  </h2>
                </div>
                <button
                  type="button"
                  onClick={() => setUploadModal({ status: 'idle', message: '', summary: null })}
                  className="rounded-full border border-black/10 bg-white px-3 py-1.5 text-sm font-medium text-black/70 transition hover:bg-black/5"
                >
                  Chiudi
                </button>
              </div>

              <AnimatePresence mode="wait">
                {uploadModal.status === 'loading' && (
                  <motion.div
                    key="loading-state"
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -10 }}
                    transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
                    className="mt-8 flex flex-col items-center text-center"
                  >
                    <div className="relative grid h-20 w-20 place-items-center rounded-full bg-white shadow-[0_18px_40px_rgba(15,15,15,0.08)]">
                      <div className="absolute inset-0 rounded-full border-2 border-black/5" />
                      <div className="h-10 w-10 animate-spin rounded-full border-2 border-black/10 border-t-accent" />
                    </div>
                    <p className="mt-5 text-sm text-black/60">{uploadModal.message}</p>
                    <div className="mt-6 h-1.5 w-full overflow-hidden rounded-full bg-black/5">
                      <motion.div
                        className="h-full rounded-full bg-accent"
                        initial={{ x: '-100%' }}
                        animate={{ x: '100%' }}
                        transition={{ repeat: Number.POSITIVE_INFINITY, duration: 1.4, ease: 'linear' }}
                        style={{ width: '45%' }}
                      />
                    </div>
                  </motion.div>
                )}

                {uploadModal.status === 'success' && uploadModal.summary && (
                  <motion.div
                    key="success-state"
                    initial={{ opacity: 0, y: 12, scale: 0.98 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: -8, scale: 0.98 }}
                    transition={{ duration: 0.24, ease: [0.22, 1, 0.36, 1] }}
                    className="mt-8"
                  >
                    <div className="flex flex-col items-center text-center">
                      <motion.div
                        initial={{ scale: 0.86, rotate: -8, opacity: 0 }}
                        animate={{ scale: 1, rotate: 0, opacity: 1 }}
                        transition={{ type: 'spring', stiffness: 220, damping: 18 }}
                        className="grid h-20 w-20 place-items-center rounded-full bg-emerald-50 text-emerald-600 shadow-[0_18px_40px_rgba(16,185,129,0.14)]"
                      >
                        <svg viewBox="0 0 24 24" className="h-10 w-10" aria-hidden="true">
                          <path
                            d="M20 6 9 17l-5-5"
                            fill="none"
                            stroke="currentColor"
                            strokeWidth="2.2"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                          />
                        </svg>
                      </motion.div>
                      <p className="mt-5 text-sm font-medium text-emerald-700">Feed processato</p>
                      <p className="mt-2 text-sm text-black/60">{uploadModal.message}</p>
                    </div>

                    <div className="mt-6 rounded-3xl bg-black/3 p-4 text-center">
                      <p className="text-sm font-medium text-black/55">File</p>
                      <p className="mt-1 text-base font-semibold text-black">{uploadModal.summary.fileName}</p>
                    </div>

                    <div className="mt-4 grid gap-3 sm:grid-cols-3">
                      <StatCard label="N° Record" value={uploadModal.summary.ingestedDocCount} tone="accent" />
                      <StatCard label="Normalizzati" value={uploadModal.summary.cleanedDocCount} tone="success" />
                      <StatCard label="Scartati" value={uploadModal.summary.droppedDocCount} tone="warning" />
                    </div>
                  </motion.div>
                )}

                {uploadModal.status === 'error' && (
                  <motion.div
                    key="error-state"
                    initial={{ opacity: 0, y: 12, scale: 0.98 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: -8, scale: 0.98 }}
                    transition={{ duration: 0.24, ease: [0.22, 1, 0.36, 1] }}
                    className="mt-8"
                  >
                    <div className="flex flex-col items-center text-center">
                      <motion.div
                        initial={{ scale: 0.86, rotate: 10, opacity: 0 }}
                        animate={{ scale: 1, rotate: 0, opacity: 1 }}
                        transition={{ type: 'spring', stiffness: 220, damping: 18 }}
                        className="grid h-20 w-20 place-items-center rounded-full bg-red-50 text-red-600 shadow-[0_18px_40px_rgba(239,68,68,0.14)]"
                      >
                        <svg viewBox="0 0 24 24" className="h-10 w-10" aria-hidden="true">
                          <path
                            d="M12 9v4m0 4h.01M10.3 3.6h3.4l8 13.8A2 2 0 0 1 19.95 20H4.05a2 2 0 0 1-1.75-2.6l8-13.8A2 2 0 0 1 10.3 3.6Z"
                            fill="none"
                            stroke="currentColor"
                            strokeWidth="1.8"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                          />
                        </svg>
                      </motion.div>
                      <p className="mt-5 text-sm font-medium text-red-700">Feed non processato</p>
                      <p className="mt-2 text-sm text-black/60">{uploadModal.message}</p>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>
          </motion.div>
        )}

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

            {/* --- PAGINA 3: CONTENT --- */}
            {currentRoute === 'Content' && (
              <motion.div
                key="content"
                className="flex w-full justify-center"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
              >
                <ContentGenerator />
              </motion.div>
            )}

            {/* --- PAGINA 4: DASHBOARD --- */}
            {currentRoute === 'Dashboard' && (
              <motion.div
                key="dashboard"
                className="flex w-full flex-col items-center"
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -20 }}
              >
                <motion.section className="w-full max-w-4xl text-center mb-10">
                   <h2 className="text-3xl font-semibold tracking-tight text-black sm:text-4xl">
                     Gestione Catalogo Elaborato
                   </h2>
                   <p className="mt-3 text-black/50 text-sm sm:text-base">
                     Monitora lo stato di ogni prodotto, visualizza i contenuti generati e arricchisci i dettagli visuali.
                   </p>
                </motion.section>
                
                <ProductDashboard />
              </motion.div>
            )}

          </AnimatePresence>
        </main>
      </div>
    </div>
  )
}

type StatCardProps = {
  label: string
  value: number
  tone: 'accent' | 'success' | 'warning'
}

function StatCard({ label, value, tone }: StatCardProps) {
  const toneClasses = {
    accent: 'border-blue-100 bg-blue-50 text-blue-700',
    success: 'border-emerald-100 bg-emerald-50 text-emerald-700',
    warning: 'border-amber-100 bg-amber-50 text-amber-700',
  }

  return (
    <div className={`rounded-[22px] border p-4 ${toneClasses[tone]}`}>
      <p className="text-xs font-medium uppercase tracking-[0.24em] opacity-70">{label}</p>
      <p className="mt-2 text-3xl font-semibold tracking-tight">{value}</p>
    </div>
  )
}

export default App
