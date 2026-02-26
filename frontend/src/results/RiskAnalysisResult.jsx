function SeverityBadge({ level }) {
  const cls = { Alto: 'badge--red', Medio: 'badge--yellow', Basso: 'badge--green' }[level] || 'badge--gray'
  return <span className={`badge ${cls}`}>{level}</span>
}

function ProbabilityBadge({ level }) {
  const cls = { Alta: 'badge--red', Media: 'badge--yellow', Bassa: 'badge--green' }[level] || 'badge--gray'
  return <span className={`badge ${cls}`}>{level}</span>
}

export default function RiskAnalysisResult({ data }) {
  return (
    <div className="result-body">

      {/* Top Priorità */}
      <section className="result-section">
        <h3 className="result-section-title result-section-title--red">Top priorità di intervento</h3>
        <div className="priority-list">
          {data.top_priorities.map((p, i) => (
            <div key={i} className="priority-item">
              <span className="priority-number">{i + 1}</span>
              <span>{p}</span>
            </div>
          ))}
        </div>
      </section>

      {/* Rischi */}
      <section className="result-section">
        <h3 className="result-section-title">Rischi identificati ({data.risks.length})</h3>
        <div className="risk-cards">
          {data.risks.map((risk, i) => (
            <div key={i} className={`risk-card risk-card--${risk.severity.toLowerCase()}`}>
              <div className="risk-card-header">
                <span className="risk-number">#{i + 1}</span>
                <div className="risk-badges">
                  <span className="risk-badge-label">Gravità</span>
                  <SeverityBadge level={risk.severity} />
                  <span className="risk-badge-label">Probabilità</span>
                  <ProbabilityBadge level={risk.probability} />
                </div>
              </div>
              <p className="risk-description">{risk.description}</p>
              {risk.clause_reference && (
                <div className="risk-clause">
                  <span className="clause-ref">{risk.clause_reference}</span>
                </div>
              )}
              <div className="risk-details">
                <div className="risk-detail-item">
                  <span className="risk-detail-label">Impatto potenziale</span>
                  <span>{risk.potential_impact}</span>
                </div>
                <div className="risk-detail-item">
                  <span className="risk-detail-label risk-detail-label--green">Raccomandazione</span>
                  <span>{risk.recommendation}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

    </div>
  )
}
