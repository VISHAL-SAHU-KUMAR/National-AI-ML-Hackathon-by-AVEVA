from option_b_engine import SignatureRegistry, AdaptiveTargetPolicy, OptimizationEngine, simulate_signature, HumanFeedback, HumanFeedbackLog


def main() -> None:
    context = "recipe_A_machine_1"
    registry = SignatureRegistry()
    bounds = {"temp": (60.0, 120.0), "speed": (300.0, 800.0), "hold": (20.0, 90.0)}
    for i in range(25):
        params = {"temp": 80.0 + i % 5, "speed": 500.0 + (i * 7) % 50, "hold": 30.0 + (i * 3) % 20}
        sig = simulate_signature(context, params, bounds)
        registry.add(sig)
    policy = AdaptiveTargetPolicy(energy_cap=220.0, carbon_cap=0.18, quality_min=0.85, yield_min=0.8)
    policy.adjust(emission_factor=0.0008, tou_multiplier=1.3)
    engine = OptimizationEngine(registry, policy)
    current_params = {"temp": 90.0, "speed": 540.0, "hold": 40.0}
    current_trace = [60.0 + (i % 10) * 2.5 for i in range(40)]
    dev = engine.deviation_score(context, current_trace)
    rec, meta = engine.recommend(context, current_params, current_trace)
    fb_log = HumanFeedbackLog()
    fb_log.record(HumanFeedback(context=context, action="accept_recommendation", details={"score": meta.get("score", 0.0)}))
    policy.reprioritize({"quality": 0.35, "yield": 0.35, "energy": 0.2, "carbon": 0.1})
    new_sig = simulate_signature(context, rec, bounds)
    improved = engine.update_signatures(context, new_sig)
    pf = engine.compute_pareto(context)
    print("Deviation:", round(dev, 4))
    print("Recommendation:", {k: round(v, 3) for k, v in rec.items()})
    print("MetaScore:", round(meta.get("score", 0.0), 4))
    print("ImprovedPareto:", improved)
    print("ParetoCount:", len(pf))
    print("FeedbackLast:", fb_log.last().action if fb_log.last() else "")


if __name__ == "__main__":
    main()
