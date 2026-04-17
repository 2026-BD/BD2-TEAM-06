import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { PrimaryButton } from './PrimaryButton'

// Tipi aggiornati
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

  const [searchQuery, setSearchQuery] = useState('')
  const [selectedCategory, setSelectedCategory] = useState('Tutte')

  const [reviews, setReviews] = useState<Review[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [summary, setSummary] = useState<string | null>(null)
  const [isSummarizing, setIsSummarizing] = useState(false)
  
  const [apiError, setApiError] = useState<string | null>(null)
  const [aiError, setAiError] = useState<string | null>(null)
  const aiSectionRef = useRef<HTMLDivElement>(null)

  // Fetch iniziale dei prodotti dal DB
  useEffect(() => {
    const fetchProducts = async () => {
      try {
        const response = await fetch('http://127.0.0.1:3001/api/products')
        if (!response.ok) throw new Error('Network response was not ok')
        const data = await response.json()
        setProducts(data)
        if (data.length > 0) handleSelectProduct(data[0])
      } catch (error) {
        console.error("Errore fetch db:", error)
        setApiError("Impossibile caricare i prodotti dal Database MongoDB.")
      } finally {
        setIsFetchingDB(false)
      }
    }
    fetchProducts()
  }, [])

  const uniqueCategories = ['Tutte', ...Array.from(new Set(products.map(p => p.processed_data.categoryName))).filter(Boolean)]
  
  const filteredProducts = products.filter(prod => {
    const matchesSearch = prod.processed_data.productName.toLowerCase().includes(searchQuery.toLowerCase())
    const matchesCategory = selectedCategory === 'Tutte' || prod.processed_data.categoryName === selectedCategory
    return matchesSearch && matchesCategory
  })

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
        
        <div className="w-full space-y-4">
          
          {/* Barra di ricerca  */}
          <div className="relative group">
            <div className="absolute inset-y-0 left-0 flex items-center pl-4 pointer-events-none">
              <svg className="w-4 h-4 text-black/30 group-focus-within:text-indigo-500 transition-colors" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </div>
            <input
              type="text"
              placeholder="Cerca un prodotto nel catalogo..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full rounded-2xl border border-black/10 bg-white/60 px-4 py-3 pl-11 text-sm text-black placeholder-black/40 outline-none backdrop-blur-md transition-all focus:border-indigo-500/50 focus:bg-white focus:ring-4 focus:ring-indigo-500/10 shadow-sm"
            />
          </div>

          {/* Filtri Categorie Eleganti */}
          {!isFetchingDB && uniqueCategories.length > 1 && (
            <div className="flex items-center gap-2 overflow-x-auto pb-2 scrollbar-hide -mx-1 px-1">
              <span className="text-[10px] font-bold text-black/30 uppercase tracking-wider mr-1 shrink-0">Filtra:</span>
              {uniqueCategories.map(cat => (
                <button
                  key={cat}
                  onClick={() => setSelectedCategory(cat)}
                  className={`whitespace-nowrap shrink-0 rounded-xl border px-3 py-1.5 text-xs transition-all duration-300 font-medium ${
                    selectedCategory === cat
                      ? 'border-indigo-500 bg-indigo-50 text-indigo-700 shadow-sm'
                      : 'border-black/5 bg-white/40 text-black/60 hover:bg-white hover:border-black/15 hover:text-black'
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* CAROSELLO PRODOTTI DAL DATABASE */}
        <div className="w-full pt-2">
          <div className="mb-3 flex justify-between items-end">
            <h3 className="text-sm font-semibold text-black/80">
              Prodotti Trovati ({filteredProducts.length})
            </h3>
          </div>
          
          {isFetchingDB ? (
            <div className="h-24 sm:h-28 w-full bg-white/50 rounded-2xl border border-black/10 animate-pulse flex items-center justify-center shadow-sm">
              <p className="text-xs font-medium text-black/40 flex items-center gap-2">
                <svg className="animate-spin h-4 w-4 text-black/40" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
                Caricamento catalogo...
              </p>
            </div>
          ) : filteredProducts.length === 0 ? (
            <div className="p-8 bg-white/40 border border-black/5 rounded-2xl text-sm text-center text-black/50 shadow-sm">
              Nessun prodotto corrisponde alla tua ricerca. 🤷🏻‍♀️
            </div>
          ) : (
            <div className="flex gap-3 overflow-x-auto pb-4 snap-x scrollbar-hide -mx-2 px-2">
              {filteredProducts.map((prod) => {
                const isSelected = selectedProduct?.internal_id === prod.internal_id
                const hasAIData = prod.ai_generated_content?.reviews_summary ? true : false

                return (
                  <div
                    key={prod.internal_id}
                    onClick={() => handleSelectProduct(prod)}
                    className={`snap-start shrink-0 w-48 sm:w-56 cursor-pointer rounded-2xl border-2 transition-all duration-300 p-3 flex items-center gap-3 relative ${
                      isSelected 
                        ? 'border-indigo-500 bg-white shadow-md scale-[1.02]' 
                        : 'border-transparent bg-white/60 hover:bg-white hover:border-black/10 shadow-sm'
                    }`}
                  >
                      <div className="relative shrink-0">
                      <div className="w-12 h-12 rounded-xl bg-gray-50 border border-black/5 overflow-hidden flex items-center justify-center">
                        {prod.processed_data.productImage ? (
                          <img src={prod.processed_data.productImage} alt="prodotto" className="w-full h-full object-cover" />
                        ) : (
                          <span className="text-xl opacity-50">📦</span>
                        )}
                      </div>
                      {hasAIData && (
                        <span className="absolute -top-1 -right-1 flex h-3 w-3">
                          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                          <span className="relative inline-flex rounded-full h-3 w-3 bg-emerald-500 border-2 border-white"></span>
                        </span>
                      )}
                    </div>

                    <div className="overflow-hidden">
                      <p className="text-xs font-semibold text-gray-900 truncate">{prod.processed_data.productName}</p>
                      <p className="text-[10px] text-gray-500 truncate mt-0.5">{prod.processed_data.categoryName}</p>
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
              <div className="p-3 bg-red-50/80 border border-red-100 rounded-xl text-xs sm:text-sm text-red-600 text-center flex items-center justify-center gap-2 shadow-sm">
                <span>⚠️</span> {apiError}
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {reviews.length === 0 && selectedProduct && (
          <div className="pt-4 text-center border-t border-black/5 mt-4">
            <PrimaryButton 
              className="w-full sm:w-auto mt-2 shadow-md hover:shadow-lg transition-shadow" 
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
               {!summary && (
                 <button onClick={handleRegenerate} className="text-xs font-medium text-indigo-600 hover:text-indigo-800 transition-colors flex items-center gap-1 bg-indigo-50 hover:bg-indigo-100 px-3 py-1.5 rounded-full">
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
                  className="rounded-2xl border border-black/5 bg-white/90 p-4 shadow-sm hover:shadow-md transition-shadow"
                >
                  <div className="mb-2 flex items-center justify-between">
                    <span className="text-xs sm:text-sm font-semibold text-gray-900">{review.author}</span>
                    <div className="flex">
                      {[...Array(5)].map((_, index) => (
                        <svg 
                          key={index} 
                          viewBox="0 0 20 20" 
                          fill="currentColor" 
                          className={`h-3 w-3 sm:h-4 sm:w-4 transition-colors ${index < review.rating ? "text-amber-400" : "text-gray-200"}`}
                        >
                          <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                        </svg>
                      ))}
                    </div>
                  </div>
                  <p className="text-[11px] sm:text-xs text-gray-600 leading-relaxed">{review.text}</p>
                </motion.div>
              ))}
            </div>

            {/* SEZIONE GEMINI AI */}
            <div ref={aiSectionRef} className="mt-8 pt-6 border-t border-black/5">
              
              {!summary && (
                <div className="text-center">
                  <button
                    onClick={handleSummarize}
                    disabled={isSummarizing}
                    className="w-full sm:w-auto bg-gray-900 hover:bg-gray-800 text-white font-medium py-3 px-8 rounded-xl shadow-lg hover:shadow-xl transition-all disabled:opacity-50 inline-flex items-center justify-center gap-2 mx-auto text-sm"
                  >
                    {isSummarizing ? (
                      <>
                        <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
                        Elaborazione AI in corso...
                      </>
                    ) : (
                      "✨ Genera Sintesi e Salva in DB"
                    )}
                  </button>
                </div>
              )}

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
                    initial={{ opacity: 0, scale: 0.95 }}
                    animate={{ opacity: 1, scale: 1 }}
                    className="mt-6 max-w-3xl mx-auto bg-gradient-to-br from-indigo-50 via-white to-purple-50 p-6 sm:p-8 rounded-3xl border border-indigo-100 shadow-lg text-center relative overflow-hidden"
                  >
                    {/* Elemento decorativo di sfondo */}
                    <div className="absolute top-0 right-0 -mt-4 -mr-4 w-24 h-24 bg-gradient-to-br from-purple-200 to-indigo-200 rounded-full blur-2xl opacity-50 pointer-events-none"></div>
                    
                    <div className="flex items-center justify-center space-x-2 mb-6 relative z-10">
                      <span className="text-[10px] sm:text-xs font-bold uppercase tracking-widest text-indigo-700 bg-indigo-100/80 px-4 py-1.5 rounded-full border border-indigo-200/50 shadow-sm backdrop-blur-sm">
                        ✨ AI Summary
                      </span>
                    </div>
                    <p className="text-base sm:text-lg text-gray-800 italic leading-relaxed whitespace-pre-wrap relative z-10 font-medium">
                      "{summary}"
                    </p>
                    
                    <div className="mt-8 pt-5 border-t border-indigo-100 flex justify-between items-center relative z-10">
                       <span className="text-[10px] sm:text-xs text-emerald-700 font-semibold bg-emerald-100/80 px-3 py-1.5 rounded-full border border-emerald-200 shadow-sm flex items-center gap-1.5">
                         <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="3" d="M5 13l4 4L19 7"></path></svg>
                         Salvato su MongoDB
                       </span>
                       <button 
                         onClick={handleRegenerate} 
                         className="text-[11px] sm:text-xs font-semibold text-gray-500 hover:text-indigo-600 hover:bg-indigo-50 px-3 py-1.5 rounded-full transition-all flex items-center gap-1.5 border border-transparent hover:border-indigo-100"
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