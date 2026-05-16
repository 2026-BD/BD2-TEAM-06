import {useState} from 'react'
import {AnimatePresence, motion} from 'framer-motion'
import {PrimaryButton} from './PrimaryButton'
import {downloadWordpressXml, generateWordpressXml} from '../services/wordpressApi'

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
        <div className="flex items-center">
            <PrimaryButton
                type="button"
                className="px-4 py-2 rounded-xl bg-black text-white text-[10px] font-bold hover:bg-neutral-800 transition-all shadow-md active:scale-95"
                onClick={handleGenerate}
                disabled={isLoading}
            >
                {isLoading ? (
                    <span className="inline-flex items-center gap-2">
      <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white/30 border-t-white"/>
      Generazione...
    </span>
                ) : (
                    'ESPORTA →'
                )}
            </PrimaryButton>

            <AnimatePresence mode="wait">
                {status !== 'idle' && (
                    <motion.p
                        key={status}
                        initial={{opacity: 0, y: 8}}
                        animate={{opacity: 1, y: 0}}
                        exit={{opacity: 0, y: -8}}
                        className={`sr-only ${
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
        </div>
    )
}