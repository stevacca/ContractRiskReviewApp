"""
Pydantic output models for structured legal analysis.

One model per skill — each maps exactly to the fields that Claude must populate.
Used with client.messages.parse(output_format=<Model>) for guaranteed JSON output.

Design note on defaults
-----------------------
All `list[...]` fields carry `default_factory=list` so that a smaller / local
model (e.g. Ollama) that accidentally omits a field does not cause a Pydantic
ValidationError.  The analysis result is still returned with the data the model
DID produce, and the UI simply renders an empty section for the missing list.
Required `str` fields are left without defaults: a missing string is a more
severe failure that is worth surfacing to the user.
"""

from typing import Literal
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Shared primitives
# ---------------------------------------------------------------------------

class Party(BaseModel):
    name: str = Field(description="Nome della parte contrattuale")
    role: str = Field(description="Ruolo nel contratto (es. Appaltatore, Subappaltatore, Cliente Finale)")


# ---------------------------------------------------------------------------
# contract_review
# ---------------------------------------------------------------------------

class MainObligation(BaseModel):
    party: str = Field(description="Nome della parte obbligata")
    description: str = Field(description="Descrizione dell'obbligo contrattuale")


class CriticalClause(BaseModel):
    clause_reference: list[str] = Field(default_factory=list, description="Riferimenti alle clausole (es. ['Art. 5.2', 'Art. 12 – Penali'])")
    description: str = Field(description="Perché questa clausola è critica e quale rischio presenta")
    risk_level: Literal["Alto", "Medio", "Basso"] = Field(description="Livello di rischio della clausola")


class ContractReviewOutput(BaseModel):
    parties: list[Party] = Field(default_factory=list, description="Parti contraenti con nome e ruolo")
    subject: str = Field(description="Oggetto del contratto in 2-4 frasi")
    duration_and_deadlines: str = Field(description="Durata, date di decorrenza e scadenze rilevanti")
    main_obligations: list[MainObligation] = Field(default_factory=list, description="Obbligazioni principali di ciascuna parte")
    critical_clauses: list[CriticalClause] = Field(default_factory=list, description="Clausole che meritano attenzione con riferimento e livello di rischio")
    strengths: list[str] = Field(default_factory=list, description="Aspetti ben definiti e protettivi del contratto")
    weaknesses: list[str] = Field(default_factory=list, description="Lacune, ambiguità o squilibri che potrebbero generare controversie")
    overall_assessment: str = Field(description="Giudizio sintetico finale sul contratto (3-5 frasi)")


# ---------------------------------------------------------------------------
# risk_analysis
# ---------------------------------------------------------------------------

class Risk(BaseModel):
    description: str = Field(description="In cosa consiste il rischio")
    clause_reference: list[str] = Field(default_factory=list, description="Riferimenti alle clausole o articoli (es. ['Art. 3', 'Art. 7.1'])")
    severity: Literal["Alto", "Medio", "Basso"] = Field(description="Livello di gravità del rischio")
    probability: Literal["Alta", "Media", "Bassa"] = Field(description="Probabilità che il rischio si materializzi")
    potential_impact: str = Field(description="Conseguenze economiche, operative o legali")
    recommendation: str = Field(description="Azione consigliata per mitigare o eliminare il rischio")


class RiskAnalysisOutput(BaseModel):
    risks: list[Risk] = Field(default_factory=list, description="Elenco completo dei rischi identificati, ordinati per gravità decrescente")
    top_priorities: list[str] = Field(default_factory=list, description="Le 3 priorità di intervento più urgenti, in ordine di priorità")


# ---------------------------------------------------------------------------
# executive_summary
# ---------------------------------------------------------------------------

class RecommendedAction(BaseModel):
    priority: Literal["Alta", "Media", "Bassa"] = Field(description="Priorità dell'azione")
    action: str = Field(description="Azione raccomandata in termini pratici e non tecnici")


class ExecutiveSummaryOutput(BaseModel):
    brief: str = Field(description="2-3 frasi che descrivono il documento per un dirigente non giurista")
    key_points: list[str] = Field(default_factory=list, description="Esattamente 5 punti chiave con le informazioni più importanti per il business")
    main_risks: list[str] = Field(default_factory=list, description="I 2-3 rischi più rilevanti in linguaggio non tecnico")
    recommended_actions: list[RecommendedAction] = Field(default_factory=list, description="Azioni raccomandate con priorità, ordinate dalla più urgente")


