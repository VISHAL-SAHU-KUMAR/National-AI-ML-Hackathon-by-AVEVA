from typing import List, Dict, Tuple
from akro.engine import Signature, SignatureRegistry


def _try_import_pandas():
    try:
        import pandas as pd  # type: ignore
        return pd
    except Exception:
        return None


def _build_bounds(params: Dict[str, float]) -> Dict[str, Tuple[float, float]]:
    b: Dict[str, Tuple[float, float]] = {}
    for k, v in params.items():
        if k == "temp":
            b[k] = (max(0.0, v - 20.0), v + 20.0)
        elif k == "speed":
            b[k] = (max(0.0, v - 100.0), v + 100.0)
        elif k == "hold":
            b[k] = (max(0.0, v - 20.0), v + 20.0)
        else:
            b[k] = (max(0.0, v - 10.0), v + 10.0)
    return b


def load_signatures_from_excel(folder: str, registry: SignatureRegistry) -> int:
    pd = _try_import_pandas()
    if pd is None:
        raise RuntimeError("pandas not available")
    try:
        df_proc = pd.read_excel(f"{folder}\\_h_batch_process_data.xlsx")
        df_prod = pd.read_excel(f"{folder}\\_h_batch_production_data.xlsx")
    except Exception:
        raise RuntimeError("excel_read_failed")
    if "Batch_ID" not in df_proc.columns or "Batch_ID" not in df_prod.columns:
        raise RuntimeError("missing_batch_id")
    max_speed = None
    if "Machine_Speed" in df_prod.columns:
        try:
            max_speed = float(df_prod["Machine_Speed"].max())
        except Exception:
            max_speed = None
    added = 0
    for bid, g in df_proc.groupby("Batch_ID"):
        rowp = df_prod[df_prod["Batch_ID"] == bid]
        if rowp.empty:
            continue
        rp = rowp.iloc[0]
        trace = []
        if "Time_Minutes" in g.columns and "Power_Consumption_kW" in g.columns:
            gg = g.sort_values(by="Time_Minutes")
            trace = [float(x) for x in gg["Power_Consumption_kW"].tolist()]
        temp_val = None
        if "Drying_Temp" in df_prod.columns and not pd.isna(rp.get("Drying_Temp", None)):
            temp_val = float(rp["Drying_Temp"])
        elif "Temperature_C" in g.columns:
            try:
                temp_val = float(g["Temperature_C"].mean())
            except Exception:
                temp_val = None
        speed_val = None
        if "Machine_Speed" in df_prod.columns and not pd.isna(rp.get("Machine_Speed", None)):
            speed_val = float(rp["Machine_Speed"])
        elif "Motor_Speed_RPM" in g.columns:
            try:
                speed_val = float(g["Motor_Speed_RPM"].mean())
            except Exception:
                speed_val = None
        hold_val = None
        for k in ["Drying_Time", "Granulation_Time"]:
            if k in df_prod.columns and not pd.isna(rp.get(k, None)):
                hold_val = float(rp[k])
                break
        if hold_val is None and "Time_Minutes" in g.columns:
            try:
                hold_val = float(g["Time_Minutes"].max() - g["Time_Minutes"].min())
            except Exception:
                hold_val = None
        params: Dict[str, float] = {}
        if temp_val is not None:
            params["temp"] = temp_val
        if speed_val is not None:
            params["speed"] = speed_val
        if hold_val is not None:
            params["hold"] = hold_val
        if not params:
            continue
        energy = None
        if "Power_Consumption_kW" in g.columns:
            try:
                if "Time_Minutes" in g.columns:
                    gg = g.sort_values(by="Time_Minutes")
                    if len(gg) > 1:
                        dt = (gg["Time_Minutes"].diff().fillna(0.0)).tolist()
                        p = gg["Power_Consumption_kW"].tolist()
                        e = 0.0
                        for i in range(len(p)):
                            e += float(p[i]) * float(dt[i]) / 60.0
                        energy = e
                if energy is None:
                    energy = float(g["Power_Consumption_kW"].mean()) * 1.0
            except Exception:
                energy = None
        carbon = None
        if energy is not None:
            carbon = energy * 0.7
        quality = None
        if "Content_Uniformity" in df_prod.columns and not pd.isna(rp.get("Content_Uniformity", None)):
            q = float(rp["Content_Uniformity"])
            quality = max(0.0, min(1.0, q / 100.0))
        elif "Friability" in df_prod.columns and not pd.isna(rp.get("Friability", None)):
            f = float(rp["Friability"])
            quality = max(0.0, min(1.0, 1.0 - f))
        yield_v = None
        if max_speed and "Machine_Speed" in df_prod.columns and not pd.isna(rp.get("Machine_Speed", None)):
            ms = float(rp["Machine_Speed"])
            if max_speed > 0:
                yield_v = max(0.0, min(1.0, ms / max_speed))
        performance = None
        if "Disintegration_Time" in df_prod.columns and not pd.isna(rp.get("Disintegration_Time", None)):
            dtv = float(rp["Disintegration_Time"])
            mx = float(df_prod["Disintegration_Time"].max())
            if mx > 0:
                performance = max(0.0, min(1.0, 1.0 - dtv / mx))
        outcomes: Dict[str, float] = {}
        if quality is not None:
            outcomes["quality"] = quality
        if yield_v is not None:
            outcomes["yield"] = yield_v
        if performance is not None:
            outcomes["performance"] = performance
        if energy is not None:
            outcomes["energy"] = energy
        if carbon is not None:
            outcomes["carbon"] = carbon
        if not outcomes:
            continue
        bounds = _build_bounds(params)
        context = f"Batch_{bid}"
        sig = Signature(context=context, parameters=params, outcomes=outcomes, energy_trace=trace, bounds=bounds, confidence=0.75)
        registry.add(sig)
        added += 1
    return added
