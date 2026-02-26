function InfoRow({ label, value }) {
  if (!value) return null
  return (
    <div className="info-row">
      <span className="info-label">{label}</span>
      <span className="info-value">{value}</span>
    </div>
  )
}

export default function TerminationResult({ data }) {
  return (
    <div className="result-body">

      {/* Cause di risoluzione */}
      <section className="result-section">
        <h3 className="result-section-title">Cause di risoluzione</h3>
        <ul className="check-list check-list--red">
          {data.termination_causes.map((c, i) => (
            <li key={i}><span className="check-icon">✗</span>{c}</li>
          ))}
        </ul>
      </section>

      {/* Clausole risolutive espresse */}
      {data.express_termination_clauses.length > 0 && (
        <section className="result-section">
          <h3 className="result-section-title">Clausole risolutive espresse</h3>
          <ul className="check-list check-list--yellow">
            {data.express_termination_clauses.map((c, i) => (
              <li key={i}><span className="check-icon">⚡</span>{c}</li>
            ))}
          </ul>
        </section>
      )}

      {/* Recesso unilaterale */}
      {data.unilateral_withdrawal && (
        <section className="result-section">
          <h3 className="result-section-title">Recesso unilaterale</h3>
          <div className="info-card">
            <InfoRow label="Chi può recedere" value={data.unilateral_withdrawal.who_can_withdraw} />
            <InfoRow label="Condizioni" value={data.unilateral_withdrawal.conditions} />
            <InfoRow label="Preavviso" value={data.unilateral_withdrawal.notice_period} />
            <InfoRow label="Costi / Penali" value={data.unilateral_withdrawal.costs_or_penalties} />
          </div>
        </section>
      )}

      {/* Effetti post-risoluzione */}
      {data.termination_effects.length > 0 && (
        <section className="result-section">
          <h3 className="result-section-title">Effetti post-risoluzione</h3>
          <ul className="check-list check-list--blue">
            {data.termination_effects.map((e, i) => (
              <li key={i}><span className="check-icon">→</span>{e}</li>
            ))}
          </ul>
        </section>
      )}

      {/* Penali e giurisdizione */}
      <div className="result-grid-2">
        {data.penalties_and_indemnities && (
          <section className="result-section">
            <h3 className="result-section-title">Penali e indennizzi</h3>
            <p className="result-text">{data.penalties_and_indemnities}</p>
          </section>
        )}
        <section className="result-section">
          {data.jurisdiction_and_applicable_law && (
            <>
              <h3 className="result-section-title">Foro competente e legge applicabile</h3>
              <p className="result-text">{data.jurisdiction_and_applicable_law}</p>
            </>
          )}
          {data.alternative_dispute_resolution && (
            <>
              <h3 className="result-section-title" style={{ marginTop: '1rem' }}>ADR / Arbitrato</h3>
              <p className="result-text">{data.alternative_dispute_resolution}</p>
            </>
          )}
        </section>
      </div>

      {/* Valutazione equilibrio */}
      <section className="result-section">
        <h3 className="result-section-title">Valutazione equilibrio tra le parti</h3>
        <div className="assessment-box">{data.balance_assessment}</div>
      </section>

    </div>
  )
}
