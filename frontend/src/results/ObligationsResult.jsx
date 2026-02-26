function groupByParty(obligations) {
  const groups = {}
  for (const ob of obligations) {
    if (!groups[ob.party]) groups[ob.party] = []
    groups[ob.party].push(ob)
  }
  return groups
}

export default function ObligationsResult({ data }) {
  const groups = groupByParty(data.obligations)

  return (
    <div className="result-body">

      {/* Obbligazioni per parte */}
      {Object.entries(groups).map(([party, obligations]) => (
        <section key={party} className="result-section">
          <h3 className="result-section-title">
            <span className="party-tag">{party}</span>
            <span className="obligation-count">{obligations.length} obbligo{obligations.length !== 1 ? 'hi' : ''}</span>
          </h3>
          <div className="table-wrapper">
            <table className="result-table obligations-table">
              <thead>
                <tr>
                  <th>Obbligo</th>
                  <th>Scadenza</th>
                  <th>Conseguenze</th>
                  <th>Rif.</th>
                  <th>Critico</th>
                </tr>
              </thead>
              <tbody>
                {obligations.map((ob, i) => (
                  <tr key={i} className={ob.is_critical ? 'row--critical' : ''}>
                    <td>
                      <div>{ob.obligation}</div>
                      {ob.conditions && (
                        <div className="obligation-conditions">Se: {ob.conditions}</div>
                      )}
                    </td>
                    <td className="text-muted">{ob.deadline_or_terms || '—'}</td>
                    <td className="text-muted">{ob.non_compliance_consequences || '—'}</td>
                    <td className="text-muted clause-ref-small">{ob.clause_reference || '—'}</td>
                    <td className="text-center">
                      {ob.is_critical
                        ? <span className="badge badge--red">SI</span>
                        : <span className="badge badge--gray">no</span>
                      }
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ))}

      {/* Obbligazioni comuni */}
      {data.common_obligations.length > 0 && (
        <section className="result-section">
          <h3 className="result-section-title">Obbligazioni comuni / reciproche</h3>
          <ul className="check-list check-list--blue">
            {data.common_obligations.map((ob, i) => (
              <li key={i}><span className="check-icon">↔</span>{ob}</li>
            ))}
          </ul>
        </section>
      )}

    </div>
  )
}
