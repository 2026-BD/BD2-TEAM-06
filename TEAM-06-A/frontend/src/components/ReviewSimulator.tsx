import { useState, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { PrimaryButton } from './PrimaryButton'

type Review = {
  author: string
  rating: number
  text: string
}

const CATEGORIES = ['Nutrizione', 'Cura del corpo', 'Esercizio fisico e fitness']

export function ReviewSimulator() {
  const [productName, setProductName] = useState('')
  const [category, setCategory] = useState(CATEGORIES[0])
  const [reviews, setReviews] = useState<Review[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [summary, setSummary] = useState<string | null>(null)
  const [isSummarizing, setIsSummarizing] = useState(false)
  const [apiError, setApiError] = useState<string | null>(null)
  const [aiError, setAiError] = useState<string | null>(null)
  const aiSectionRef = useRef<HTMLDivElement>(null)

  const handleGenerate = async () => {
    if (!productName.trim()) return

    setIsLoading(true)
    setSummary(null) 
    setApiError(null) // Resetta eventuali errori precedenti
    setAiError(null)

    try {
      const url = `http://127.0.0.1:3001/api/simulate-reviews?product=${encodeURIComponent(productName)}&category=${encodeURIComponent(category)}&count=4`
      const response = await fetch(url)
      
      if (!response.ok) {
        throw new Error(`Errore dal server: ${response.status}`)
      }

      const data = await response.json()
      setReviews(data)

    } catch (error) {
      console.error("Errore durante la generazione:", error)
      setApiError("Impossibile connettersi al server.")
    } finally {
      setIsLoading(false)
    }
  }

  const handleSummarize = async () => {
    if (reviews.length === 0) return
    
    setIsSummarizing(true)
    setSummary(null)
    setAiError(null) // Resetta eventuali errori precedenti

    setTimeout(() => {
      aiSectionRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }, 100)

    try {
      const response = await fetch('http://127.0.0.1:3001/api/summarize-reviews', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reviews })
      })

      const data = await response.json()
      
      if (response.ok) {
        setSummary(data.summary)
      } else {
        setAiError(data.error || "Errore sconosciuto da Gemini.")
      }
    } catch (error) {
      console.error("Errore di rete:", error)
      setAiError("Impossibile connettersi al server per la sintesi AI.")
    } finally {
      setIsSummarizing(false)
    }
  }

  return (
    <motion.section
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -20 }}
      transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
      className="w-full max-w-3xl rounded-[24px] sm:rounded-[30px] border border-black/10 bg-white/70 p-5 shadow-[0_25px_55px_rgba(15,15,15,0.08)] backdrop-blur-2xl sm:p-8"
    >
      <div className="mb-6 sm:mb-8 text-center">
        <h2 className="text-xl font-semibold tracking-tight text-black sm:text-3xl">
          Generatore Recensioni
        </h2>
        <p className="mt-2 text-xs text-black/55 sm:text-base">
          Testa il modulo di simulazione. Inserisci un prodotto e scegli la categoria.
        </p>
      </div>

      <div className="space-y-5 sm:space-y-6">
        {/* Input Nome Prodotto */}
        <div>
          <label className="mb-1.5 sm:mb-2 block text-xs sm:text-sm font-medium text-black/80">Nome Prodotto</label>
          <input
            type="text"
            value={productName}
            onChange={(e) => setProductName(e.target.value)}
            placeholder="es. Tappetino Yoga Antiscivolo"
            className="w-full rounded-xl sm:rounded-2xl border border-black/10 bg-white/50 px-3 py-2.5 sm:px-4 sm:py-3 text-sm text-black outline-none transition-all focus:border-accent/50 focus:bg-white focus:ring-4 focus:ring-accent/10"
          />
        </div>

        {/* Selezione Categoria */}
        <div className="w-full overflow-hidden">
          <label className="mb-1.5 sm:mb-2 block text-xs sm:text-sm font-medium text-black/80">Categoria</label>
          <div className="flex flex-nowrap sm:flex-wrap gap-2 overflow-x-auto pb-2 sm:pb-0 scrollbar-hide -mx-1 px-1">
            {CATEGORIES.map((cat) => (
              <button
                key={cat}
                onClick={() => setCategory(cat)}
                className={`whitespace-nowrap shrink-0 rounded-xl border px-3 py-1.5 sm:px-4 sm:py-2 text-xs sm:text-sm transition-all duration-300 ${
                  category === cat
                    ? 'border-accent bg-accent text-white shadow-md'
                    : 'border-black/10 bg-white/50 text-black/60 hover:bg-white hover:text-black'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>

        <AnimatePresence>
          {apiError && (
            <motion.div 
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="overflow-hidden"
            >
              <div className="p-3 mt-2 bg-red-50/80 border border-red-100 rounded-xl text-xs sm:text-sm text-red-600 text-center flex items-center justify-center gap-2">
                <span>⚠️</span> {apiError}
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Bottone Genera */}
        <div className="pt-2 text-center">
          <PrimaryButton className="w-full sm:w-auto" onClick={handleGenerate} disabled={isLoading || !productName.trim()}>
            {isLoading ? 'Generazione...' : 'Genera Recensioni'}
          </PrimaryButton>
        </div>
      </div>

      {/* Risultati e Sintesi AI */}
      <AnimatePresence>
        {reviews.length > 0 && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            className="mt-6 sm:mt-8 space-y-4 overflow-hidden border-t border-black/10 pt-6 sm:pt-8"
          >
            <h3 className="text-xs sm:text-sm font-semibold text-black/80">Output Pipeline:</h3>
            
            {/* Griglia Recensioni */}
            <div className="grid gap-3 sm:grid-cols-2">
              {reviews.map((review, i) => (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.1 }}
                  key={i}
                  className="rounded-xl sm:rounded-2xl border border-black/5 bg-white/80 p-3 sm:p-4 shadow-sm"
                >
                  <div className="mb-2 flex items-center justify-between">
                    <span className="text-xs sm:text-sm font-medium text-black">{review.author}</span>
                    <div className="flex text-amber-400">
                      {[...Array(5)].map((_, index) => (
                        <svg key={index} viewBox="0 0 20 20" fill={index < review.rating ? "currentColor" : "none"} stroke="currentColor" className="h-3 w-3 sm:h-4 sm:w-4">
                          <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                        </svg>
                      ))}
                    </div>
                  </div>
                  <p className="text-[11px] sm:text-xs text-black/70 leading-relaxed">{review.text}</p>
                </motion.div>
              ))}
            </div>

            {/* SEZIONE GEMINI AI */}
            <div ref={aiSectionRef} className="mt-8 pt-6 border-t border-black/5">
              <div className="text-center">
                <button
                  onClick={handleSummarize}
                  disabled={isSummarizing}
                  className="w-full sm:w-auto bg-gray-900 hover:bg-gray-800 text-white font-medium py-3 px-6 rounded-xl shadow-md transition-all disabled:opacity-50 inline-flex items-center justify-center gap-2 mx-auto text-sm"
                >
                  {isSummarizing ? "✨ Elaborazione AI in corso..." : "✨ Genera Sintesi con AI"}
                </button>
              </div>

              {/* 🌟 MESSAGGIO DI ERRORE AI */}
              <AnimatePresence>
                {aiError && (
                  <motion.div 
                    initial={{ opacity: 0, y: -10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -10 }}
                    className="mt-4 max-w-3xl mx-auto p-4 bg-red-50/80 border border-red-100 rounded-xl text-sm text-red-600 text-center flex items-center justify-center gap-2 shadow-sm"
                  >
                    <span>⚠️</span> {aiError}
                  </motion.div>
                )}
              </AnimatePresence>

              <AnimatePresence>
                {summary && (
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="mt-8 max-w-3xl mx-auto bg-gradient-to-r from-blue-50 to-purple-50 p-6 rounded-2xl border border-blue-100/50 shadow-sm text-center"
                  >
                    <div className="flex items-center justify-center space-x-2 mb-4">
                      <span className="text-xs font-bold uppercase tracking-wider text-purple-600 bg-purple-100 px-3 py-1.5 rounded-full">
                        ✨ AI Summary
                      </span>
                    </div>
                    <p className="text-lg text-gray-700 italic leading-relaxed whitespace-pre-wrap">
                      "{summary}"
                    </p>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

          </motion.div>
        )}
      </AnimatePresence>
    </motion.section>
  )
}