# ---------------------------------------------------------------------------
# obligations_extraction
# ---------------------------------------------------------------------------

class ObligationItem(BaseModel):
    party: str = Field(description="Nome della parte obbligata")
    obligation: str = Field(description="Descrizione dell'obbligo (cosa deve fare o non fare)")
    deadline_or_terms: str | None = Field(default=None, description="Scadenza o frequenza dell'adempimento (es. 'entro 20 giorni', 'mensilmente')")
    conditions: str | None = Field(default=None, description="Condizioni sospensive o risolutive legate all'obbligo")
    non_compliance_consequences: str | None = Field(default=None, description="Penali, risarcimenti o altre conseguenze dell'inadempimento")
    is_critical: bool = Field(default=False, description="True se l'inadempimento ha conseguenze particolarmente severe")
    clause_reference: list[str] = Field(default_factory=list, description="Riferimenti alle clausole di origine (es. ['Art. 4.1', 'Art. 9'])")


class ObligationsOutput(BaseModel):
    obligations: list[ObligationItem] = Field(
        default_factory=list,
        description="Elenco completo di tutte le obbligazioni, raggruppate per parte (prima le obbligazioni di ogni parte, poi quelle comuni)"
    )
    common_obligations: list[str] = Field(default_factory=list, description="Obbligazioni reciproche o comuni a tutte le parti")


# ---------------------------------------------------------------------------
# termination_clauses
# ---------------------------------------------------------------------------

class WithdrawalInfo(BaseModel):
    who_can_withdraw: str = Field(description="Quale parte (o entrambe) può esercitare il recesso")
    conditions: str = Field(description="Condizioni o presupposti per il recesso")
    notice_period: str | None = Field(default=None, description="Preavviso richiesto (es. '30 giorni')")
    costs_or_penalties: str | None = Field(default=None, description="Costi, indennità o penali in caso di recesso")


class TerminationOutput(BaseModel):
    termination_causes: list[str] = Field(default_factory=list, description="Cause di risoluzione previste dal contratto (inadempimento, impossibilità, ecc.)")
    unilateral_withdrawal: WithdrawalInfo | None = Field(default=None, description="Dettagli sul recesso unilaterale, se previsto")
    express_termination_clauses: list[str] = Field(default_factory=list, description="Clausole risolutive espresse: condizioni che determinano automaticamente la risoluzione")
    penalties_and_indemnities: str | None = Field(default=None, description="Importi, metodi di calcolo e cap delle penali o indennizzi")
    termination_effects: list[str] = Field(default_factory=list, description="Effetti post-risoluzione: dati, PI, obblighi residui, riservatezza, ecc.")
    jurisdiction_and_applicable_law: str | None = Field(default=None, description="Foro competente e legge applicabile")
    alternative_dispute_resolution: str | None = Field(default=None, description="Clausole di mediazione, arbitrato o ADR")
    balance_assessment: str = Field(description="Valutazione dell'equilibrio tra le parti nelle clausole di exit; eventuali squilibri")


# ---------------------------------------------------------------------------
# gdpr_compliance
# ---------------------------------------------------------------------------

ComplianceStatus = Literal["Conforme", "Parzialmente conforme", "Non conforme", "Non applicabile"]


class ComplianceCheckItem(BaseModel):
    area: str = Field(description="Area di verifica GDPR (es. 'Base giuridica del trattamento')")
    status: ComplianceStatus = Field(description="Stato di conformità")
    notes: str = Field(description="Motivazione del giudizio e indicazioni specifiche sulle clausole rilevanti")


class GdprComplianceOutput(BaseModel):
    compliance_checks: list[ComplianceCheckItem] = Field(
        default_factory=list,
        description=(
            "Verifica per ciascuna delle 8 aree: base giuridica, finalità, categorie di dati, "
            "periodo di conservazione, diritti degli interessati, trasferimenti internazionali, "
            "responsabili del trattamento, misure di sicurezza"
        )
    )
    corrective_actions: list[str] = Field(default_factory=list, description="Azioni correttive prioritarie, ordinate per urgenza")
    overall_summary: str = Field(description="Giudizio complessivo sulla conformità privacy del documento (3-4 frasi)")
