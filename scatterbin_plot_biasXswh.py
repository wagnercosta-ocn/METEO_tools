# ============================================================
# DATASET 1 AND DATASET 2
# ============================================================

x1 = df1["swh"].to_numpy()
y1 = df1["bias"].to_numpy()

x2 = df2["swh"].to_numpy()
y2 = df2["bias"].to_numpy()


# ============================================================
# CALCULATE BOTH PCA
# ============================================================

centroid1, direction1 = calculate_pca(x1, y1)

centroid2, direction2 = calculate_pca(x2, y2)


# ============================================================
# PLOT
# ============================================================

fig, ax = plt.subplots(figsize=(9, 7))

# ONLY DATASET 2 IS USED FOR THE SCATTER CLOUD

sc = ax.scatter(
    x2,
    y2,
    c=x2,
    cmap="turbo",
    s=18,
    alpha=0.65,
    edgecolors="none",
    zorder=2
)

plt.colorbar(sc, ax=ax, label="SWH (m)")

# PCA FIT 1 (calculated from dataset 1)
eq1 = pca_line(
    ax, centroid1, direction1,
    (np.nanmin(x2), np.nanmax(x2)),
    color="black",
    label="PCA Fit 1",
    linestyle="-"
)

# PCA FIT 2 (calculated from dataset 2)
eq2 = pca_line(
    ax, centroid2, direction2,
    (np.nanmin(x2), np.nanmax(x2)),
    color="red",
    label="PCA Fit 2",
    linestyle="--"
)

ax.set_xlabel("SWH (m)")
ax.set_ylabel("Bias (m)")

ax.legend()
ax.set_title("PCA comparison - Exp1")

plt.tight_layout()
plt.show()
