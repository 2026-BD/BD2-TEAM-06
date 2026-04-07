import { useCallback, useRef, useState } from 'react'
import { motion } from 'framer-motion'
import { PrimaryButton } from './PrimaryButton'

type FileUploadCardProps = {
  files: File[]
  onFilesSelected: (files: File[]) => void
}

export function FileUploadCard({ files, onFilesSelected }: FileUploadCardProps) {
  const [isDragging, setIsDragging] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const maxUploadSizeBytes = 100 * 1024 * 1024

  const updateFiles = useCallback(
    (fileList: FileList | null) => {
      if (!fileList) {
        return
      }

      const allowedExtensions = ['csv', 'xml']
      const nextFile = Array.from(fileList).find((file) => {
        const extension = file.name.split('.').pop()?.toLowerCase()
        return extension !== undefined && allowedExtensions.includes(extension)
      })

      if (!nextFile) {
        setErrorMessage('Only .csv and .xml files are supported.')
        onFilesSelected([])
        return
      }

      if (nextFile.size > maxUploadSizeBytes) {
        setErrorMessage('File too large. Max size is 100 MB.')
        onFilesSelected([])
        return
      }

      setErrorMessage(null)
      onFilesSelected([nextFile])
    },
    [onFilesSelected],
  )

  const onDrop = useCallback(
    (event: React.DragEvent<HTMLLabelElement>) => {
      event.preventDefault()
      setIsDragging(false)
      updateFiles(event.dataTransfer.files)
    },
    [updateFiles],
  )

  return (
    <motion.section
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
      className="w-full max-w-3xl rounded-[30px] border border-black/10 bg-white/70 p-4 shadow-[0_25px_55px_rgba(15,15,15,0.08)] backdrop-blur-2xl sm:p-6"
    >
      <label
        className={`group flex min-h-64 cursor-pointer flex-col items-center justify-center rounded-3xl border border-dashed px-4 py-8 text-center transition-all duration-300 ${
          isDragging
            ? 'border-accent bg-accent/10'
            : 'border-black/20 bg-white/70 hover:border-black/35 hover:bg-white'
        }`}
        onDragOver={(event) => {
          event.preventDefault()
          setIsDragging(true)
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={onDrop}
      >
        <div className="mb-4 grid h-14 w-14 place-items-center rounded-2xl bg-black text-white shadow-[0_12px_20px_rgba(15,15,15,0.25)]">
          <svg viewBox="0 0 24 24" className="h-6 w-6" aria-hidden="true">
            <path
              d="M12 16V7m0 0-3.5 3.5M12 7l3.5 3.5M4 17.5A2.5 2.5 0 0 0 6.5 20h11A2.5 2.5 0 0 0 20 17.5"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </div>

        <h2 className="text-xl font-semibold tracking-tight text-black sm:text-2xl">
          Drop files here
        </h2>
        <p className="mt-2 max-w-md text-sm text-black/55 sm:text-base">
          Drag and drop one .csv or .xml file, or select it from your device. The file is uploaded immediately. (Max size: 100 MB)
        </p>

        <div className="mt-6">
          <PrimaryButton
            type="button"
            onClick={(event) => {
              event.preventDefault()
              inputRef.current?.click()
            }}
          >
            Select File
          </PrimaryButton>
        </div>

        <input
          ref={inputRef}
          type="file"
          className="sr-only"
          accept=".csv,.xml,text/csv,application/xml,text/xml"
          onChange={(event) => updateFiles(event.target.files)}
        />
      </label>

      {errorMessage && (
        <p className="mt-4 rounded-2xl border border-red-200 bg-red-50 px-4 py-2 text-sm text-red-700">
          {errorMessage}
        </p>
      )}

      {files.length > 0 && (
        <motion.ul
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="mt-5 space-y-2"
        >
          {files.slice(0, 1).map((file) => (
            <li
              key={`${file.name}-${file.lastModified}`}
              className="flex items-center justify-between rounded-2xl border border-black/10 bg-white/80 px-4 py-3 text-sm"
            >
              <span className="truncate pr-3 text-black/80">{file.name}</span>
              <span className="shrink-0 text-black/45">{formatSize(file.size)}</span>
            </li>
          ))}
        </motion.ul>
      )}
    </motion.section>
  )
}

function formatSize(sizeInBytes: number) {
  if (sizeInBytes < 1024) {
    return `${sizeInBytes} B`
  }
  if (sizeInBytes < 1024 * 1024) {
    return `${(sizeInBytes / 1024).toFixed(1)} KB`
  }
  return `${(sizeInBytes / (1024 * 1024)).toFixed(1)} MB`
}
