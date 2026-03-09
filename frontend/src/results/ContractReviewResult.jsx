function RiskBadge({ level }) {
  const cls = { Alto: 'badge--red', Medio: 'badge--yellow', Basso: 'badge--green' }[level] || 'badge--gray'
  return <span className={`badge ${cls}`}>{level}</span>
}

export default function ContractReviewResult({ data }) {
  return (
    <div className="result-body">

      {/* Parti */}
      <section className="result-section">
        <h3 className="result-section-title">Parti contraenti</h3>
        <div className="table-wrapper">
          <table className="result-table">
            <thead>
              <tr><th>Nome</th><th>Ruolo</th></tr>
            </thead>
            <tbody>
              {data.parties.map((p, i) => (
                <tr key={i}>
                  <td className="font-medium">{p.name}</td>
                  <td className="text-muted">{p.role}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Oggetto e Durata */}
      <div className="result-grid-2">
        <section className="result-section">
          <h3 className="result-section-title">Oggetto del contratto</h3>
          <p className="result-text">{data.subject}</p>
        </section>
        <section className="result-section">
          <h3 className="result-section-title">Durata e scadenze</h3>
          <p className="result-text">{data.duration_and_deadlines}</p>
        </section>
      </div>

      {/* Obbligazioni principali */}
      <section className="result-section">
        <h3 className="result-section-title">Obbligazioni principali</h3>
        <div className="obligations-list">
          {data.main_obligations.map((o, i) => (
            <div key={i} className="obligation-item">
              <span className="obligation-party">{o.party}</span>
              <span className="obligation-desc">{o.description}</span>
            </div>
          ))}
        </div>
      </section>

      {/* Clausole critiche */}
      <section className="result-section">
        <h3 className="result-section-title">Clausole critiche</h3>
        <div className="critical-clauses">
          {data.critical_clauses.map((c, i) => (
            <div key={i} className="critical-clause-item">
              <div className="critical-clause-header">
                {(c.clause_reference ?? []).map((ref, j) => (
                  <span key={j} className="clause-ref">{ref}</span>
                ))}
                <RiskBadge level={c.risk_level} />
              </div>
              <p className="critical-clause-desc">{c.description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Punti di forza / debolezze */}
      <div className="result-grid-2">
        <section className="result-section">
          <h3 className="result-section-title result-section-title--green">Punti di forza</h3>
          <ul className="check-list check-list--green">
            {data.strengths.map((s, i) => (
              <li key={i}><span className="check-icon">✓</span>{s}</li>
            ))}
          </ul>
        </section>
        <section className="result-section">
          <h3 className="result-section-title result-section-title--red">Debolezze</h3>
          <ul className="check-list check-list--red">
            {data.weaknesses.map((w, i) => (
              <li key={i}><span className="check-icon">✗</span>{w}</li>
            ))}
          </ul>
        </section>
      </div>

      {/* Valutazione complessiva */}
      <section className="result-section">
        <h3 className="result-section-title">Valutazione complessiva</h3>
        <div className="assessment-box">{data.overall_assessment}</div>
      </section>

    </div>
  )
}
