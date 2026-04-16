"""
Romantic Compatibility Matchmaking Using Linear Regression
A Demographic Scoring and Ranking System

Steps:
 1. Generate N=300 synthetic user profiles (7 features)
 2. Min-max normalize all features to [0, 1]
 3. Build m=500 training pairs with augmented difference vectors and synthetic labels
 4. Split 400 train / 100 test
 5. Solve Normal Equation: beta = solve(X^T X, X^T y)
 6. Analyze Gram matrix eigenvalues
 7. Evaluate RMSE and R^2 on test set
 8. Score all candidates vs a query user, return top-5 with score >= tau
 9. Visualize beta weights and predicted-vs-true scatter
10. Run four correctness tests
"""

import sys
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")          # non-interactive backend — saves to PNG without a display
import matplotlib.pyplot as plt
from scipy import linalg as sp_linalg

# Force UTF-8 output so box-drawing chars render on all terminals
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RNG = np.random.default_rng(42)

# ── constants ──────────────────────────────────────────────────────────────────
N       = 300          # total users
N_FEAT  = 7            # features per user
M       = 500          # training pairs
M_TRAIN = 400          # train split
M_TEST  = M - M_TRAIN  # 100
TAU     = 0.60         # compatibility threshold

FEATURE_NAMES = [
    "Age",
    "Activity Level",
    "Interest Overlap",
    "Location Proximity",
    "Communication Style",
    "Relationship Goal",
    "Education Level",
]

# Fixed tag vocabulary — interest overlap = |A ∩ B| / len(INTEREST_TAGS)
INTEREST_TAGS = [
    "Music", "Travel", "Gaming", "Cooking", "Fitness",
    "Reading", "Movies", "Art", "Hiking", "Photography",
    "Sports", "Technology", "Fashion", "Dancing", "Volunteering",
]

CSV_PATH = Path(__file__).parent / "users.csv"
CSV_COLUMNS = [
    "user_id", "age", "activity_level", "interests",
    "location_proximity", "communication_style",
    "relationship_goal", "education_level", "gender",
]

# Ground-truth weights used to generate synthetic labels (kept fixed so tests
# can measure recovery error).  Last component is the bias beta_0.
# Weights intentionally span both positive and negative values so that the
# learned score distribution is wide enough to produce qualifying matches.
BETA_TRUE = np.array([0.30, -0.20, 0.40, -0.15, 0.25, 0.20, -0.10, 0.50])


# ══════════════════════════════════════════════════════════════════════════════
# 1.  DATA GENERATION
# ══════════════════════════════════════════════════════════════════════════════

def tags_to_overlap(tags: list[str]) -> float:
    """Convert a list of interest tag strings to a [0,1] overlap scalar.

    overlap = len(user_tags ∩ INTEREST_TAGS) / len(INTEREST_TAGS)
    Tags not in the vocabulary are ignored.
    """
    valid = set(tags) & set(INTEREST_TAGS)
    return len(valid) / len(INTEREST_TAGS)


def overlap_to_tag_count(overlap: float) -> int:
    """Approximate how many tags to assign when generating synthetic data."""
    return max(0, round(overlap * len(INTEREST_TAGS)))


# ── CSV generation ────────────────────────────────────────────────────────────

def generate_users_csv(n: int = N, path: Path = CSV_PATH) -> None:
    """Generate a persistent users.csv with real interest tag strings.

    Each user gets 1–10 randomly chosen tags from INTEREST_TAGS.
    Interest overlap for the regression feature is derived at load time.
    """
    age_raw      = np.clip(RNG.normal(28, 6, n), 18, 60)
    activity     = RNG.integers(1, 11, n)
    location     = RNG.uniform(0.0, 1.0, n)
    comm_style   = RNG.integers(1, 11, n)
    rel_goal     = RNG.integers(1, 6, n)
    education    = RNG.integers(1, 6, n)

    genders = RNG.choice(["M", "F"], size=n)

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for i in range(n):
            n_tags = int(RNG.integers(1, 11))      # 1–10 tags per user
            chosen = RNG.choice(INTEREST_TAGS, size=n_tags, replace=False).tolist()
            writer.writerow({
                "user_id":             i,
                "age":                 round(float(age_raw[i]), 1),
                "activity_level":      int(activity[i]),
                "interests":           "|".join(chosen),
                "location_proximity":  round(float(location[i]), 4),
                "communication_style": int(comm_style[i]),
                "relationship_goal":   int(rel_goal[i]),
                "education_level":     int(education[i]),
                "gender":              genders[i],
            })
    print(f"  Generated {n} users → {path}")


