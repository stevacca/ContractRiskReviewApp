"""
Pydantic output models for structured legal analysis.

One model per skill — each maps exactly to the fields that Claude must populate.
Used with client.messages.parse(output_format=<Model>) for guaranteed JSON output.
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
    clause_reference: str = Field(description="Riferimento alla clausola (es. 'Art. 5.2' oppure 'Art. 12 – Penali')")
    description: str = Field(description="Perché questa clausola è critica e quale rischio presenta")
    risk_level: Literal["Alto", "Medio", "Basso"] = Field(description="Livello di rischio della clausola")


class ContractReviewOutput(BaseModel):
    parties: list[Party] = Field(description="Parti contraenti con nome e ruolo")
    subject: str = Field(description="Oggetto del contratto in 2-4 frasi")
    duration_and_deadlines: str = Field(description="Durata, date di decorrenza e scadenze rilevanti")
    main_obligations: list[MainObligation] = Field(description="Obbligazioni principali di ciascuna parte")
    critical_clauses: list[CriticalClause] = Field(description="Clausole che meritano attenzione con riferimento e livello di rischio")
    strengths: list[str] = Field(description="Aspetti ben definiti e protettivi del contratto")
    weaknesses: list[str] = Field(description="Lacune, ambiguità o squilibri che potrebbero generare controversie")
    overall_assessment: str = Field(description="Giudizio sintetico finale sul contratto (3-5 frasi)")


# ---------------------------------------------------------------------------
# risk_analysis
# ---------------------------------------------------------------------------

class Risk(BaseModel):
    description: str = Field(description="In cosa consiste il rischio")
    clause_reference: str | None = Field(default=None, description="Riferimento alla clausola o articolo (se applicabile)")
    severity: Literal["Alto", "Medio", "Basso"] = Field(description="Livello di gravità del rischio")
    probability: Literal["Alta", "Media", "Bassa"] = Field(description="Probabilità che il rischio si materializzi")
    potential_impact: str = Field(description="Conseguenze economiche, operative o legali")
    recommendation: str = Field(description="Azione consigliata per mitigare o eliminare il rischio")


class RiskAnalysisOutput(BaseModel):
    risks: list[Risk] = Field(description="Elenco completo dei rischi identificati, ordinati per gravità decrescente")
    top_priorities: list[str] = Field(description="Le 3 priorità di intervento più urgenti, in ordine di priorità")


# ---------------------------------------------------------------------------
# executive_summary
# ---------------------------------------------------------------------------

class RecommendedAction(BaseModel):
    priority: Literal["Alta", "Media", "Bassa"] = Field(description="Priorità dell'azione")
    action: str = Field(description="Azione raccomandata in termini pratici e non tecnici")


class ExecutiveSummaryOutput(BaseModel):
    brief: str = Field(description="2-3 frasi che descrivono il documento per un dirigente non giurista")
    key_points: list[str] = Field(description="Esattamente 5 punti chiave con le informazioni più importanti per il business")
    main_risks: list[str] = Field(description="I 2-3 rischi più rilevanti in linguaggio non tecnico")
    recommended_actions: list[RecommendedAction] = Field(description="Azioni raccomandate con priorità, ordinate dalla più urgente")


# ---------------------------------------------------------------------------
# obligations_extraction
# ---------------------------------------------------------------------------

class ObligationItem(BaseModel):
    party: str = Field(description="Nome della parte obbligata")
    obligation: str = Field(description="Descrizione dell'obbligo (cosa deve fare o non fare)")
    deadline_or_terms: str | None = Field(default=None, description="Scadenza o frequenza dell'adempimento (es. 'entro 20 giorni', 'mensilmente')")
    conditions: str | None = Field(default=None, description="Condizioni sospensive o risolutive legate all'obbligo")
    non_compliance_consequences: str | None = Field(default=None, description="Penali, risarcimenti o altre conseguenze dell'inadempimento")
    is_critical: bool = Field(description="True se l'inadempimento ha conseguenze particolarmente severe")
    clause_reference: str | None = Field(default=None, description="Riferimento alla clausola di origine")


class ObligationsOutput(BaseModel):
    obligations: list[ObligationItem] = Field(
        description="Elenco completo di tutte le obbligazioni, raggruppate per parte (prima le obbligazioni di ogni parte, poi quelle comuni)"
    )
    common_obligations: list[str] = Field(description="Obbligazioni reciproche o comuni a tutte le parti")


# ---------------------------------------------------------------------------
# termination_clauses
# ---------------------------------------------------------------------------

class WithdrawalInfo(BaseModel):
    who_can_withdraw: str = Field(description="Quale parte (o entrambe) può esercitare il recesso")
    conditions: str = Field(description="Condizioni o presupposti per il recesso")
    notice_period: str | None = Field(default=None, description="Preavviso richiesto (es. '30 giorni')")
    costs_or_penalties: str | None = Field(default=None, description="Costi, indennità o penali in caso di recesso")


class TerminationOutput(BaseModel):
    termination_causes: list[str] = Field(description="Cause di risoluzione previste dal contratto (inadempimento, impossibilità, ecc.)")
    unilateral_withdrawal: WithdrawalInfo | None = Field(default=None, description="Dettagli sul recesso unilaterale, se previsto")
    express_termination_clauses: list[str] = Field(description="Clausole risolutive espresse: condizioni che determinano automaticamente la risoluzione")
    penalties_and_indemnities: str | None = Field(default=None, description="Importi, metodi di calcolo e cap delle penali o indennizzi")
    termination_effects: list[str] = Field(description="Effetti post-risoluzione: dati, PI, obblighi residui, riservatezza, ecc.")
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
        description=(
            "Verifica per ciascuna delle 8 aree: base giuridica, finalità, categorie di dati, "
            "periodo di conservazione, diritti degli interessati, trasferimenti internazionali, "
            "responsabili del trattamento, misure di sicurezza"
        )
    )
    corrective_actions: list[str] = Field(description="Azioni correttive prioritarie, ordinate per urgenza")
    overall_summary: str = Field(description="Giudizio complessivo sulla conformità privacy del documento (3-4 frasi)")
