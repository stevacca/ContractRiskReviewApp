const STATUS_CONFIG = {
  'Conforme': { cls: 'status--green', icon: '✓', badge: 'badge--green' },
  'Parzialmente conforme': { cls: 'status--yellow', icon: '◑', badge: 'badge--yellow' },
  'Non conforme': { cls: 'status--red', icon: '✗', badge: 'badge--red' },
  'Non applicabile': { cls: 'status--gray', icon: '—', badge: 'badge--gray' },
}

function ComplianceItem({ check }) {
  const config = STATUS_CONFIG[check.status] || STATUS_CONFIG['Non applicabile']
  return (
    <div className={`compliance-item ${config.cls}`}>
      <div className="compliance-item-header">
        <span className={`compliance-status-icon`}>{config.icon}</span>
        <span className="compliance-area">{check.area}</span>
        <span className={`badge ${config.badge}`}>{check.status}</span>
      </div>
      <p className="compliance-notes">{check.notes}</p>
    </div>
  )
}

function complianceSummary(checks) {
  const counts = { conforme: 0, parziale: 0, non_conforme: 0, na: 0 }
  for (const c of checks) {
    if (c.status === 'Conforme') counts.conforme++
    else if (c.status === 'Parzialmente conforme') counts.parziale++
    else if (c.status === 'Non conforme') counts.non_conforme++
    else counts.na++
  }
  return counts
}

export default function GdprComplianceResult({ data }) {
  const counts = complianceSummary(data.compliance_checks)

  return (
    <div className="result-body">

      {/* Scorecard */}
      <section className="result-section">
        <div className="gdpr-scorecard">
          <div className="gdpr-score-item gdpr-score-item--green">
            <span className="gdpr-score-number">{counts.conforme}</span>
            <span className="gdpr-score-label">Conforme</span>
          </div>
          <div className="gdpr-score-item gdpr-score-item--yellow">
            <span className="gdpr-score-number">{counts.parziale}</span>
            <span className="gdpr-score-label">Parziale</span>
          </div>
          <div className="gdpr-score-item gdpr-score-item--red">
            <span className="gdpr-score-number">{counts.non_conforme}</span>
            <span className="gdpr-score-label">Non conforme</span>
          </div>
          <div className="gdpr-score-item gdpr-score-item--gray">
            <span className="gdpr-score-number">{counts.na}</span>
            <span className="gdpr-score-label">N/A</span>
          </div>
        </div>
      </section>

      {/* Checklist */}
      <section className="result-section">
        <h3 className="result-section-title">Verifica aree GDPR</h3>
        <div className="compliance-list">
          {data.compliance_checks.map((check, i) => (
            <ComplianceItem key={i} check={check} />
          ))}
        </div>
      </section>

      {/* Azioni correttive */}
      {data.corrective_actions.length > 0 && (
        <section className="result-section">
          <h3 className="result-section-title result-section-title--red">Azioni correttive prioritarie</h3>
          <ol className="corrective-list">
            {data.corrective_actions.map((action, i) => (
              <li key={i}>
                <span className="corrective-number">{i + 1}</span>
                <span>{action}</span>
              </li>
            ))}
          </ol>
        </section>
      )}

      {/* Sommario */}
      <section className="result-section">
        <h3 className="result-section-title">Giudizio complessivo</h3>
        <div className="assessment-box">{data.overall_summary}</div>
      </section>

    </div>
  )
}
