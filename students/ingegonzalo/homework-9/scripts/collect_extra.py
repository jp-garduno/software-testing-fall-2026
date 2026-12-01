# scripts/collect_extra.py
import pandas as pd

for n in ["load", "stress", "spike"]:
    try:
        df = pd.read_csv(f"results/{n}_test_results.jtl", low_memory=False)
    except FileNotFoundError:
        print(f"\n##### {n.upper()}: no existe el .jtl")
        continue
    df["ok"] = df["success"].astype(str).str.lower().eq("true")
    df["t"] = (df["timeStamp"] - df["timeStamp"].min()) / 1000
    print(f"\n##### {n.upper()} #####")
    print("samples:", len(df), "| duracion_s:", round(df["t"].max()), "| max usuarios:", int(df["allThreads"].max()))
    print("pico req/s (buckets 10s):", round(df.groupby(df["t"] // 10).size().max() / 10, 1))
    print("avg connect ms:", round(df["Connect"].mean(), 1), "| avg TTFB ms:", round(df["Latency"].mean(), 1))
    print("\nBytes promedio por endpoint:")
    print(df.groupby("label")["bytes"].mean().round(0).to_string())
    print("\nCodigos de respuesta:")
    print(df.groupby(["responseCode", "ok"]).size().to_string())
    print("\nError % por endpoint:")
    print((100 * (1 - df.groupby("label")["ok"].mean())).round(2).to_string())
    bad = df[~df["ok"]]
    if len(bad):
        i = bad["t"].idxmin()
        print(f"\nPRIMER ERROR: t={bad['t'].min():.0f}s con {int(df.loc[i, 'allThreads'])} usuarios activos")
        print("Errores por endpoint/codigo:")
        print(bad.groupby(["label", "responseCode"]).size().to_string())
        print("Mensajes de fallo:")
        print(bad["failureMessage"].fillna("").astype(str).str[:80].value_counts().head(6).to_string())
    else:
        print("\nSin errores.")