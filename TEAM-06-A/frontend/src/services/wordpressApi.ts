export type GenerateWordpressXmlResponse = {
  message: string
  filePath: string
  fileName: string
  totalItems: number
  sizeBytes: number
}

const BACKEND_BASE_URL = 'http://localhost:3001'

export async function generateWordpressXml(): Promise<GenerateWordpressXmlResponse> {
  const response = await fetch(`${BACKEND_BASE_URL}/api/generate-wordpress-xml`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({}),
  })

  const payload = (await response.json()) as Partial<GenerateWordpressXmlResponse> & { error?: string }

  if (!response.ok) {
    throw new Error(payload.error ?? 'Errore durante la generazione del file XML WordPress.')
  }

  return {
    message: payload.message ?? 'File XML WordPress generato con successo.',
    filePath: payload.filePath ?? '/wordpress/wordpress-export.xml',
    fileName: payload.fileName ?? 'wordpress-export.xml',
    totalItems: payload.totalItems ?? 0,
    sizeBytes: payload.sizeBytes ?? 0,
  }
}
