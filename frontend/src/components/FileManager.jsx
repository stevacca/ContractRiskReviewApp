import { useState, useRef } from 'react'
import { uploadFile, deleteFile } from '../api.js'

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function formatDate(iso) {
  return new Date(iso).toLocaleDateString('it-IT', {
    day: '2-digit', month: 'short', year: 'numeric',
  })
}

function FileIcon({ ext }) {
  return (
    <span className={`file-icon file-icon--${ext.replace('.', '')}`}>
      {ext === '.xlsx' ? '📊' : '📄'}
    </span>
  )
}

export default function FileManager({ files, selectedFileId, onSelect, onFilesChange }) {
  const [isDragging, setIsDragging] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadError, setUploadError] = useState(null)
  const [deletingId, setDeletingId] = useState(null)
  const inputRef = useRef(null)

  const handleUpload = async (file) => {
    setIsUploading(true)
    setUploadError(null)
    try {
      await uploadFile(file)
      onFilesChange()
    } catch (err) {
      setUploadError(err.message)
    } finally {
      setIsUploading(false)
    }
  }

  const handleFileInput = (e) => {
    const file = e.target.files?.[0]
    if (file) handleUpload(file)
    e.target.value = ''
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files?.[0]
    if (file) handleUpload(file)
  }

  const handleDelete = async (e, fileId) => {
    e.stopPropagation()
    setDeletingId(fileId)
    try {
      await deleteFile(fileId)
      onFilesChange()
      if (fileId === selectedFileId) onSelect(null)
    } catch (err) {
      console.error(err)
    } finally {
      setDeletingId(null)
    }
  }

  return (
    <div className="file-manager">
      <div className="panel-title">
        <span>📁</span> Documenti
      </div>

      {/* Drop zone */}
      <div
        className={`drop-zone ${isDragging ? 'drop-zone--active' : ''} ${isUploading ? 'drop-zone--loading' : ''}`}
        onClick={() => !isUploading && inputRef.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setIsDragging(true) }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".xlsx,.docx"
          style={{ display: 'none' }}
          onChange={handleFileInput}
        />
        {isUploading ? (
          <span className="loading-spinner">Caricamento...</span>
        ) : (
          <>
            <div className="drop-zone-icon">⬆️</div>
            <div className="drop-zone-text">
              Trascina qui o <span className="link">clicca</span>
            </div>
            <div className="drop-zone-hint">.xlsx · .docx</div>
          </>
        )}
      </div>

      {uploadError && (
        <div className="upload-error">{uploadError}</div>
      )}

      {/* File list */}
      <div className="file-list">
        {files.length === 0 ? (
          <div className="file-list-empty">Nessun documento caricato</div>
        ) : (
          files.map(file => (
            <div
              key={file.file_id}
              className={`file-item ${selectedFileId === file.file_id ? 'file-item--selected' : ''}`}
              onClick={() => onSelect(file.file_id)}
            >
              <FileIcon ext={file.extension} />
              <div className="file-item-info">
                <div className="file-item-name" title={file.original_name}>
                  {file.original_name}
                </div>
                <div className="file-item-meta">
                  {formatSize(file.size)} · {formatDate(file.uploaded_at)}
                </div>
              </div>
              <button
                className="file-item-delete"
                onClick={(e) => handleDelete(e, file.file_id)}
                disabled={deletingId === file.file_id}
                title="Elimina"
              >
                {deletingId === file.file_id ? '...' : '✕'}
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
