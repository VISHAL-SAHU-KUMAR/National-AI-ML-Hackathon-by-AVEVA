from option_b_engine import SignatureRegistry, AdaptiveTargetPolicy, OptimizationEngine
from dataset_loader import load_signatures_from_excel


def main() -> None:
    folder = "b:\\Users\\VIshal Sahu\\Downloads\\National AIML Hackathon by AVEVA"
    registry = SignatureRegistry()
    try:
        added = load_signatures_from_excel(folder, registry)
    except Exception as e:
        print("DatasetLoadError", str(e))
        return
    policy = AdaptiveTargetPolicy(energy_cap=250.0, carbon_cap=0.2, quality_min=0.85, yield_min=0.8)
    policy.adjust(emission_factor=0.0008, tou_multiplier=1.1)
    engine = OptimizationEngine(registry, policy)
    keys = list(registry._signatures.keys())
    if not keys:
        print("NoData", added)
        return
    ctx = keys[0]
    pf = engine.compute_pareto(ctx)
    print("Loaded", added)
    print("Context", ctx)
    print("ParetoCount", len(pf))


if __name__ == "__main__":
    main()