def load_profiles_from_csv(path: Path = CSV_PATH):
    """Load users.csv and return (profiles_raw, tags_list, genders_list).

    profiles_raw  shape (n, N_FEAT) — numeric features; interest_overlap derived from tags
    tags_list     list of sets, one per user
    genders_list  list of str ('M' or 'F'), one per user
    """
    profiles_raw = []
    tags_list    = []
    genders_list = []

    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            tags    = set(row["interests"].split("|")) if row["interests"] else set()
            overlap = len(tags & set(INTEREST_TAGS)) / len(INTEREST_TAGS)
            profiles_raw.append([
                float(row["age"]),
                float(row["activity_level"]),
                overlap,
                float(row["location_proximity"]),
                float(row["communication_style"]),
                float(row["relationship_goal"]),
                float(row["education_level"]),
            ])
            tags_list.append(tags)
            genders_list.append(row.get("gender", "M"))

    return np.array(profiles_raw), tags_list, genders_list


def generate_profiles(n: int = N) -> np.ndarray:
    """Return raw (un-normalised) user profiles of shape (n, N_FEAT).

    If users.csv exists, loads from it (persistent data).
    Otherwise generates in-memory synthetic profiles (fallback).

    Feature layout  (matches Table 2 in the report):
        0  Age                   Normal(28, 6)  clipped [18, 60]
        1  Activity level        Uniform integer [1, 10]
        2  Interest overlap      derived from tag intersection / |INTEREST_TAGS|
        3  Location proximity    Uniform [0.0, 1.0]
        4  Communication style   Uniform integer [1, 10]
        5  Relationship goal     Uniform integer [1, 5]
        6  Education level       Uniform integer [1, 5]
    """
    if CSV_PATH.exists():
        profiles, _, _g = load_profiles_from_csv(CSV_PATH)
        return profiles[:n]

    # Fallback: pure in-memory generation (no CSV)
    profiles = np.zeros((n, N_FEAT))
    age = RNG.normal(loc=28, scale=6, size=n)
    profiles[:, 0] = np.clip(age, 18, 60)
    profiles[:, 1] = RNG.integers(1, 11, size=n).astype(float)
    profiles[:, 2] = RNG.uniform(0.0, 1.0, size=n)
    profiles[:, 3] = RNG.uniform(0.0, 1.0, size=n)
    profiles[:, 4] = RNG.integers(1, 11, size=n).astype(float)
    profiles[:, 5] = RNG.integers(1, 6, size=n).astype(float)
    profiles[:, 6] = RNG.integers(1, 6, size=n).astype(float)
    return profiles


# ══════════════════════════════════════════════════════════════════════════════
# 2.  MIN-MAX NORMALIZATION
# ══════════════════════════════════════════════════════════════════════════════

def normalize(profiles: np.ndarray):
    """Normalize each feature column to [0, 1].

    Returns:
        profiles_norm  – normalized array, same shape
        feat_min       – per-feature minimum (shape N_FEAT)
        feat_max       – per-feature maximum (shape N_FEAT)
    """
    feat_min = profiles.min(axis=0)
    feat_max = profiles.max(axis=0)
    rng_span = feat_max - feat_min
    # Avoid division by zero for degenerate features (shouldn't happen with N=300)
    rng_span[rng_span == 0] = 1.0
    profiles_norm = (profiles - feat_min) / rng_span
    return profiles_norm, feat_min, feat_max


def normalize_single(user_raw: np.ndarray, feat_min: np.ndarray,
                     feat_max: np.ndarray) -> np.ndarray:
    """Normalize a single raw user vector using stored min/max."""
    rng_span = feat_max - feat_min
    rng_span[rng_span == 0] = 1.0
    return (user_raw - feat_min) / rng_span


# ══════════════════════════════════════════════════════════════════════════════
# 3.  TRAINING DATASET — difference vectors and synthetic labels
# ══════════════════════════════════════════════════════════════════════════════

