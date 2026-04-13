import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { PrimaryButton } from './PrimaryButton'

type Review = {
  author: string
  rating: number
  text: string
}

type ProductDB = {
  internal_id: string
  processed_data: {
    productName: string
    categoryName: string
    productImage?: string
  }
  ai_generated_content?: {
    reviews?: Review[]
    reviews_summary?: string
  }
}

export function ReviewSimulator() {
  const [products, setProducts] = useState<ProductDB[]>([])
  const [selectedProduct, setSelectedProduct] = useState<ProductDB | null>(null)
  const [isFetchingDB, setIsFetchingDB] = useState(true)

  const [reviews, setReviews] = useState<Review[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [summary, setSummary] = useState<string | null>(null)
  const [isSummarizing, setIsSummarizing] = useState(false)
  
  const [apiError, setApiError] = useState<string | null>(null)
  const [aiError, setAiError] = useState<string | null>(null)
  const aiSectionRef = useRef<HTMLDivElement>(null)

  // Fetch dei prodotti dal DB
  useEffect(() => {
    const fetchProducts = async () => {
      try {
        const response = await fetch('http://127.0.0.1:3001/api/products')
        if (!response.ok) throw new Error('Network response was not ok')
        const data = await response.json()
        setProducts(data)
        if (data.length > 0) handleSelectProduct(data[0]) // Seleziona il primo e carica i dati
      } catch (error) {
        console.error("Errore fetch db:", error)
        setApiError("Impossibile caricare i prodotti dal Database MongoDB.")
      } finally {
        setIsFetchingDB(false)
      }
    }
    fetchProducts()
  }, [])

  const handleSelectProduct = (prod: ProductDB) => {
    setSelectedProduct(prod)
    setApiError(null)
    setAiError(null)

    if (prod.ai_generated_content?.reviews && prod.ai_generated_content.reviews.length > 0) {
      setReviews(prod.ai_generated_content.reviews)
      setSummary(prod.ai_generated_content.reviews_summary || null)
    } else {
      setReviews([])
      setSummary(null)
    }
  }

  const handleGenerate = async () => {
    if (!selectedProduct) return

    setIsLoading(true)
    setSummary(null) 
    setApiError(null)
    setAiError(null)

    try {
      const { productName, categoryName } = selectedProduct.processed_data
      const url = `http://127.0.0.1:3001/api/simulate-reviews?product=${encodeURIComponent(productName)}&category=${encodeURIComponent(categoryName)}&count=4`
      const response = await fetch(url)
      
      if (!response.ok) throw new Error(`Errore dal server: ${response.status}`)

      const data = await response.json()
      setReviews(data)
    } catch (error) {
      console.error("Errore durante la generazione:", error)
      setApiError("Impossibile generare le recensioni.")
    } finally {
      setIsLoading(false)
    }
  }

  const handleRegenerate = async () => {
    setSummary(null)
    setReviews([])
    await handleGenerate()
  }

  const handleSummarize = async () => {
    if (reviews.length === 0 || !selectedProduct) return
    
    setIsSummarizing(true)
    setSummary(null)
    setAiError(null)

    setTimeout(() => {
      aiSectionRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }, 100)

    try {
      const response = await fetch('http://127.0.0.1:3001/api/summarize-reviews', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          reviews, 
          internal_id: selectedProduct.internal_id 
        })
      })

      const data = await response.json()
      
      if (response.ok) {
        setSummary(data.summary)
        
        setProducts(prevProducts => prevProducts.map(p => 
          p.internal_id === selectedProduct.internal_id 
            ? { ...p, ai_generated_content: { reviews, reviews_summary: data.summary } }
            : p
        ))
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
        <div className="inline-flex items-center justify-center space-x-2 bg-black/5 px-3 py-1.5 rounded-full mb-3">
          <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
          <span className="text-[10px] sm:text-xs font-semibold uppercase tracking-wider text-black/70">Database Connesso</span>
        </div>
        <h2 className="text-xl font-semibold tracking-tight text-black sm:text-3xl">
          Pipeline AI Recensioni
        </h2>
        <p className="mt-2 text-xs text-black/55 sm:text-base">
          Seleziona un prodotto dal catalogo per testare la generazione e sintesi.
        </p>
      </div>

      <div className="space-y-6">
        
        {/* CAROSELLO PRODOTTI DAL DATABASE */}
        <div className="w-full">
          <label className="mb-2 block text-xs sm:text-sm font-medium text-black/80 flex justify-between items-end">
            <span>Prodotti in catalogo ({products.length})</span>
          </label>
          
          {isFetchingDB ? (
            <div className="h-28 sm:h-32 w-full bg-white/50 rounded-2xl border border-black/10 animate-pulse flex items-center justify-center">
              <p className="text-xs text-black/50">Caricamento da MongoDB...</p>
            </div>
          ) : products.length === 0 ? (
            <div className="p-4 bg-yellow-50 text-yellow-800 rounded-xl text-sm text-center">
              Nessun prodotto trovato nel database. Hai eseguito l'ingestion?
            </div>
          ) : (
            <div className="flex gap-3 overflow-x-auto pb-4 snap-x scrollbar-hide -mx-2 px-2">
              {products.map((prod) => {
                const isSelected = selectedProduct?.internal_id === prod.internal_id
                const hasAIData = prod.ai_generated_content?.reviews_summary ? true : false

                return (
                  <div
                    key={prod.internal_id}
                    onClick={() => handleSelectProduct(prod)}
                    className={`snap-start shrink-0 w-48 sm:w-56 cursor-pointer rounded-2xl border-2 transition-all duration-300 p-3 flex items-center gap-3 relative ${
                      isSelected 
                        ? 'border-indigo-500 bg-indigo-50/50 shadow-md' 
                        : 'border-white/50 bg-white/50 hover:bg-white hover:border-black/10'
                    }`}
                  >
                    <div className="w-12 h-12 shrink-0 rounded-xl bg-white border border-black/5 overflow-hidden flex items-center justify-center relative">
                      {prod.processed_data.productImage ? (
                        <img src={prod.processed_data.productImage} alt="prodotto" className="w-full h-full object-cover" />
                      ) : (
                        <span className="text-xl">📦</span>
                      )}
                      {hasAIData && (
                         <span className="absolute -top-1 -right-1 flex h-3 w-3">
                           <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
                           <span className="relative inline-flex rounded-full h-3 w-3 bg-green-500 border border-white"></span>
                         </span>
                      )}
                    </div>
                    {/* Testi */}
                    <div className="overflow-hidden">
                      <p className="text-xs font-semibold text-black truncate">{prod.processed_data.productName}</p>
                      <p className="text-[10px] text-black/50 truncate mt-0.5">{prod.processed_data.categoryName}</p>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>

        <AnimatePresence>
          {apiError && (
            <motion.div 
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="overflow-hidden"
            >
              <div className="p-3 bg-red-50/80 border border-red-100 rounded-xl text-xs sm:text-sm text-red-600 text-center flex items-center justify-center gap-2">
                <span>⚠️</span> {apiError}
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {reviews.length === 0 && (
          <div className="pt-2 text-center border-t border-black/5 mt-4">
            <PrimaryButton 
              className="w-full sm:w-auto mt-6" 
              onClick={handleGenerate} 
              disabled={isLoading || !selectedProduct}
            >
              {isLoading ? 'Generazione in corso...' : 'Genera Nuove Recensioni'}
            </PrimaryButton>
          </div>
        )}
      </div>

      {/* --- Risultati e Sintesi AI --- */}
      <AnimatePresence>
        {reviews.length > 0 && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            className="mt-6 sm:mt-8 space-y-4 overflow-hidden pt-6 border-t border-black/10"
          >
            <div className="flex justify-between items-center">
               <h3 className="text-xs sm:text-sm font-semibold text-black/80">
                 Recensioni Utenti ({reviews.length}):
               </h3>
               {/* 🌟 BOTTONE RIGENERA */}
               {!summary && (
                 <button onClick={handleRegenerate} className="text-xs text-black/40 hover:text-black/80 underline decoration-black/20 transition-colors flex items-center gap-1">
                   <span>🔄</span> Rigenera
                 </button>
               )}
            </div>
            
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
                    <div className="flex">
                      {[...Array(5)].map((_, index) => (
                        <svg 
                          key={index} 
                          viewBox="0 0 20 20" 
                          fill="currentColor" 
                          className={`h-3 w-3 sm:h-4 sm:w-4 transition-colors ${index < review.rating ? "text-amber-400" : "text-black/10"}`}
                        >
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
              
              {/* Mostra il pulsante Sintesi solo se non esiste già un riassunto */}
              {!summary && (
                <div className="text-center">
                  <button
                    onClick={handleSummarize}
                    disabled={isSummarizing}
                    className="w-full sm:w-auto bg-gray-900 hover:bg-gray-800 text-white font-medium py-3 px-6 rounded-xl shadow-md transition-all disabled:opacity-50 inline-flex items-center justify-center gap-2 mx-auto text-sm"
                  >
                    {isSummarizing ? "✨ Elaborazione AI in corso..." : "✨ Genera Sintesi e Salva in DB"}
                  </button>
                </div>
              )}

              {/* Messaggio di Errore AI */}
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

              {/* Risultato AI con Bottone RIGENERA */}
              <AnimatePresence>
                {summary && (
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="mt-4 max-w-3xl mx-auto bg-gradient-to-r from-blue-50 to-purple-50 p-6 rounded-2xl border border-blue-100/50 shadow-sm text-center"
                  >
                    <div className="flex items-center justify-center space-x-2 mb-4">
                      <span className="text-xs font-bold uppercase tracking-wider text-purple-600 bg-purple-100 px-3 py-1.5 rounded-full">
                        ✨ AI Summary
                      </span>
                    </div>
                    <p className="text-lg text-gray-700 italic leading-relaxed whitespace-pre-wrap">
                      "{summary}"
                    </p>
                    
                    <div className="mt-6 pt-4 border-t border-blue-200/50 flex justify-between items-center">
                       <span className="text-[10px] text-green-700 font-semibold bg-green-200/50 px-2 py-1 rounded border border-green-300/50">✓ Salvato su MongoDB</span>
                       <button 
                         onClick={handleRegenerate} 
                         className="text-[11px] font-medium text-black/50 hover:text-black hover:bg-black/5 px-2 py-1 rounded transition-all flex items-center gap-1.5"
                       >
                         <span>🔄</span> Rigenera Dati
                       </button>
                    </div>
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