# Schema Logico e Regole di Normalizzazione - mybody.it

## 1. Contesto e Obiettivo
Questo documento definisce il modello dati logico per la pipeline di generazione contenuti di *mybody.it* . Definisce i campi standard estratti dal feed in affiliazione, la struttura dell'oggetto `custom_attributes` per le categorie specifiche e le regole applicative di pulizia e normalizzazione dei dati grezzi.

---

## 2. Attributi Base
Questi attributi devono essere sempre presenti o gestiti per ogni prodotto elaborato dalla pipeline.

* **`productId`** (String): Identificativo univoco del prodotto nel sistema di origine.
* **`EAN`** (String): Codice a barre internazionale.
* **`productName`** (String): Nome commerciale del prodotto.
* **`brand`** (String): Marca del prodotto.
* **`categoryName`** (String): Macrocategoria di appartenenza.
* **`price`** (Float): Prezzo di vendita.
* **`productImage`** (String): URL dell'immagine principale fornita dal feed.
* **`deepLink`** (String): URL della pagina specifica del prodotto.
* **`productDescription`** (String): Descrizione grezza fornita dal produttore.

---

## 3. Attributi Dinamici (`custom_attributes`)
Gli attributi seguenti vengono valorizzati solo se il prodotto appartiene alla `categoryName` corrispondente. Nel JSON finale, verranno racchiusi all'interno di un oggetto `custom_attributes`.

### Categoria: Nutrizione
* **`formato`** (String): Es. "Polvere", "Compresse", "Liquido".
* **`gusto`** (String): Es. "Cioccolato", "Neutro".
* **`peso_netto_grammi`** (Integer): Peso netto del prodotto.
* **`allergeni`** (Array di Stringhe): Lista delle sostanze allergizzanti (es. `["Lattosio", "Soia"]`).
* **`vegano`** (Boolean): Indica se il prodotto è certificato vegano.
* **`senza_glutine`** (Boolean): Indica se il prodotto è gluten-free.

### Categoria: Esercizio fisico e fitness
* **`tipo_attrezzo`** (String): Es. "Manubrio", "Tappetino".
* **`materiale`** (String): Es. "Ghisa", "TPE".
* **`peso_kg`** (Float): Peso dell'attrezzo (se applicabile).
* **`dimensioni_cm`** (String): Dimensioni fisiche (es. "183x61").
* **`tipologia_allenamento`** (Array di Stringhe): Es. `["Forza", "Ipertrofia"]`

### Categoria: Cura del corpo
* **`zona_applicazione`** (Array di Stringhe): Es. `["Viso", "Corpo"]`
* **`tipo_pelle_consigliata`** (String): Es. "Secca", "Tutti".
* **`volume_ml`** (Integer): Quantità di prodotto in ml.
* **`ingredienti_chiave`** (Array di Stringhe): Principi attivi principali (es. `["Aloe Vera"]`).
* **`bio_certificato`** (Boolean): Indica se è un cosmetico biologico.

---

## 4. Regole di Normalizzazione (Data Cleaning)
Il modulo di ingestione dovrà applicare rigorosamente le seguenti trasformazioni prima di salvare i dati a database:

1. **Gestione Valori Nulli/Mancanti:** * Se una cella del CSV è vuota, il campo deve essere ignorato e non deve comparire nell'oggetto JSON finale con valore stringa vuota `""`.
2. **Formattazione Prezzi (`price` e `peso_kg`):**
   * Sostituire le virgole con punti decimali prima del cast (es. `15,99` diventa `15.99`).
   * Rimuovere eventuali valute (es. "€") se presenti nel CSV.
3. **Conversione Array (es. `allergeni`, `ingredienti_chiave`):**
   * Nel CSV i valori multipli sono separati dal carattere pipe `|`.
   * Il parser deve effettuare lo split e trasformarli in un Array JSON nativo.
4. **Conversione Booleani (`vegano`, `bio_certificato`):**
   * Valori testuali "TRUE" o "FALSE" nel CSV (case-insensitive) devono essere convertiti in boolean nativi (`true` / `false`).
   * Celle vuote in colonne booleane verranno trattate di default come `false` o omesse.
5. **Pulizia Stringhe (Trim):**
   * Applicare la funzione `trim()` a tutte le stringhe (`productName`, `brand`) per rimuovere spazi bianchi accidentali all'inizio e alla fine del testo.
