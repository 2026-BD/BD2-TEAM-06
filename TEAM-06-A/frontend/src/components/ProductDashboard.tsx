import { useState, useEffect, useMemo } from 'react'
import { motion, AnimatePresence } from 'framer-motion'

interface Product {
  internal_id: string;
  processed_data: {
    productName: string;
    categoryName: string;
    productImage?: string;
  };
  ai_generated_content?: {
    title?: string;
    reviews_summary?: string;
    images?: Array<{ url: string }>;
  };
}

export function ProductDashboard({ products: initialProducts = [] }: { products?: Product[] }) {
  const [sourceProducts, setSourceProducts] = useState<Product[]>(initialProducts)
  const [isFetching, setIsFetching] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const [filterStatus, setFilterStatus] = useState('Tutti')
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null)

  // STATO LOCALE PER LA GENERAZIONE 
  const [isGenerating, setIsGenerating] = useState(false)

  useEffect(() => {
    if (initialProducts && initialProducts.length > 0) {
      setSourceProducts(initialProducts)
      return
    }

    const fetchProducts = async () => {
      setIsFetching(true)
      try {
        const response = await fetch('http://localhost:3001/api/products')
        if (!response.ok) throw new Error('Errore nel caricamento')
        const data = await response.json()
        setSourceProducts(data)
      } catch (error) {
        console.error("Errore dashboard fetch:", error)
      } finally {
        setIsFetching(false)
      }
    }
    fetchProducts()
  }, []) 

  // LOGICA DI GENERAZIONE IMMAGINE
  const handleGenerateImage = async () => {
    if (!selectedProduct) return
    setIsGenerating(true)
    
    try {
      const response = await fetch('http://localhost:3001/api/generate-product-image', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ internal_id: selectedProduct.internal_id })
      })
      
      if (response.ok) {
        const newImage = await response.json()
        
        // Aggiorniamo la sorgente dati per riflettere il cambiamento nella tabella
        const updatedProducts = sourceProducts.map(p => 
          p.internal_id === selectedProduct.internal_id 
          ? { ...p, ai_generated_content: { ...p.ai_generated_content, images: [...(p.ai_generated_content?.images || []), newImage] } }
          : p
        )
        setSourceProducts(updatedProducts)
        
        // Aggiorniamo il prodotto selezionato per mostrare la nuova immagine subito
        setSelectedProduct(prev => prev ? {
          ...prev,
          ai_generated_content: {
            ...prev.ai_generated_content,
            images: [...(prev.ai_generated_content?.images || []), newImage]
          }
        } : null)
      }
    } catch (e) {
      console.error("Errore generazione:", e)
    } finally {
      setIsGenerating(false)
    }
  }

  const filtered = useMemo(() => {
    return sourceProducts.filter(p => {
      const name = p.processed_data?.productName?.toLowerCase() || ""
      const matchesSearch = name.includes(searchTerm.toLowerCase())
      const hasImage = (p.ai_generated_content?.images?.length ?? 0) > 0
      const isIncomplete = !p.ai_generated_content?.title

      if (filterStatus === 'Con Immagine') return matchesSearch && hasImage
      if (filterStatus === 'Incompleti') return matchesSearch && isIncomplete
      return matchesSearch
    })
  }, [sourceProducts, searchTerm, filterStatus])

  return (
    <div className="w-full space-y-6">
      {/* HEADER & FILTRI */}
      <div className="flex flex-col sm:flex-row justify-between items-center gap-4 bg-white/50 p-4 rounded-2xl border border-black/5 backdrop-blur-md shadow-sm">
        <div className="relative w-full sm:w-64">
          <input 
            type="text" 
            placeholder="Cerca nel catalogo..."
            value={searchTerm}
            className="w-full bg-white/80 border border-black/10 px-4 py-2 pl-10 rounded-xl text-sm outline-none focus:ring-2 focus:ring-indigo-500/20 transition-all text-black"
            onChange={(e) => setSearchTerm(e.target.value)}
          />
          <span className="absolute left-3 top-2.5 opacity-30 text-sm">🔍</span>
        </div>
        
        <div className="flex gap-2 p-1 bg-black/5 rounded-xl">
          {['Tutti', 'Con Immagine', 'Incompleti'].map(status => (
            <button 
              key={status}
              onClick={() => setFilterStatus(status)}
              className={`px-3 py-1.5 rounded-lg text-[11px] font-bold transition-all ${
                filterStatus === status ? 'bg-white text-black shadow-sm' : 'text-black/40 hover:text-black/60'
              }`}
            >
              {status}
            </button>
          ))}
        </div>
      </div>

      {/* TABELLA */}
      <div className="overflow-hidden rounded-3xl border border-black/10 bg-white/60 backdrop-blur-xl shadow-[0_8px_30px_rgb(0,0,0,0.04)]">
        {isFetching ? (
          <div className="p-20 text-center text-black/20 font-medium animate-pulse">
            Sincronizzazione catalogo in corso...
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead className="bg-black/[0.02] text-[10px] uppercase tracking-[0.15em] text-black/40 border-b border-black/5">
                <tr>
                  <th className="px-6 py-5">Dettaglio Prodotto</th>
                  <th className="px-6 py-5">Pipeline</th>
                  <th className="px-6 py-5">Visual Assets</th>
                  <th className="px-6 py-5 text-right">Azioni</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-black/[0.03]">
                <AnimatePresence mode='popLayout'>
                  {filtered.map((prod) => (
                    <motion.tr 
                      layout
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      key={prod.internal_id} 
                      className="hover:bg-white/40 transition-colors group"
                    >
                      <td className="px-6 py-4 text-black">
                        <div className="flex items-center gap-4">
                          <div className="w-12 h-12 rounded-xl bg-white border border-black/5 overflow-hidden flex-shrink-0 shadow-sm">
                            <img 
                              src={prod.ai_generated_content?.images?.[0]?.url || prod.processed_data.productImage} 
                              alt="prodotto" 
                              className="w-full h-full object-cover"
                              onError={(e) => { (e.target as HTMLImageElement).src = 'https://placehold.co/100?text=📦' }}
                            />
                          </div>
                          <div className="min-w-0">
                            <p className="text-sm font-bold truncate">{prod.processed_data.productName}</p>
                            <p className="text-[10px] font-medium text-black/30 uppercase tracking-wider">{prod.processed_data.categoryName}</p>
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <div className="flex gap-1.5">
                          <StatusBadge active={!!prod.ai_generated_content?.title} label="TXT" />
                          <StatusBadge active={!!prod.ai_generated_content?.reviews_summary} label="REV" />
                          <StatusBadge active={(prod.ai_generated_content?.images?.length ?? 0) > 0} label="IMG" />
                        </div>
                      </td>
                      <td className="px-6 py-4">
                         <div className="flex flex-col">
                           <span className="text-xs font-bold text-black/70">
                             {prod.ai_generated_content?.images?.length || 0} AI Assets
                           </span>
                           <span className="text-[9px] text-black/30 uppercase font-black tracking-tighter text-black/30">Database: MongoDB</span>
                         </div>
                      </td>
                      <td className="px-6 py-4 text-right">
                        <button 
                          onClick={() => setSelectedProduct(prod)}
                          className="px-4 py-2 rounded-xl bg-black text-white text-[10px] font-bold hover:bg-indigo-600 transition-all shadow-md active:scale-95"
                        >
                          GESTISCI →
                        </button>
                      </td>
                    </motion.tr>
                  ))}
                </AnimatePresence>
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* MODALE DI DETTAGLIO */}
      <AnimatePresence>
        {selectedProduct && (
          <div className="fixed inset-0 z-[100] flex items-center justify-center p-4">
            <motion.div 
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setSelectedProduct(null)}
              className="absolute inset-0 bg-black/60 backdrop-blur-md"
            />
            
            <motion.div 
              initial={{ scale: 0.9, opacity: 0, y: 20 }}
              animate={{ scale: 1, opacity: 1, y: 0 }}
              exit={{ scale: 0.9, opacity: 0, y: 20 }}
              className="relative bg-white w-full max-w-4xl max-h-[90vh] overflow-hidden rounded-[32px] shadow-2xl flex flex-col text-black"
            >
              <div className="p-6 border-b border-black/5 flex justify-between items-center">
                <h2 className="text-xl font-bold text-black">{selectedProduct.processed_data.productName}</h2>
                <button 
                  onClick={() => setSelectedProduct(null)}
                  className="p-2 hover:bg-black/5 rounded-full transition-colors"
                >
                  <svg className="w-5 h-5" fill="none" stroke="black" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.5" d="M6 18L18 6M6 6l12 12"/></svg>
                </button>
              </div>

              <div className="flex-1 overflow-y-auto p-8 space-y-10">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-10">
                  {/* Sezione Testi */}
                  <div className="space-y-6">
                    <section className="p-6 bg-black/5 rounded-2xl border border-black/5">
                      <h3 className="text-[10px] font-black uppercase text-black/40 mb-3 tracking-tighter">AI Editorial Content</h3>
                      <p className="text-sm font-bold text-black mb-2">{selectedProduct.ai_generated_content?.title || "Titolo non ancora generato"}</p>
                      <p className="text-xs text-black/60 leading-relaxed italic">"{selectedProduct.ai_generated_content?.reviews_summary || "Sintesi recensioni non disponibile."}"</p>
                    </section>
                  </div>

                  {/* Sezione Visual Gallery */}
                  <div className="space-y-6">
                    <h3 className="text-[10px] font-black uppercase text-black/40 tracking-tighter">Visual Gallery</h3>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="aspect-square rounded-2xl overflow-hidden border border-black/5 bg-gray-50">
                        <img src={selectedProduct.processed_data.productImage} className="w-full h-full object-cover" alt="Original" />
                      </div>
                      {selectedProduct.ai_generated_content?.images?.map((img, idx) => (
                        <div key={idx} className="aspect-square rounded-2xl overflow-hidden border-2 border-indigo-500/20 bg-indigo-50">
                          <img src={img.url} className="w-full h-full object-cover" alt="AI Generated" />
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="pt-8 border-t border-black/5">
                  <div className="flex items-center justify-between bg-indigo-50/50 p-6 rounded-[24px] border border-indigo-100">
                    <div>
                      <h4 className="text-sm font-bold text-black">Visual Enrichment</h4>
                      <p className="text-xs text-black/50">Crea nuove immagini AI coerenti con questo prodotto.</p>
                    </div>
                    <button 
                      onClick={handleGenerateImage}
                      disabled={isGenerating}
                      className="relative px-6 py-3 bg-indigo-600 text-white text-xs font-bold rounded-xl hover:bg-indigo-700 transition-all shadow-lg shadow-indigo-200 disabled:opacity-50 flex items-center gap-3"
                    >
                      {isGenerating ? (
                        <>
                          <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                          <span>ELABORAZIONE...</span>
                        </>
                      ) : (
                        <>
                          <span>✨</span>
                          <span>GENERA AI IMAGE</span>
                        </>
                      )}
                    </button>
                  </div>
                </div>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  )
}

function StatusBadge({ active, label }: { active: boolean, label: string }) {
  return (
    <span className={`px-2 py-0.5 rounded-md text-[9px] font-black border transition-all ${
      active 
      ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-600' 
      : 'bg-black/5 border-black/5 text-black/20'
    }`}>
      {label}
    </span>
  )
}