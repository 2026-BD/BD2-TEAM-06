import { useState } from 'react'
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

  const handleGenerate = async () => {
    if (!productName.trim()) return

    setIsLoading(true)
    try {
      // 1. CHIAMATA BACKEND PYTHON
      const url = `http://127.0.0.1:5000/api/simulate-reviews?category=${encodeURIComponent(category)}&count=4`
      
      const response = await fetch(url)
      
      // 2. CONTROLLO ERRORI
      if (!response.ok) {
        throw new Error(`Errore dal server: ${response.status}`)
      }

      // 3. ESTRAZIONE DEI DATI
      const data = await response.json()
      
      // 4. AGGIORNAMENTO DELLO STATO CON I DATI VERI
      setReviews(data)

    } catch (error) {
      console.error("Errore durante la generazione:", error)
      alert("Errore di connessione al backend. Assicurati che app.py sia in esecuzione sulla porta 5000.")
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <motion.section
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -20 }}
      transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
      className="w-full max-w-3xl rounded-[30px] border border-black/10 bg-white/70 p-6 shadow-[0_25px_55px_rgba(15,15,15,0.08)] backdrop-blur-2xl sm:p-8"
    >
      <div className="mb-8 text-center">
        <h2 className="text-2xl font-semibold tracking-tight text-black sm:text-3xl">
          Generatore Recensioni
        </h2>
        <p className="mt-2 text-sm text-black/55 sm:text-base">
          Testa il modulo di simulazione (Requisito 5). Inserisci un prodotto e scegli la categoria.
        </p>
      </div>

      <div className="space-y-6">
        {/* Input Nome Prodotto */}
        <div>
          <label className="mb-2 block text-sm font-medium text-black/80">Nome Prodotto</label>
          <input
            type="text"
            value={productName}
            onChange={(e) => setProductName(e.target.value)}
            placeholder="es. Tappetino Yoga Antiscivolo"
            className="w-full rounded-2xl border border-black/10 bg-white/50 px-4 py-3 text-sm text-black outline-none transition-all focus:border-accent/50 focus:bg-white focus:ring-4 focus:ring-accent/10"
          />
        </div>

        {/* Selezione Categoria (Stile Pillole) */}
        <div>
          <label className="mb-2 block text-sm font-medium text-black/80">Categoria</label>
          <div className="flex flex-wrap gap-2">
            {CATEGORIES.map((cat) => (
              <button
                key={cat}
                onClick={() => setCategory(cat)}
                className={`rounded-xl border px-4 py-2 text-sm transition-all duration-300 ${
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

        {/* Bottone Genera */}
        <div className="pt-2 text-center">
          <PrimaryButton onClick={handleGenerate} disabled={isLoading || !productName.trim()}>
            {isLoading ? 'Generazione in corso...' : 'Genera Recensioni simulate'}
          </PrimaryButton>
        </div>
      </div>

      {/* Risultati */}
      <AnimatePresence>
        {reviews.length > 0 && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            className="mt-8 space-y-4 overflow-hidden border-t border-black/10 pt-8"
          >
            <h3 className="text-sm font-semibold text-black/80">Output Pipeline:</h3>
            <div className="grid gap-3 sm:grid-cols-2">
              {reviews.map((review, i) => (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.1 }}
                  key={i}
                  className="rounded-2xl border border-black/5 bg-white/80 p-4 shadow-sm"
                >
                  <div className="mb-2 flex items-center justify-between">
                    <span className="text-sm font-medium text-black">{review.author}</span>
                    <div className="flex text-amber-400">
                      {/* Genera le stelline basate sul rating */}
                      {[...Array(5)].map((_, index) => (
                        <svg key={index} viewBox="0 0 20 20" fill={index < review.rating ? "currentColor" : "none"} stroke="currentColor" className="h-4 w-4">
                          <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                        </svg>
                      ))}
                    </div>
                  </div>
                  <p className="text-xs text-black/70 leading-relaxed">{review.text}</p>
                </motion.div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.section>
  )
}