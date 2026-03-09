const API_BASE = '/api'

async function handleResponse(res) {
  if (!res.ok) {
    // Read the body exactly once as text, then try to parse as JSON.
    // Calling res.json() + res.text() sequentially would throw
    // "body stream already read" if res.json() fails.
    const text = await res.text()
    let detail = text || `HTTP ${res.status}`
    try {
      const body = JSON.parse(text)
      detail = body.detail || text
    } catch { /* non-JSON body: use raw text as-is */ }
    throw new Error(detail)
  }
  return res.json()
}

export async function getModels() {
  return handleResponse(await fetch(`${API_BASE}/models`))
}

export async function getSkills() {
  return handleResponse(await fetch(`${API_BASE}/skills`))
}

export async function listFiles() {
  return handleResponse(await fetch(`${API_BASE}/files`))
}

export async function uploadFile(file) {
  const formData = new FormData()
  formData.append('file', file)
  return handleResponse(
    await fetch(`${API_BASE}/files/upload`, { method: 'POST', body: formData })
  )
}

export async function deleteFile(fileId) {
  return handleResponse(
    await fetch(`${API_BASE}/files/${fileId}`, { method: 'DELETE' })
  )
}

export async function analyzeStoredFile(fileId, skillId, modelId) {
  const formData = new FormData()
  formData.append('skill_id', skillId)
  formData.append('model_id', modelId)
  return handleResponse(
    await fetch(`${API_BASE}/files/${fileId}/analyze`, { method: 'POST', body: formData })
  )
}

/** Returns { file_id, analyses: [{ skill_id, skill_name, model_id, model_name, analyzed_at }] } */
export async function getFileAnalysesMeta(fileId) {
  return handleResponse(await fetch(`${API_BASE}/files/${fileId}/analyses`))
}

/** Returns the full saved analysis result for (fileId, skillId), or throws 404 */
export async function getFileAnalysis(fileId, skillId) {
  return handleResponse(await fetch(`${API_BASE}/files/${fileId}/analyses/${skillId}`))
}
