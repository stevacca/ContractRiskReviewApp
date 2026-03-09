function formatDate(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('it-IT', {
    day: '2-digit', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

const SKILL_ICONS = {
  contract_review: '📋',
  risk_analysis: '⚠️',
  executive_summary: '📊',
  obligations_extraction: '✅',
  termination_clauses: '🔚',
  gdpr_compliance: '🔒',
}

// Provider display config
const PROVIDER_CONFIG = {
  anthropic: {
    label: 'Anthropic',
    icon: '🟠',
    cls: 'provider-group--anthropic',
    hint: null,
  },
  ollama: {
    label: 'Ollama — locale',
    icon: '🦙',
    cls: 'provider-group--ollama',
    hint: 'Richiede Ollama in esecuzione localmente (ollama serve)',
  },
  openai: {
    label: 'OpenAI',
    icon: '⚫',
    cls: 'provider-group--openai',
    hint: 'Richiede OPENAI_API_KEY nel file .env',
  },
  groq: {
    label: 'Groq',
    icon: '⚡',
    cls: 'provider-group--groq',
    hint: 'Richiede GROQ_API_KEY nel file .env',
  },
}

const MODEL_BADGES = {
  'claude-opus-4-6':   { label: 'Opus',   color: 'badge--purple' },
  'claude-sonnet-4-6': { label: 'Sonnet', color: 'badge--blue'   },
  'claude-haiku-4-5':  { label: 'Haiku',  color: 'badge--green'  },
}

/** Group a flat models array into { [provider]: models[] } preserving insertion order. */
function groupByProvider(models) {
  const groups = {}
  for (const m of models) {
    if (!groups[m.provider]) groups[m.provider] = []
    groups[m.provider].push(m)
  }
  return groups
}

export default function AnalysisPanel({
  selectedFile,
  skills,
  models,
  selectedSkillId,
  onSkillChange,
  selectedModelId,
  onModelChange,
  isAnalyzing,
  isLoadingSaved,
  availableAnalyses,
  hasSavedResult,
  onAnalyze,
}) {
  const canAnalyze = selectedFile && selectedSkillId && !isAnalyzing && !isLoadingSaved
  const analyzedCount = Object.keys(availableAnalyses).length
  const modelGroups = groupByProvider(models)

  return (
    <div className="analysis-panel">

      {/* ── Selected file ── */}
      <div className="panel-section">
        <div className="panel-title"><span>📄</span> Documento selezionato</div>
        {selectedFile ? (
          <div className="selected-file-card">
            <span className="selected-file-icon">
              {selectedFile.extension === '.xlsx' ? '📊' : '📄'}
            </span>
            <div className="selected-file-info">
              <div className="selected-file-name">{selectedFile.original_name}</div>
              <div className="selected-file-meta">
                {(selectedFile.size / 1024).toFixed(1)} KB ·{' '}
                {selectedFile.extension.replace('.', '').toUpperCase()}
                {analyzedCount > 0 && (
                  <span className="analyzed-badge">
                    ✓ {analyzedCount} analisi salvat{analyzedCount === 1 ? 'a' : 'e'}
                  </span>
                )}
              </div>
            </div>
          </div>
        ) : (
          <div className="placeholder-hint">Seleziona un documento dalla colonna sinistra</div>
        )}
      </div>

      {/* ── Skill selection ── */}
      <div className="panel-section">
        <div className="panel-title"><span>🔍</span> Tipo di analisi</div>
        <div className="skills-grid">
          {skills.map(skill => {
            const saved = availableAnalyses[skill.id]
            const isSelected = selectedSkillId === skill.id
            return (
              <button
                key={skill.id}
                className={`skill-card ${isSelected ? 'skill-card--selected' : ''} ${saved ? 'skill-card--done' : ''}`}
                onClick={() => onSkillChange(skill.id)}
              >
                <div className="skill-card-top">
                  <span className="skill-card-icon">{SKILL_ICONS[skill.id] || '📋'}</span>
                  {saved && (
                    <span
                      className="skill-done-badge"
                      title={`Analizzato il ${formatDate(saved.analyzed_at)} con ${saved.model_name}`}
                    >✓</span>
                  )}
                </div>
                <div className="skill-card-name">{skill.name}</div>
                <div className="skill-card-desc">{skill.description}</div>
                {saved && <div className="skill-card-date">{formatDate(saved.analyzed_at)}</div>}
              </button>
            )
          })}
        </div>
      </div>

      {/* ── Model + run ── */}
      <div className="panel-bottom">
        <div className="model-select-group">
          <label className="model-label">Modello</label>

          <div className="provider-groups">
            {Object.entries(modelGroups).map(([provider, providerModels]) => {
              const cfg = PROVIDER_CONFIG[provider] || { label: provider, icon: '🤖', cls: '', hint: null }
              return (
                <div key={provider} className={`provider-group ${cfg.cls}`}>
                  <div className="provider-group-label">
                    <span>{cfg.icon}</span>
                    <span>{cfg.label}</span>
                    {cfg.hint && (
                      <span className="provider-hint" title={cfg.hint}>ℹ</span>
                    )}
                  </div>
                  <div className="model-options">
                    {providerModels.map(model => {
                      const badge = MODEL_BADGES[model.id]
                      return (
                        <button
                          key={model.id}
                          className={`model-btn ${selectedModelId === model.id ? 'model-btn--selected' : ''}`}
                          onClick={() => onModelChange(model.id)}
                          title={model.description}
                        >
                          {badge
                            ? <span className={`badge ${badge.color}`}>{badge.label}</span>
                            : <span className="model-btn-dot" />
                          }
                          <span className="model-btn-name">{model.name}</span>
                          {model.supports_thinking && (
                            <span className="thinking-badge" title="Supporta il ragionamento adattivo">🧠</span>
                          )}
                        </button>
                      )
                    })}
                  </div>
                </div>
              )
            })}
          </div>
        </div>

        <button
          className={`analyze-btn ${isAnalyzing ? 'analyze-btn--loading' : ''} ${hasSavedResult && !isAnalyzing ? 'analyze-btn--rerun' : ''}`}
          onClick={onAnalyze}
          disabled={!canAnalyze}
          title={hasSavedResult ? 'Esegui di nuovo questa analisi sovrascrivendo quella salvata' : ''}
        >
          {isAnalyzing ? (
            <><span className="btn-spinner" /> Analisi in corso...</>
          ) : hasSavedResult ? (
            <><span>🔄</span> Riesegui analisi</>
          ) : (
            <><span>⚡</span> Avvia analisi</>
          )}
        </button>
      </div>
    </div>
  )
}