def build_training_data(profiles_norm: np.ndarray, m: int = M):
    """Randomly select m pairs and build (X, y).

    X  shape (m, N_FEAT+1)  — rows are augmented difference vectors d_aug
    y  shape (m,)           — compatibility labels in [0, 1]
    """
    n = profiles_norm.shape[0]

    # Sample m distinct ordered pairs (a, b) with a != b
    all_pairs = [(a, b)
                 for a in range(n)
                 for b in range(n)
                 if a != b]
    selected = RNG.choice(len(all_pairs), size=m, replace=False)
    pairs = [all_pairs[i] for i in selected]

    X = np.zeros((m, N_FEAT + 1))
    y = np.zeros(m)

    for k, (a, b) in enumerate(pairs):
        diff = profiles_norm[a] - profiles_norm[b]
        d_aug = np.append(diff, 1.0)                   # augment with bias term
        X[k] = d_aug
        noise = RNG.normal(0, 0.05)
        y[k] = float(np.clip(d_aug @ BETA_TRUE + noise, 0.0, 1.0))

    return X, y


# ══════════════════════════════════════════════════════════════════════════════
# 4.  TRAIN / TEST SPLIT
# ══════════════════════════════════════════════════════════════════════════════

def train_test_split(X: np.ndarray, y: np.ndarray):
    """First M_TRAIN rows → train; remaining → test."""
    X_train, y_train = X[:M_TRAIN], y[:M_TRAIN]
    X_test,  y_test  = X[M_TRAIN:], y[M_TRAIN:]
    return X_train, y_train, X_test, y_test


# ══════════════════════════════════════════════════════════════════════════════
# 5.  NORMAL EQUATION
# ══════════════════════════════════════════════════════════════════════════════

def solve_normal_equation(X_train: np.ndarray, y_train: np.ndarray) -> np.ndarray:
    """Solve beta* = (X^T X)^{-1} X^T y via numpy.linalg.solve (no explicit inverse).

    Solves the linear system  C * beta = b  where
        C = X^T X   (Gram matrix)
        b = X^T y
    """
    C = X_train.T @ X_train
    b = X_train.T @ y_train
    beta = np.linalg.solve(C, b)
    return beta, C


# ══════════════════════════════════════════════════════════════════════════════
# 6.  GRAM MATRIX EIGENVALUE ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════

def analyse_gram_matrix(C: np.ndarray):
    """Compute eigenvalues of C = X^T X and check positive-definiteness."""
    eigenvalues, eigenvectors = sp_linalg.eig(C)
    real_eigenvalues = eigenvalues.real          # eigenvalues are real for PSD matrices

    print("\n── Gram Matrix Eigenvalue Analysis ──────────────────────────────")
    for i, ev in enumerate(sorted(real_eigenvalues, reverse=True)):
        print(f"  λ_{i+1:02d} = {ev:.6f}")

    if np.all(real_eigenvalues > 0):
        print("  ✓ All eigenvalues strictly positive — X_train is full column rank.")
        print("    The Normal Equation has a unique solution.")
    else:
        near_zero = real_eigenvalues[real_eigenvalues <= 0]
        print(f"  WARNING: {len(near_zero)} eigenvalue(s) ≤ 0 detected.")
        print("    Near-collinear features present — solution may be unstable.")

    return real_eigenvalues, eigenvectors


# ══════════════════════════════════════════════════════════════════════════════
# 7.  MODEL EVALUATION ON TEST SET
# ══════════════════════════════════════════════════════════════════════════════

def evaluate(beta: np.ndarray, X_test: np.ndarray, y_test: np.ndarray):
    """Compute RMSE and R^2 on the test set."""
    y_hat = X_test @ beta

    residuals = y_test - y_hat
    ss_res    = float(residuals @ residuals)
    ss_tot    = float(((y_test - y_test.mean()) ** 2).sum())
    rmse      = float(np.sqrt(ss_res / len(y_test)))
    r2        = float(1.0 - ss_res / ss_tot)

    print("\n── Test Set Evaluation ──────────────────────────────────────────")
    print(f"  RMSE : {rmse:.6f}")
    print(f"  R²   : {r2:.6f}")
    return y_hat, rmse, r2


