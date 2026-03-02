from flask import Flask, jsonify, request
from akro.engine import SignatureRegistry, AdaptiveTargetPolicy, OptimizationEngine
from akro.data_loader import load_signatures_from_excel


app = Flask(__name__)
registry = SignatureRegistry()
policy = AdaptiveTargetPolicy(energy_cap=250.0, carbon_cap=0.2, quality_min=0.85, yield_min=0.8)
engine = OptimizationEngine(registry, policy)
DATA_FOLDER = r"b:\Users\VIshal Sahu\Downloads\National AIML Hackathon by AVEVA"


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "signatures": sum(len(v) for v in registry._signatures.values())})


@app.route("/load", methods=["POST"])
def load():
    try:
        added = load_signatures_from_excel(DATA_FOLDER, registry)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"added": added, "contexts": list(registry._signatures.keys())})


@app.route("/pareto/<context>", methods=["GET"])
def pareto(context: str):
    pf = engine.compute_pareto(context)
    resp = []
    for s in pf:
        resp.append({"context": s.context, "parameters": s.parameters, "outcomes": s.outcomes})
    return jsonify({"count": len(resp), "front": resp})


@app.route("/recommend", methods=["POST"])
def recommend():
    body = request.get_json(force=True) or {}
    context = body.get("context", "")
    current_params = body.get("current_params", {})
    current_trace = body.get("current_trace", [])
    rec, meta = engine.recommend(context, current_params, current_trace)
    return jsonify({"recommendation": rec, "meta": meta})


@app.route("/policy/adjust", methods=["POST"])
def policy_adjust():
    body = request.get_json(force=True) or {}
    emission_factor = float(body.get("emission_factor", 0.0008))
    tou_multiplier = float(body.get("tou_multiplier", 1.0))
    policy.adjust(emission_factor, tou_multiplier)
    return jsonify({"weights": policy.weights, "carbon_cap": policy.carbon_cap})


@app.route("/policy/reprioritize", methods=["POST"])
def policy_reprioritize():
    body = request.get_json(force=True) or {}
    weights = body.get("weights", {})
    policy.reprioritize(weights)
    return jsonify({"weights": policy.weights})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
