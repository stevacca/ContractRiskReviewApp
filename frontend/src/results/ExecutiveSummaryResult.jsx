function PriorityBadge({ level }) {
  const cls = { Alta: 'badge--red', Media: 'badge--yellow', Bassa: 'badge--green' }[level] || 'badge--gray'
  return <span className={`badge ${cls}`}>{level}</span>
}

export default function ExecutiveSummaryResult({ data }) {
  return (
    <div className="result-body">

      {/* Brief */}
      <section className="result-section">
        <div className="executive-brief">
          <div className="executive-brief-icon">📊</div>
          <p>{data.brief}</p>
        </div>
      </section>

      {/* Punti chiave */}
      <section className="result-section">
        <h3 className="result-section-title">Punti chiave</h3>
        <ol className="key-points-list">
          {data.key_points.map((point, i) => (
            <li key={i}>
              <span className="key-point-number">{i + 1}</span>
              <span>{point}</span>
            </li>
          ))}
        </ol>
      </section>

      {/* Rischi principali */}
      <section className="result-section">
        <h3 className="result-section-title result-section-title--red">Rischi principali</h3>
        <ul className="check-list check-list--red">
          {data.main_risks.map((risk, i) => (
            <li key={i}>
              <span className="check-icon">⚠</span>{risk}
            </li>
          ))}
        </ul>
      </section>

      {/* Azioni raccomandate */}
      <section className="result-section">
        <h3 className="result-section-title">Azioni raccomandate</h3>
        <div className="action-list">
          {data.recommended_actions.map((action, i) => (
            <div key={i} className="action-item">
              <PriorityBadge level={action.priority} />
              <span>{action.action}</span>
            </div>
          ))}
        </div>
      </section>

    </div>
  )
}