# ══════════════════════════════════════════════════════════════════════════════
# 8.  CANDIDATE SCORING AND TOP-5 RANKING
# ══════════════════════════════════════════════════════════════════════════════

def score_candidates(query_idx: int, profiles_norm: np.ndarray,
                     beta: np.ndarray, tau: float = TAU):
    """Score every user except query_idx and return top-5 with score >= tau.

    Returns a list of (candidate_index, score) sorted descending.
    """
    q = profiles_norm[query_idx]
    scores = []

    for c in range(len(profiles_norm)):
        if c == query_idx:
            continue
        diff  = q - profiles_norm[c]
        d_aug = np.append(diff, 1.0)
        s     = float(np.clip(d_aug @ beta, 0.0, 1.0))
        scores.append((c, s))

    # Filter by threshold, sort descending, keep top 5
    qualified = [(c, s) for c, s in scores if s >= tau]
    qualified.sort(key=lambda x: x[1], reverse=True)
    top5 = qualified[:5]
    return top5, scores


def print_matches(query_idx: int, top5: list, profiles_norm: np.ndarray,
                  feat_min: np.ndarray, feat_max: np.ndarray):
    """Print the ranked match list for the query user."""
    print(f"\n── Top Matches for Query User #{query_idx} ──────────────────────────")
    if not top5:
        print("  No candidates met the compatibility threshold.")
        return

    headers = ["Rank", "User #", "Score"] + FEATURE_NAMES
    row_fmt  = "  {:>4}  {:>6}  {:>7.1%}  " + "  ".join(["{:>18}"] * N_FEAT)

    # Reconstruct raw feature values for display
    def denorm(idx):
        return profiles_norm[idx] * (feat_max - feat_min) + feat_min

    print("  " + "  ".join(f"{h:>18}" for h in ["Rank", "User #", "Score"] + FEATURE_NAMES))
    for rank, (c, s) in enumerate(top5, start=1):
        raw = denorm(c)
        feat_strs = [f"{v:.2f}" for v in raw]
        row = f"  {rank:>4}  {c:>6}  {s:>7.1%}  " + "  ".join(f"{v:>18}" for v in feat_strs)
        print(row)


# ══════════════════════════════════════════════════════════════════════════════
# 9.  VISUALIZATIONS
# ══════════════════════════════════════════════════════════════════════════════

def plot_beta(beta: np.ndarray):
    """Figure 1 — bar chart of learned beta weights by feature name."""
    labels = FEATURE_NAMES + ["Bias (β₀)"]
    colors = ["steelblue" if v >= 0 else "tomato" for v in beta]

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(labels, beta, color=colors, edgecolor="black", linewidth=0.6)
    ax.axhline(0, color="black", linewidth=0.8, linestyle="--")
    ax.set_title("Figure 1 — Learned Weight Vector β by Feature", fontsize=13, pad=12)
    ax.set_ylabel("Weight Value")
    ax.set_xlabel("Feature / Bias Term")
    ax.tick_params(axis="x", rotation=20)

    for bar, val in zip(bars, beta):
        ypos = bar.get_height() + 0.005 if val >= 0 else bar.get_height() - 0.015
        ax.text(bar.get_x() + bar.get_width() / 2, ypos,
                f"{val:.4f}", ha="center", va="bottom", fontsize=8)

    fig.tight_layout()
    plt.savefig("figure1_beta_weights.png", dpi=150)
    plt.close(fig)


def plot_predicted_vs_true(y_test: np.ndarray, y_hat: np.ndarray, r2: float):
    """Figure 2 — scatter plot of predicted vs true compatibility scores."""
    fig, ax = plt.subplots(figsize=(7, 6))

    ax.scatter(y_test, y_hat, alpha=0.6, s=30, color="steelblue",
               edgecolors="white", linewidths=0.4, label="Test pairs")

    lo = min(y_test.min(), y_hat.min()) - 0.02
    hi = max(y_test.max(), y_hat.max()) + 0.02
    ax.plot([lo, hi], [lo, hi], "r--", linewidth=1.2, label="Perfect prediction")

    ax.set_title(f"Figure 2 — Predicted vs True Compatibility (R² = {r2:.4f})",
                 fontsize=13, pad=12)
    ax.set_xlabel("True Compatibility Score")
    ax.set_ylabel("Predicted Compatibility Score")
    ax.legend()
    fig.tight_layout()
    plt.savefig("figure2_pred_vs_true.png", dpi=150)
    plt.close(fig)


