from backend.scoring.decision_engine import evaluate_final_decision

def calculate_risk_score(evidence):
    """
    Evidence Fusion Wrapper:
    Delegates score calculation and status decision strictly to the central Decision Engine
    in backend/scoring/decision_engine.py.
    Returns (trust_score, risk_score, system_status, decision_details)
    """
    res = evaluate_final_decision(evidence)
    return res["trust_score"], res["risk_score"], res["status"], res
