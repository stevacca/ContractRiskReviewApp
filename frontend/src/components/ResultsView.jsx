import { useState } from 'react'
import ContractReviewResult from '../results/ContractReviewResult.jsx'
import RiskAnalysisResult from '../results/RiskAnalysisResult.jsx'
import ExecutiveSummaryResult from '../results/ExecutiveSummaryResult.jsx'
import ObligationsResult from '../results/ObligationsResult.jsx'
import TerminationResult from '../results/TerminationResult.jsx'
import GdprComplianceResult from '../results/GdprComplianceResult.jsx'

const RESULT_COMPONENTS = {
  contract_review: ContractReviewResult,
  risk_analysis: RiskAnalysisResult,
  executive_summary: ExecutiveSummaryResult,
  obligations_extraction: ObligationsResult,
  termination_clauses: TerminationResult,
  gdpr_compliance: GdprComplianceResult,
}

export default function ResultsView({ result }) {
  const [view, setView] = useState('structured')

  const SkillComponent = RESULT_COMPONENTS[result.skill_id]

  return (
    <div className="results-view">
      {/* Results header */}
      <div className="results-header">
        <div className="results-meta">
          <span className="results-title">{result.skill_name}</span>
          <span className="results-file">📄 {result.filename}</span>
          <span className="results-model">🤖 {result.model_name}</span>
          <span className="results-tokens">
            🔢 {result.usage.input_tokens.toLocaleString()} → {result.usage.output_tokens.toLocaleString()} token
          </span>
        </div>

        <div className="view-toggle">
          <button
            className={`view-toggle-btn ${view === 'structured' ? 'view-toggle-btn--active' : ''}`}
            onClick={() => setView('structured')}
          >
            ✦ Strutturato
          </button>
          <button
            className={`view-toggle-btn ${view === 'json' ? 'view-toggle-btn--active' : ''}`}
            onClick={() => setView('json')}
          >
            {'{ }'} JSON
          </button>
        </div>
      </div>

      {/* Results content */}
      <div className="results-content">
        {view === 'json' ? (
          <pre className="json-view">
            {JSON.stringify(result.analysis, null, 2)}
          </pre>
        ) : (
          SkillComponent
            ? <SkillComponent data={result.analysis} />
            : <pre className="json-view">{JSON.stringify(result.analysis, null, 2)}</pre>
        )}
      </div>
    </div>
  )
}