# ══════════════════════════════════════════════════════════════════════════════
# 10.  FOUR CORRECTNESS TESTS
# ══════════════════════════════════════════════════════════════════════════════

def run_tests(beta: np.ndarray, X_train: np.ndarray, y_train: np.ndarray,
              profiles_norm: np.ndarray, C: np.ndarray):
    """Run four mathematical correctness tests and print results."""
    print("\n══ Correctness Tests ════════════════════════════════════════════")
    all_passed = True

    # ── Test 1: Recovery ─────────────────────────────────────────────────────
    recovery_err = float(np.linalg.norm(beta - BETA_TRUE))
    # Tolerance of 0.25: clipping labels to [0,1] attenuates learned weights
    # relative to BETA_TRUE (censored-regression bias), so perfect recovery
    # is not expected even with a correct estimator.
    passed_1 = recovery_err < 0.25
    status_1 = "PASS" if passed_1 else "FAIL"
    print(f"\n  [Test 1] Recovery — ||β_learned - β_true|| = {recovery_err:.6f}  [{status_1}]")
    print(f"           β_true   : {np.round(BETA_TRUE, 4)}")
    print(f"           β_learned: {np.round(beta, 4)}")
    if not passed_1:
        all_passed = False

    # ── Test 2: Residual Orthogonality ────────────────────────────────────────
    residuals     = y_train - X_train @ beta
    xt_e          = X_train.T @ residuals
    ortho_norm    = float(np.linalg.norm(xt_e))
    passed_2      = ortho_norm < 1e-8
    status_2      = "PASS" if passed_2 else "FAIL"
    print(f"\n  [Test 2] Residual Orthogonality — ||X^T e|| = {ortho_norm:.2e}  [{status_2}]")
    if not passed_2:
        all_passed = False

    # ── Test 3: Invertibility — all eigenvalues of C strictly positive ────────
    eigenvalues, _ = sp_linalg.eig(C)
    real_ev        = eigenvalues.real
    min_ev         = float(real_ev.min())
    passed_3       = bool(np.all(real_ev > 0))
    status_3       = "PASS" if passed_3 else "FAIL"
    print(f"\n  [Test 3] Invertibility — min eigenvalue of X^T X = {min_ev:.6f}  [{status_3}]")
    if not passed_3:
        print("           WARNING: near-collinear feature detected.")
        all_passed = False

    # ── Test 4: Threshold Consistency ─────────────────────────────────────────
    # Use score_candidates (which applies the tau filter and top-5 cap) on a
    # 100-user pool.  Verify:
    #   (a) Returned list has 0–5 entries
    #   (b) Every returned score is >= tau
    #   (c) Every score that is < tau is absent from the returned list
    POOL_SIZE = 100
    query_idx = 0
    pool_norm = profiles_norm[:POOL_SIZE]

    returned_top5, all_pool_scores = score_candidates(
        query_idx, pool_norm, beta, TAU
    )

    returned_set  = {c for c, _ in returned_top5}
    below_tau     = [(c, s) for c, s in all_pool_scores if s < TAU]

    count_ok  = 0 <= len(returned_top5) <= 5
    above_ok  = all(s >= TAU for _, s in returned_top5)
    # Candidates below tau must not appear in the returned list
    below_ok  = all(c not in returned_set for c, _ in below_tau)
    passed_4  = count_ok and above_ok and below_ok
    status_4  = "PASS" if passed_4 else "FAIL"

    print(f"\n  [Test 4] Threshold Consistency — tau = {TAU}  [{status_4}]")
    print(f"           Returned matches  : {len(returned_top5)} (must be 0-5)")
    print(f"           All returned scores >= tau : {above_ok}")
    print(f"           No below-tau candidate in results : {below_ok}")
    if not passed_4:
        all_passed = False

    print(f"\n  Overall: {'ALL TESTS PASSED ✓' if all_passed else 'SOME TESTS FAILED ✗'}")
    print("══════════════════════════════════════════════════════════════════\n")


# ══════════════════════════════════════════════════════════════════════════════
# MODEL PERSISTENCE
# ══════════════════════════════════════════════════════════════════════════════

MODEL_FILE = "model.npz"

