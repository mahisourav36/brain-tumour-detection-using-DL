"""
Brain Tumour Detection — Model Evaluation
==========================================
Run after training to get a detailed performance report.

Usage:
    python evaluate.py
"""

import os, json
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from sklearn.metrics import (classification_report, confusion_matrix, roc_curve, auc,
                             precision_recall_curve, average_precision_score,
                             accuracy_score, f1_score)
import tensorflow as tf
import cv2, warnings
warnings.filterwarnings('ignore')

IMG_SIZE   = 224
MODEL_PATH = 'models/brain_tumour_cnn.h5'
DATA_DIR   = 'dataset'
RESULTS_DIR= 'results'
os.makedirs(RESULTS_DIR, exist_ok=True)


def load_test_images(data_dir, limit=50):
    X, y = [], []
    for cls, lbl in (('yes', 1), ('no', 0)):
        folder = os.path.join(data_dir, cls)
        if not os.path.exists(folder): continue
        files = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg','.jpeg','.png'))][:limit]
        for fname in files:
            img = cv2.imread(os.path.join(folder, fname))
            if img is None: continue
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            img = cv2.resize(img, (IMG_SIZE, IMG_SIZE)) / 255.0
            X.append(img); y.append(lbl)
    return np.array(X, dtype=np.float32), np.array(y)


def evaluate():
    if not os.path.exists(MODEL_PATH):
        print("[ERROR] Model not found. Run train_model.py first.")
        return

    model = tf.keras.models.load_model(MODEL_PATH)
    X, y  = load_test_images(DATA_DIR)
    if len(X) == 0:
        print("[ERROR] No test images found.")
        return

    print(f"[INFO] Evaluating on {len(X)} images...")
    probs  = model.predict(X, verbose=0).flatten()
    preds  = (probs >= 0.5).astype(int)

    # ── Metrics ─────────────────────────────────────────────────────────────────
    acc   = accuracy_score(y, preds)
    f1    = f1_score(y, preds)
    fpr, tpr, _   = roc_curve(y, probs)
    roc_auc       = auc(fpr, tpr)
    precision_vals, recall_vals, _ = precision_recall_curve(y, probs)
    avg_prec      = average_precision_score(y, probs)
    cm            = confusion_matrix(y, preds)
    tn, fp, fn, tp = cm.ravel()
    sensitivity   = tp / (tp + fn + 1e-8)
    specificity   = tn / (tn + fp + 1e-8)
    ppv           = tp / (tp + fp + 1e-8)
    npv           = tn / (tn + fn + 1e-8)

    report = {
        "accuracy":    round(acc*100, 2),
        "f1_score":    round(f1*100,  2),
        "roc_auc":     round(roc_auc, 4),
        "sensitivity": round(sensitivity*100, 2),
        "specificity": round(specificity*100, 2),
        "ppv":         round(ppv*100, 2),
        "npv":         round(npv*100, 2),
        "tp": int(tp), "tn": int(tn), "fp": int(fp), "fn": int(fn)
    }
    with open(os.path.join(RESULTS_DIR, 'evaluation_report.json'), 'w') as f:
        json.dump(report, f, indent=2)

    print("\n" + "="*50)
    print("  EVALUATION REPORT")
    print("="*50)
    for k, v in report.items():
        print(f"  {k:<18} {v}")
    print("="*50)
    print(classification_report(y, preds, target_names=['No Tumour','Tumour']))

    # ── Charts ──────────────────────────────────────────────────────────────────
    plt.style.use('dark_background')
    fig = plt.figure(figsize=(18, 6), facecolor='#0d0d0d')
    gs  = gridspec.GridSpec(1, 3, figure=fig, wspace=0.35)
    C = {'teal':'#00e5cc','coral':'#ff6b6b','gold':'#ffd166','grid':'#1a1a2e'}

    # 1. Confusion Matrix
    ax1 = fig.add_subplot(gs[0])
    ax1.set_facecolor(C['grid'])
    import seaborn as sns
    sns.heatmap(cm, annot=True, fmt='d', cmap='plasma', ax=ax1, linewidths=2,
                xticklabels=['No Tumour','Tumour'], yticklabels=['No Tumour','Tumour'])
    ax1.set_title('Confusion Matrix', color='white', fontweight='bold')
    ax1.tick_params(colors='white')
    ax1.set_xlabel('Predicted', color='white'); ax1.set_ylabel('Actual', color='white')

    # 2. ROC
    ax2 = fig.add_subplot(gs[1])
    ax2.set_facecolor(C['grid'])
    ax2.plot(fpr, tpr, color=C['gold'], lw=2.5, label=f'AUC = {roc_auc:.3f}')
    ax2.plot([0,1],[0,1], 'gray', ls='--', lw=1)
    ax2.fill_between(fpr, tpr, alpha=0.15, color=C['gold'])
    ax2.set_title('ROC Curve', color='white', fontweight='bold')
    ax2.set_xlabel('False Positive Rate', color='white')
    ax2.set_ylabel('True Positive Rate', color='white')
    ax2.legend(facecolor='#1a1a2e', labelcolor='white')
    ax2.tick_params(colors='white'); ax2.grid(alpha=0.2)

    # 3. Clinical metrics
    ax3 = fig.add_subplot(gs[2])
    ax3.set_facecolor(C['grid'])
    mnames = ['Accuracy','Sensitivity','Specificity','PPV','NPV','F1 Score']
    mvals  = [acc, sensitivity, specificity, ppv, npv, f1]
    colors_list = [C['teal'],C['coral'],C['gold'],'#b388ff','#50fa7b','#8be9fd']
    bars = ax3.barh(mnames, mvals, color=colors_list, edgecolor='white', linewidth=0.5)
    for bar, v in zip(bars, mvals):
        ax3.text(v+0.01, bar.get_y()+bar.get_height()/2, f'{v*100:.1f}%',
                 va='center', color='white', fontsize=9)
    ax3.set_xlim(0, 1.15); ax3.set_title('Clinical Metrics', color='white', fontweight='bold')
    ax3.tick_params(colors='white'); ax3.grid(alpha=0.2, axis='x')

    plt.suptitle('Model Evaluation Report', color='white', fontsize=16, fontweight='bold')
    plt.savefig(os.path.join(RESULTS_DIR, 'evaluation_charts.png'), dpi=150, bbox_inches='tight', facecolor='#0d0d0d')
    plt.close()
    print(f"\n[DONE] Charts saved to {RESULTS_DIR}/evaluation_charts.png")


if __name__ == '__main__':
    evaluate()
