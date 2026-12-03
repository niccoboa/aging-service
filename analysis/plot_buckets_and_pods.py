import os
import re
import matplotlib.pyplot as plt
import pandas as pd

CSV_PATH = "results_mostly_mid.csv"
LOG_PATH = "pod_responses.log"

df = pd.read_csv(CSV_PATH)
df["dt"] = pd.to_datetime(df["timestamp"], unit="s")
t0 = df["dt"].min()
df["elapsed_s"] = (df["dt"] - t0).dt.total_seconds()

reqs = df[df["metric_name"] == "http_req_duration"].copy()
reqs["usage"] = reqs["url"].str.extract(r"usage=(\d+)").astype(float)

log_records = []
pattern = re.compile(
    r"\[(?P<pod>[^\]]+)\]\s+Req\s+usage=(?P<usage>\d+).*?"
    r"RespTime=(?P<resp>\d+)ms\s*\|\s*"
    r"Bucket=(?P<bucket>B\d+)\s*\(Tokens=(?P<tok>\d+)/\d+,\s*Total=(?P<tot>\d+)/\d+\)\s*\|\s*"
    r"Rejuv=(?P<rejuv>\d+)"
)

if os.path.exists(LOG_PATH):
    with open(LOG_PATH, "r", encoding="utf-8", errors="ignore") as f:
        for idx, line in enumerate(f):
            m = pattern.search(line)
            if m:
                log_records.append({
                    "idx": idx,
                    "pod": m.group("pod"),
                    "usage": int(m.group("usage")),
                    "resp_ms": float(m.group("resp")),
                    "bucket": m.group("bucket"),
                    "tokens": int(m.group("tok")),
                    "total": int(m.group("tot")),
                    "rejuv": int(m.group("rejuv")),
                })

log_df = pd.DataFrame(log_records)

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=False)

if not log_df.empty:
    for pod, grp in log_df.groupby("pod"):
        ax1.plot(grp["idx"], grp["resp_ms"], marker="o", markersize=4, alpha=0.85, label=pod)
    ax1.set_xlabel("Request sequence (pod log)")
    ax1.set_ylabel("Replica RespTime (ms)")
    ax1.set_title("Response Time per Replica")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.grid(True, alpha=0.3)

    for pod, grp in log_df.groupby("pod"):
        ax2.step(grp["idx"], grp["total"], where="post", marker=".", markersize=4, label=f"{pod} (Total Tokens)")
        rejuv_pts = grp[grp["rejuv"] > 0]
        if not rejuv_pts.empty:
            ax2.scatter(rejuv_pts["idx"], rejuv_pts["total"], color="red", marker="x", s=50, label=f"{pod} Rejuv")
    ax2.set_xlabel("Request sequence (pod log)")
    ax2.set_ylabel("Bucket Level / Total Tokens")
    ax2.set_title("Bucket Progression & Rejuvenation Triggers per Replica")
    ax2.legend(loc="upper left", fontsize=8)
    ax2.grid(True, alpha=0.3)
else:
    for u, grp in reqs.groupby("usage"):
        ax1.scatter(grp["elapsed_s"], grp["metric_value"], label=f"usage={int(u)}", s=22)
    ax1.set_xlabel("Elapsed time (s)")
    ax1.set_ylabel("HTTP Duration (ms)")
    ax1.set_title("HTTP Request Duration by Usage (from k6 CSV)")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.grid(True, alpha=0.3)

    ax2.hist(reqs["metric_value"].dropna(), bins=25, color="steelblue", edgecolor="black", alpha=0.8)
    ax2.set_xlabel("HTTP Duration (ms)")
    ax2.set_ylabel("Request Count")
    ax2.set_title("Response Time Distribution (Healthy vs Degraded Check)")
    ax2.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("buckets_and_replicas.png", dpi=150)
print("Salvato buckets_and_replicas.png")
plt.show()