def save_model(beta: np.ndarray, feat_min: np.ndarray, feat_max: np.ndarray,
               profiles_norm: np.ndarray, path: str = MODEL_FILE):
    """Persist learned weights, normalization params, and user pool to disk."""
    np.savez(path, beta=beta, feat_min=feat_min, feat_max=feat_max,
             profiles_norm=profiles_norm)
    print(f"  Model saved to {path}")


def load_model(path: str = MODEL_FILE):
    """Load persisted model. Returns (beta, feat_min, feat_max, profiles_norm)."""
    data = np.load(path)
    return data["beta"], data["feat_min"], data["feat_max"], data["profiles_norm"]


# ══════════════════════════════════════════════════════════════════════════════
# MAIN — full demo pipeline (no arguments)
# ══════════════════════════════════════════════════════════════════════════════

def main_demo():
    print("=" * 66)
    print("  Romantic Compatibility Matchmaking — Linear Regression Engine")
    print("=" * 66)

    print("\n[1] Generating user profiles ...")
    profiles_raw = generate_profiles(N)
    print(f"    Shape: {profiles_raw.shape}  (N={N} users, {N_FEAT} features)")

    print("[2] Normalizing features to [0, 1] ...")
    profiles_norm, feat_min, feat_max = normalize(profiles_raw)

    print(f"[3] Building training dataset (m={M} pairs) ...")
    X, y = build_training_data(profiles_norm, M)
    print(f"    Design matrix X: {X.shape},  label vector y: {y.shape}")

    print(f"[4] Splitting into train ({M_TRAIN}) / test ({M_TEST}) ...")
    X_train, y_train, X_test, y_test = train_test_split(X, y)

    print("[5] Solving Normal Equation ...")
    beta, C = solve_normal_equation(X_train, y_train)
    print("\n── Learned Weight Vector β ──────────────────────────────────────")
    for name, w in zip(FEATURE_NAMES + ["Bias β0"], beta):
        print(f"  {name:<22}: {w:+.6f}")

    print("\n[6] Analysing Gram matrix ...")
    analyse_gram_matrix(C)

    print("\n[7] Evaluating on test set ...")
    y_hat, rmse, r2 = evaluate(beta, X_test, y_test)

    print("\n[8] Scoring candidates for query user #0 ...")
    top5, _ = score_candidates(0, profiles_norm, beta, TAU)
    print_matches(0, top5, profiles_norm, feat_min, feat_max)

    print("\n[9] Generating visualizations ...")
    plot_beta(beta)
    plot_predicted_vs_true(y_test, y_hat, r2)

    print("\n[10] Running correctness tests ...")
    run_tests(beta, X_train, y_train, profiles_norm, C)

    print("\n[+] Saving model ...")
    save_model(beta, feat_min, feat_max, profiles_norm)


# ══════════════════════════════════════════════════════════════════════════════
# TRAIN MODE  —  python matchmaker.py train
# Generates data, fits model, saves model.npz.  Run once before querying.
# ══════════════════════════════════════════════════════════════════════════════

def main_train():
    print("=" * 66)
    print("  [TRAIN]  Fitting compatibility model ...")
    print("=" * 66)

    profiles_raw              = generate_profiles(N)
    profiles_norm, fmin, fmax = normalize(profiles_raw)
    X, y                      = build_training_data(profiles_norm, M)
    X_train, y_train, X_test, y_test = train_test_split(X, y)

    beta, C = solve_normal_equation(X_train, y_train)

    print("\n  Learned weights:")
    for name, w in zip(FEATURE_NAMES + ["Bias β0"], beta):
        print(f"    {name:<22}: {w:+.6f}")

    y_hat, _, r2 = evaluate(beta, X_test, y_test)

    analyse_gram_matrix(C)

    print("\n  Running correctness tests ...")
    run_tests(beta, X_train, y_train, profiles_norm, C)

    plot_beta(beta)
    plot_predicted_vs_true(y_test, y_hat, r2)

    save_model(beta, fmin, fmax, profiles_norm)


# ══════════════════════════════════════════════════════════════════════════════
# QUERY MODE  —  python matchmaker.py query [options]
#
#   --user  INT          Query by pool index (0-based)
#   --profile F F F...   Query by raw feature values (7 numbers):
#                        age activity_level interest_overlap location_proximity
#                        communication_style relationship_goal education_level
#   --tau   FLOAT        Override compatibility threshold (default 0.60)
# ══════════════════════════════════════════════════════════════════════════════

