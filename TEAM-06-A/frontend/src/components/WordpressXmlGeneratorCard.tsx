import { useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { PrimaryButton } from './PrimaryButton'
import { downloadWordpressXml, generateWordpressXml } from '../services/wordpressApi'

type GeneratorStatus = 'idle' | 'loading' | 'success' | 'error'

export function WordpressXmlGeneratorCard() {
  const [status, setStatus] = useState<GeneratorStatus>('idle')
  const [feedback, setFeedback] = useState('')

  const handleGenerate = async () => {
    setStatus('loading')
    setFeedback('Generazione XML WordPress in corso...')

    try {
      const response = await generateWordpressXml()
      await downloadWordpressXml(response.totalItems, response.fileName)
      setStatus('success')
      setFeedback(
        `${response.message} Download avviato: ${response.fileName} · Elementi esportati: ${response.totalItems}`,
      )
    } catch (error) {
      const message =
        error instanceof Error ? error.message : 'Errore imprevisto durante la generazione XML.'
      setStatus('error')
      setFeedback(message)
    }
  }

  const isLoading = status === 'loading'

  return (
    <motion.section
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
      className="w-full max-w-3xl rounded-[30px] border border-black/10 bg-white/70 p-4 shadow-[0_25px_55px_rgba(15,15,15,0.08)] backdrop-blur-2xl sm:p-6"
    >
      <div className="flex flex-col gap-5 rounded-3xl border border-black/10 bg-white/70 p-5 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-2">
          <p className="text-[10px] font-medium uppercase tracking-[0.24em] text-black/45">WordPress</p>
          <h3 className="text-lg font-semibold tracking-tight text-black sm:text-xl">
            Generazione export XML
          </h3>
          <p className="text-sm text-black/55">
            Crea o aggiorna il file <span className="font-semibold text-black">XML</span>
          </p>
        </div>

        <PrimaryButton
          type="button"
          className="w-full sm:w-auto"
          onClick={handleGenerate}
          disabled={isLoading}
        >
          {isLoading ? (
            <span className="inline-flex items-center gap-2">
              <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white/30 border-t-white" />
              Generazione...
            </span>
          ) : (
            'Genera XML WordPress'
          )}
        </PrimaryButton>
      </div>

      <AnimatePresence mode="wait">
        {status !== 'idle' && (
          <motion.p
            key={status}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            className={`mt-4 rounded-2xl border px-4 py-3 text-sm ${
              status === 'success'
                ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                : status === 'error'
                  ? 'border-red-200 bg-red-50 text-red-700'
                  : 'border-black/10 bg-white/80 text-black/65'
            }`}
          >
            {feedback}
          </motion.p>
        )}
      </AnimatePresence>
    </motion.section>
  )
}
