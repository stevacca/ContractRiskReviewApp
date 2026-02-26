import { useState, useEffect, useCallback } from 'react'
import {
  getModels, getSkills, listFiles,
  analyzeStoredFile,
  getFileAnalysesMeta, getFileAnalysis,
} from './api.js'
import FileManager from './components/FileManager.jsx'
import AnalysisPanel from './components/AnalysisPanel.jsx'
import ResultsView from './components/ResultsView.jsx'

const DEFAULT_MODEL = 'claude-haiku-4-5'

export default function App() {
  const [skills, setSkills] = useState([])
  const [models, setModels] = useState([])
  const [files, setFiles] = useState([])

  const [selectedFileId, setSelectedFileId] = useState(null)
  const [selectedSkillId, setSelectedSkillId] = useState(null)
  const [selectedModelId, setSelectedModelId] = useState(DEFAULT_MODEL)

  // Map of skillId → { skill_id, skill_name, model_id, model_name, analyzed_at }
  // Represents which skills have been analyzed for the currently selected file.
  const [availableAnalyses, setAvailableAnalyses] = useState({})

  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [isLoadingSaved, setIsLoadingSaved] = useState(false)
  const [analysisResult, setAnalysisResult] = useState(null)
  const [analysisError, setAnalysisError] = useState(null)

  // ── Load static data on mount ──────────────────────────────────────────
  useEffect(() => {
    getSkills().then(data => setSkills(data.skills)).catch(console.error)
    getModels().then(data => setModels(data.models)).catch(console.error)
  }, [])

  const refreshFiles = useCallback(() => {
    listFiles().then(data => setFiles(data.files)).catch(console.error)
  }, [])

  useEffect(() => { refreshFiles() }, [refreshFiles])

  // ── Load analyses metadata when the selected file changes ─────────────
  const loadAnalysesMeta = useCallback(async (fileId) => {
    if (!fileId) { setAvailableAnalyses({}); return }
    try {
      const data = await getFileAnalysesMeta(fileId)
      // Convert array → map keyed by skill_id for O(1) lookup
      const map = {}
      for (const a of data.analyses) map[a.skill_id] = a
      setAvailableAnalyses(map)
      return map
    } catch {
      setAvailableAnalyses({})
      return {}
    }
  }, [])

  // ── Auto-show saved result when skill is selected (if one exists) ──────
  const loadSavedAnalysis = useCallback(async (fileId, skillId) => {
    if (!fileId || !skillId) return
    setIsLoadingSaved(true)
    setAnalysisResult(null)
    setAnalysisError(null)
    try {
      const result = await getFileAnalysis(fileId, skillId)
      setAnalysisResult(result)
    } catch {
      // 404 = not analyzed yet — silently ignore, show nothing
      setAnalysisResult(null)
    } finally {
      setIsLoadingSaved(false)
    }
  }, [])

  // ── File selection ─────────────────────────────────────────────────────
  const handleSelectFile = useCallback(async (fileId) => {
    setSelectedFileId(fileId)
    setAnalysisResult(null)
    setAnalysisError(null)

    if (!fileId) { setAvailableAnalyses({}); return }

    const map = await loadAnalysesMeta(fileId)

    // If a skill is already selected and has a saved result for this new file, auto-show it
    if (selectedSkillId && map?.[selectedSkillId]) {
      await loadSavedAnalysis(fileId, selectedSkillId)
    }
  }, [selectedSkillId, loadAnalysesMeta, loadSavedAnalysis])

  // ── Skill selection ────────────────────────────────────────────────────
  const handleSelectSkill = useCallback(async (skillId) => {
    setSelectedSkillId(skillId)
    setAnalysisError(null)

    if (selectedFileId && availableAnalyses[skillId]) {
      // There's a saved result for this skill → load it automatically
      await loadSavedAnalysis(selectedFileId, skillId)
    } else {
      // No saved result → clear any previous result
      setAnalysisResult(null)
    }
  }, [selectedFileId, availableAnalyses, loadSavedAnalysis])

  // ── Run (or re-run) analysis ───────────────────────────────────────────
  const handleAnalyze = async () => {
    if (!selectedFileId || !selectedSkillId) return

    setIsAnalyzing(true)
    setAnalysisResult(null)
    setAnalysisError(null)

    try {
      const result = await analyzeStoredFile(selectedFileId, selectedSkillId, selectedModelId)
      setAnalysisResult(result)

      // Update the metadata map so the badge appears immediately
      setAvailableAnalyses(prev => ({
        ...prev,
        [selectedSkillId]: {
          skill_id: result.skill_id,
          skill_name: result.skill_name,
          model_id: result.model_id,
          model_name: result.model_name,
          analyzed_at: result.analyzed_at,
        },
      }))
    } catch (err) {
      setAnalysisError(err.message)
    } finally {
      setIsAnalyzing(false)
    }
  }

  const selectedFile = files.find(f => f.file_id === selectedFileId) || null
  const currentSkillHasSavedResult = !!(selectedSkillId && availableAnalyses[selectedSkillId])

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-brand">
          <span className="header-icon">⚖️</span>
          <div>
            <h1>Legal Document Analyzer</h1>
            <p>Analisi legale di contratti con Claude AI</p>
          </div>
        </div>
      </header>

      <div className="app-layout">
        <aside className="sidebar">
          <FileManager
            files={files}
            selectedFileId={selectedFileId}
            onSelect={handleSelectFile}
            onFilesChange={refreshFiles}
            availableAnalysesCount={Object.keys(availableAnalyses).length}
          />
        </aside>

        <main className="main-content">
          <AnalysisPanel
            selectedFile={selectedFile}
            skills={skills}
            models={models}
            selectedSkillId={selectedSkillId}
            onSkillChange={handleSelectSkill}
            selectedModelId={selectedModelId}
            onModelChange={setSelectedModelId}
            isAnalyzing={isAnalyzing}
            isLoadingSaved={isLoadingSaved}
            availableAnalyses={availableAnalyses}
            hasSavedResult={currentSkillHasSavedResult}
            onAnalyze={handleAnalyze}
          />

          {analysisError && (
            <div className="error-banner">
              <span className="error-icon">⚠️</span>
              <span>{analysisError}</span>
            </div>
          )}

          {isLoadingSaved && !analysisResult && (
            <div className="loading-saved-banner">
              <span className="btn-spinner" />
              Caricamento analisi salvata...
            </div>
          )}

          {analysisResult && (
            <ResultsView result={analysisResult} />
          )}
        </main>
      </div>
    </div>
  )
}