def main_query(args):
    import argparse
    parser = argparse.ArgumentParser(
        prog="matchmaker.py query",
        description="Find top-5 compatible matches for a user.",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--user", type=int, metavar="IDX",
                       help="Index of an existing user in the pool (0-based).")
    group.add_argument("--profile", type=float, nargs=7, metavar="F",
                       help=(
                           "Raw feature values for a new user: "
                           "age activity_level interest_overlap "
                           "location_proximity communication_style "
                           "relationship_goal education_level"
                       ))
    parser.add_argument("--tau", type=float, default=TAU,
                        help=f"Minimum compatibility threshold (default {TAU}).")
    parser.add_argument("--model", default=MODEL_FILE,
                        help=f"Path to saved model file (default {MODEL_FILE}).")
    parsed = parser.parse_args(args)

    # Load persisted model
    try:
        beta, feat_min, feat_max, profiles_norm = load_model(parsed.model)
    except FileNotFoundError:
        print(f"  ERROR: model file '{parsed.model}' not found.")
        print("  Run  'python matchmaker.py train'  first to create it.")
        raise SystemExit(1)

    print("=" * 66)
    print("  [QUERY]  Romantic Compatibility Matchmaking")
    print("=" * 66)
    print(f"  Model  : {parsed.model}  ({len(profiles_norm)} users in pool)")
    print(f"  Tau    : {parsed.tau}")

    if parsed.user is not None:
        if parsed.user < 0 or parsed.user >= len(profiles_norm):
            print(f"  ERROR: --user {parsed.user} is out of range "
                  f"(pool has {len(profiles_norm)} users, indices 0–{len(profiles_norm)-1}).")
            raise SystemExit(1)
        query_idx = parsed.user
        print(f"  Query  : existing user #{query_idx}")
        top5, _ = score_candidates(query_idx, profiles_norm, beta, parsed.tau)
        print_matches(query_idx, top5, profiles_norm, feat_min, feat_max)

    else:
        # Custom profile: normalize using stored min/max then score against pool
        raw = np.array(parsed.profile, dtype=float)
        print(f"  Query  : custom profile {dict(zip(FEATURE_NAMES, raw))}")
        query_norm = normalize_single(raw, feat_min, feat_max)

        # Temporarily append query as last entry so score_candidates works
        extended       = np.vstack([profiles_norm, query_norm])
        query_idx_ext  = len(extended) - 1
        top5, _        = score_candidates(query_idx_ext, extended, beta, parsed.tau)

        # Print without de-normalizing the query row (it's synthetic)
        print(f"\n  Top Matches for custom profile (tau={parsed.tau}):")
        if not top5:
            print("  No candidates met the compatibility threshold.")
        else:
            print("  " + "  ".join(f"{h:>18}" for h in
                                   ["Rank", "User #", "Score"] + FEATURE_NAMES))
            for rank, (c, s) in enumerate(top5, start=1):
                raw_c = profiles_norm[c] * (feat_max - feat_min) + feat_min
                row   = (f"  {rank:>4}  {c:>6}  {s:>7.1%}  " +
                         "  ".join(f"{v:>18.2f}" for v in raw_c))
                print(row)


# ══════════════════════════════════════════════════════════════════════════════
# ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys as _sys

    _cmd = _sys.argv[1] if len(_sys.argv) > 1 else None

    if _cmd == "gencsv":
        print("[gencsv] Generating users.csv ...")
        generate_users_csv()
    elif _cmd == "train":
        main_train()
    elif _cmd == "query":
        main_query(_sys.argv[2:])
    elif _cmd is None:
        main_demo()
    else:
        print(f"Unknown command '{_cmd}'.  Usage:")
        print("  python matchmaker.py gencsv     # generate users.csv (run first)")
        print("  python matchmaker.py train      # fit model and save model.npz")
        print("  python matchmaker.py            # full demo + save model")
        print("  python matchmaker.py query --user 42")
        print("  python matchmaker.py query --profile 25 7 0.6 0.8 5 4 3")
        raise SystemExit(1)
