export type GenerateWordpressXmlResponse = {
  message: string
  filePath: string
  fileName: string
  totalItems: number
  sizeBytes: number
}

const BACKEND_BASE_URL = 'http://localhost:3001'
const DEFAULT_WORDPRESS_EXPORT_LIMIT = 20

export async function generateWordpressXml(
  limit: number = DEFAULT_WORDPRESS_EXPORT_LIMIT,
): Promise<GenerateWordpressXmlResponse> {
  const response = await fetch(`${BACKEND_BASE_URL}/api/generate-wordpress-xml`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ limit }),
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

export async function downloadWordpressXml(limit: number, fileName: string): Promise<void> {
  const params = new URLSearchParams({ limit: String(limit) })
  const response = await fetch(`${BACKEND_BASE_URL}/api/export/wordpress/wxr?${params.toString()}`)

  if (!response.ok) {
    const payload = (await response.json()) as { error?: string }
    throw new Error(payload.error ?? 'Errore durante il download del file XML WordPress.')
  }

  const blob = await response.blob()
  const fileUrl = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = fileUrl
  link.download = fileName
  document.body.append(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(fileUrl)
}
