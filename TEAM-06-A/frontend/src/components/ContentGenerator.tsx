import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'

type SeoData = {
  meta_description: string
  meta_keywords: string
}

type ContentData = {
  title: string
  short_description: string
  full_text: string
  seo: SeoData
}

type ProductDB = {
  internal_id: string
  processed_data: {
    productName: string
    categoryName: string
    productImage?: string
  }
  ai_generated_content?: {
    title?: string
  }
}

export function ContentGenerator() {
  const [products, setProducts] = useState<ProductDB[]>([])
  const [selectedProduct, setSelectedProduct] = useState<ProductDB | null>(null)
  const [isFetchingDB, setIsFetchingDB] = useState(true)

  const [searchQuery, setSearchQuery] = useState('')
  const [selectedCategory, setSelectedCategory] = useState('Tutte')

  const [content, setContent] = useState<ContentData | null>(null)
  const [isGenerating, setIsGenerating] = useState(false)
  const [apiError, setApiError] = useState<string | null>(null)
  const resultRef = useRef<HTMLDivElement>(null)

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

  const handleSelectProduct = async (prod: ProductDB) => {
  setSelectedProduct(prod)
  setApiError(null)
  setContent(null)

  if (prod.ai_generated_content?.title) {
    try {
      const response = await fetch(`http://127.0.0.1:3001/api/product-content/${prod.internal_id}`)
      if (response.ok) {
        const data = await response.json()
        setContent(data)
      }
    } catch (error) {
      console.error("Errore fetch contenuto esistente:", error)
    }
  }
}

  const handleGenerate = async () => {
    if (!selectedProduct) return
    setIsGenerating(true)
    setApiError(null)
    setContent(null)

    setTimeout(() => {
      resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }, 100)

    try {
      const response = await fetch('http://127.0.0.1:3001/api/generate-content', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ internal_id: selectedProduct.internal_id })
      })

      const data = await response.json()

      if (response.ok) {
        setContent(data)
        setProducts(prev => prev.map(p =>
          p.internal_id === selectedProduct.internal_id
            ? { ...p, ai_generated_content: { ...p.ai_generated_content, title: data.title } }
            : p
        ))
      } else {
        setApiError(data.error || "Errore sconosciuto durante la generazione.")
      }
    } catch (error) {
      console.error("Errore di rete:", error)
      setApiError("Impossibile connettersi al server.")
    } finally {
      setIsGenerating(false)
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
          Pipeline AI Contenuti
        </h2>
        <p className="mt-2 text-xs text-black/55 sm:text-base">
          Seleziona un prodotto per generare titolo, descrizione e testo ottimizzato per il CMS.
        </p>
      </div>

      <div className="space-y-6">

        {/* Barra di ricerca */}
        <div className="w-full space-y-4">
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

          {/* Filtri categorie */}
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

        {/* Carosello prodotti */}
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
                const hasContent = prod.ai_generated_content?.title ? true : false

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
                      {hasContent && (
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

        {selectedProduct && !content &&(
          <div className="pt-4 text-center border-t border-black/5 mt-4">
            <button
              onClick={handleGenerate}
              disabled={isGenerating}
              className="w-full sm:w-auto bg-gray-900 hover:bg-gray-800 text-white font-medium py-3 px-8 rounded-xl shadow-lg hover:shadow-xl transition-all disabled:opacity-50 inline-flex items-center justify-center gap-2 mx-auto text-sm"
            >
              {isGenerating ? (
                <>
                  <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
                  Generazione in corso...
                </>
              ) : (
                '✨ Genera Contenuto AI'
              )}
            </button>
          </div>
        )}
      </div>

      {/* Risultato generazione */}
      <AnimatePresence>
        {content && (
          <motion.div
            ref={resultRef}
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            className="mt-6 sm:mt-8 space-y-5 overflow-hidden pt-6 border-t border-black/10"
          >
            {/* Titolo */}
            <div className="rounded-2xl border border-black/5 bg-white/90 p-4 shadow-sm">
              <p className="text-[10px] font-bold uppercase tracking-widest text-indigo-500 mb-1">Titolo</p>
              <p className="text-base font-semibold text-gray-900">{content.title}</p>
            </div>

            {/* Descrizione breve */}
            <div className="rounded-2xl border border-black/5 bg-white/90 p-4 shadow-sm">
              <p className="text-[10px] font-bold uppercase tracking-widest text-indigo-500 mb-1">Descrizione Breve</p>
              <p className="text-sm text-gray-700 leading-relaxed">{content.short_description}</p>
            </div>

            {/* Testo completo */}
            <div className="rounded-2xl border border-black/5 bg-white/90 p-4 shadow-sm">
              <p className="text-[10px] font-bold uppercase tracking-widest text-indigo-500 mb-1">Testo Completo</p>
              <p className="text-sm text-gray-700 leading-relaxed whitespace-pre-wrap">{content.full_text}</p>
            </div>

            {/* SEO */}
            <div className="rounded-2xl border border-indigo-100 bg-indigo-50/60 p-4 shadow-sm">
              <p className="text-[10px] font-bold uppercase tracking-widest text-indigo-500 mb-3">SEO</p>
              <div className="space-y-2">
                <div>
                  <p className="text-[10px] font-semibold text-black/50 uppercase tracking-wider mb-0.5">Meta Description</p>
                  <p className="text-xs text-gray-700">{content.seo.meta_description}</p>
                </div>
                <div>
                  <p className="text-[10px] font-semibold text-black/50 uppercase tracking-wider mb-0.5">Keywords</p>
                  <p className="text-xs text-gray-700">{content.seo.meta_keywords}</p>
                </div>
              </div>
            </div>

            {/* Footer salvato */}
            <div className="flex justify-between items-center pt-2">
              <span className="text-[10px] sm:text-xs text-emerald-700 font-semibold bg-emerald-100/80 px-3 py-1.5 rounded-full border border-emerald-200 shadow-sm flex items-center gap-1.5">
                <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="3" d="M5 13l4 4L19 7"></path></svg>
                Salvato su MongoDB
              </span>
              <button
                onClick={handleGenerate}
                className="text-[11px] sm:text-xs font-semibold text-gray-500 hover:text-indigo-600 hover:bg-indigo-50 px-3 py-1.5 rounded-full transition-all flex items-center gap-1.5 border border-transparent hover:border-indigo-100"
              >
                <span>🔄</span> Rigenera
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.section>
  )
}