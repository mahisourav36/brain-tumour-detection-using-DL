"""
Brain Tumour Detection - CNN Model Training Script
===================================================
Final Year Project
Dataset: Kaggle Brain MRI Images for Brain Tumour Detection
         https://www.kaggle.com/datasets/navoneel/brain-mri-images-for-brain-tumor-detection

Usage:
    python train_model.py
"""

import os
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.metrics import (classification_report, confusion_matrix,
                             roc_curve, auc, accuracy_score)
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import (Conv2D, MaxPooling2D, Dense, Flatten,
                                     Dropout, BatchNormalization, GlobalAveragePooling2D)
from tensorflow.keras.preprocessing.image import ImageDataGenerator, load_img, img_to_array
from tensorflow.keras.callbacks import (EarlyStopping, ModelCheckpoint,
                                        ReduceLROnPlateau)
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.applications import VGG16
import cv2
import json
import warnings
warnings.filterwarnings('ignore')

# ─── Config ────────────────────────────────────────────────────────────────────
IMG_SIZE    = 224
BATCH_SIZE  = 32
EPOCHS      = 30
LEARNING_RATE = 0.0001
DATA_DIR    = "dataset"          # Place your dataset here (yes/no subfolders)
MODEL_PATH  = "models/brain_tumour_cnn.h5"
RESULTS_DIR = "results"
os.makedirs(RESULTS_DIR, exist_ok=True)
os.makedirs("models", exist_ok=True)

# ─── 1. Load & Preprocess Data ─────────────────────────────────────────────────
def load_dataset(data_dir):
    """Load MRI images from dataset folder.
    Expected structure:
        dataset/
            yes/   <- tumour images
            no/    <- non-tumour images
    """
    X, y = [], []
    labels = {"no": 0, "yes": 1}

    for label_name, label_val in labels.items():
        folder = os.path.join(data_dir, label_name)
        if not os.path.exists(folder):
            print(f"[WARNING] Folder not found: {folder}")
            continue
        for fname in os.listdir(folder):
            if fname.lower().endswith(('.jpg', '.jpeg', '.png')):
                path = os.path.join(folder, fname)
                img = cv2.imread(path)
                if img is None:
                    continue
                img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                img = cv2.resize(img, (IMG_SIZE, IMG_SIZE))
                img = img / 255.0  # Normalize
                X.append(img)
                y.append(label_val)

    X = np.array(X, dtype=np.float32)
    y = np.array(y, dtype=np.int32)
    print(f"[INFO] Dataset loaded: {len(X)} images | Tumour: {y.sum()} | No Tumour: {(y==0).sum()}")
    return X, y


# ─── 2. Build CNN Model ─────────────────────────────────────────────────────────
def build_custom_cnn(input_shape=(IMG_SIZE, IMG_SIZE, 3)):
    """Custom CNN architecture for brain tumour detection."""
    model = Sequential([
        # Block 1
        Conv2D(32, (3, 3), activation='relu', padding='same', input_shape=input_shape),
        BatchNormalization(),
        Conv2D(32, (3, 3), activation='relu', padding='same'),
        MaxPooling2D(2, 2),
        Dropout(0.25),

        # Block 2
        Conv2D(64, (3, 3), activation='relu', padding='same'),
        BatchNormalization(),
        Conv2D(64, (3, 3), activation='relu', padding='same'),
        MaxPooling2D(2, 2),
        Dropout(0.25),

        # Block 3
        Conv2D(128, (3, 3), activation='relu', padding='same'),
        BatchNormalization(),
        Conv2D(128, (3, 3), activation='relu', padding='same'),
        MaxPooling2D(2, 2),
        Dropout(0.4),

        # Block 4
        Conv2D(256, (3, 3), activation='relu', padding='same'),
        BatchNormalization(),
        MaxPooling2D(2, 2),
        Dropout(0.4),

        # Classifier
        GlobalAveragePooling2D(),
        Dense(256, activation='relu'),
        BatchNormalization(),
        Dropout(0.5),
        Dense(128, activation='relu'),
        Dropout(0.3),
        Dense(1, activation='sigmoid')
    ], name="BrainTumourCNN")

    return model


def build_transfer_model(input_shape=(IMG_SIZE, IMG_SIZE, 3)):
    """Transfer learning model using VGG16 (higher accuracy)."""
    base = VGG16(weights='imagenet', include_top=False, input_shape=input_shape)
    # Freeze first 15 layers, fine-tune the rest
    for layer in base.layers[:15]:
        layer.trainable = False
    for layer in base.layers[15:]:
        layer.trainable = True

    model = Sequential([
        base,
        GlobalAveragePooling2D(),
        Dense(512, activation='relu'),
        BatchNormalization(),
        Dropout(0.5),
        Dense(256, activation='relu'),
        Dropout(0.3),
        Dense(1, activation='sigmoid')
    ], name="BrainTumourVGG16")

    return model


# ─── 3. Train ──────────────────────────────────────────────────────────────────
def train(use_transfer_learning=True):
    print("\n" + "="*60)
    print("  BRAIN TUMOUR DETECTION - CNN TRAINING")
    print("="*60)

    # Load data
    X, y = load_dataset(DATA_DIR)
    if len(X) == 0:
        print("[ERROR] No images found. Please add dataset to 'dataset/yes' and 'dataset/no' folders.")
        return

    # Split
    X_train, X_temp, y_train, y_temp = train_test_split(X, y, test_size=0.3, random_state=42, stratify=y)
    X_val, X_test, y_val, y_test = train_test_split(X_temp, y_temp, test_size=0.5, random_state=42, stratify=y_temp)

    print(f"[INFO] Train: {len(X_train)} | Val: {len(X_val)} | Test: {len(X_test)}")

    # Augmentation
    datagen = ImageDataGenerator(
        rotation_range=15,
        width_shift_range=0.1,
        height_shift_range=0.1,
        horizontal_flip=True,
        zoom_range=0.1
    )
    datagen.fit(X_train)

    # Build model
    if use_transfer_learning:
        print("[INFO] Using VGG16 Transfer Learning model...")
        model = build_transfer_model()
    else:
        print("[INFO] Using Custom CNN model...")
        model = build_custom_cnn()

    model.compile(
        optimizer=Adam(learning_rate=LEARNING_RATE),
        loss='binary_crossentropy',
        metrics=['accuracy', tf.keras.metrics.AUC(name='auc'),
                 tf.keras.metrics.Precision(name='precision'),
                 tf.keras.metrics.Recall(name='recall')]
    )
    model.summary()

    # Callbacks
    callbacks = [
        EarlyStopping(patience=7, restore_best_weights=True, verbose=1),
        ModelCheckpoint(MODEL_PATH, save_best_only=True, monitor='val_accuracy', verbose=1),
        ReduceLROnPlateau(factor=0.5, patience=3, min_lr=1e-7, verbose=1)
    ]

    # Train
    print("\n[INFO] Starting training...\n")
    history = model.fit(
        datagen.flow(X_train, y_train, batch_size=BATCH_SIZE),
        validation_data=(X_val, y_val),
        epochs=EPOCHS,
        callbacks=callbacks,
        verbose=1
    )

    # Evaluate
    print("\n[INFO] Evaluating on test set...")
    y_pred_prob = model.predict(X_test).flatten()
    y_pred = (y_pred_prob >= 0.5).astype(int)

    acc  = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred, target_names=['No Tumour', 'Tumour'])
    print(f"\nTest Accuracy: {acc*100:.2f}%")
    print("\nClassification Report:\n", report)

    # Save metrics
    metrics = {
        "test_accuracy": round(acc * 100, 2),
        "val_accuracy":  round(max(history.history['val_accuracy']) * 100, 2),
        "model_type":    "VGG16 Transfer" if use_transfer_learning else "Custom CNN",
        "img_size":      IMG_SIZE,
        "epochs_trained": len(history.history['loss'])
    }
    with open(os.path.join(RESULTS_DIR, "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)

    # Plot everything
    plot_results(history, y_test, y_pred, y_pred_prob)
    print(f"\n[DONE] Model saved to: {MODEL_PATH}")
    print(f"[DONE] Graphs saved to: {RESULTS_DIR}/")
    return model, history


# ─── 4. Plots ──────────────────────────────────────────────────────────────────
def plot_results(history, y_test, y_pred, y_pred_prob):
    plt.style.use('dark_background')
    fig = plt.figure(figsize=(20, 16))
    fig.patch.set_facecolor('#0d0d0d')

    colors = {'teal': '#00e5cc', 'coral': '#ff6b6b', 'gold': '#ffd700',
              'purple': '#b388ff', 'grid': '#1a1a2e'}

    # 1. Training & Validation Accuracy
    ax1 = fig.add_subplot(2, 3, 1)
    ax1.set_facecolor(colors['grid'])
    ax1.plot(history.history['accuracy'], color=colors['teal'], lw=2.5, label='Train Acc')
    ax1.plot(history.history['val_accuracy'], color=colors['coral'], lw=2.5, label='Val Acc', linestyle='--')
    ax1.set_title('Model Accuracy', color='white', fontsize=14, fontweight='bold')
    ax1.set_xlabel('Epoch', color='white'); ax1.set_ylabel('Accuracy', color='white')
    ax1.legend(facecolor='#1a1a2e', labelcolor='white')
    ax1.tick_params(colors='white'); ax1.grid(alpha=0.2)

    # 2. Training & Validation Loss
    ax2 = fig.add_subplot(2, 3, 2)
    ax2.set_facecolor(colors['grid'])
    ax2.plot(history.history['loss'], color=colors['teal'], lw=2.5, label='Train Loss')
    ax2.plot(history.history['val_loss'], color=colors['coral'], lw=2.5, label='Val Loss', linestyle='--')
    ax2.set_title('Model Loss', color='white', fontsize=14, fontweight='bold')
    ax2.set_xlabel('Epoch', color='white'); ax2.set_ylabel('Loss', color='white')
    ax2.legend(facecolor='#1a1a2e', labelcolor='white')
    ax2.tick_params(colors='white'); ax2.grid(alpha=0.2)

    # 3. Confusion Matrix
    ax3 = fig.add_subplot(2, 3, 3)
    ax3.set_facecolor(colors['grid'])
    cm = confusion_matrix(y_test, y_pred)
    sns.heatmap(cm, annot=True, fmt='d', cmap='plasma',
                xticklabels=['No Tumour', 'Tumour'],
                yticklabels=['No Tumour', 'Tumour'],
                ax=ax3, linewidths=2)
    ax3.set_title('Confusion Matrix', color='white', fontsize=14, fontweight='bold')
    ax3.tick_params(colors='white')
    ax3.set_xlabel('Predicted', color='white'); ax3.set_ylabel('Actual', color='white')

    # 4. ROC Curve
    ax4 = fig.add_subplot(2, 3, 4)
    ax4.set_facecolor(colors['grid'])
    fpr, tpr, _ = roc_curve(y_test, y_pred_prob)
    roc_auc = auc(fpr, tpr)
    ax4.plot(fpr, tpr, color=colors['gold'], lw=2.5, label=f'AUC = {roc_auc:.3f}')
    ax4.plot([0, 1], [0, 1], color='gray', linestyle='--', lw=1)
    ax4.fill_between(fpr, tpr, alpha=0.15, color=colors['gold'])
    ax4.set_title('ROC Curve', color='white', fontsize=14, fontweight='bold')
    ax4.set_xlabel('False Positive Rate', color='white')
    ax4.set_ylabel('True Positive Rate', color='white')
    ax4.legend(facecolor='#1a1a2e', labelcolor='white')
    ax4.tick_params(colors='white'); ax4.grid(alpha=0.2)

    # 5. Precision & Recall
    ax5 = fig.add_subplot(2, 3, 5)
    ax5.set_facecolor(colors['grid'])
    if 'precision' in history.history:
        ax5.plot(history.history['precision'], color=colors['purple'], lw=2.5, label='Precision')
        ax5.plot(history.history['recall'], color=colors['gold'], lw=2.5, label='Recall')
    ax5.set_title('Precision & Recall', color='white', fontsize=14, fontweight='bold')
    ax5.set_xlabel('Epoch', color='white')
    ax5.legend(facecolor='#1a1a2e', labelcolor='white')
    ax5.tick_params(colors='white'); ax5.grid(alpha=0.2)

    # 6. Metrics Summary Bar
    ax6 = fig.add_subplot(2, 3, 6)
    ax6.set_facecolor(colors['grid'])
    from sklearn.metrics import precision_score, recall_score, f1_score
    metrics_vals = {
        'Accuracy': accuracy_score(y_test, y_pred),
        'Precision': precision_score(y_test, y_pred),
        'Recall': recall_score(y_test, y_pred),
        'F1 Score': f1_score(y_test, y_pred),
        'AUC': roc_auc
    }
    bars = ax6.bar(metrics_vals.keys(), metrics_vals.values(),
                   color=[colors['teal'], colors['coral'], colors['gold'],
                          colors['purple'], '#50fa7b'], edgecolor='white', linewidth=0.5)
    for bar, val in zip(bars, metrics_vals.values()):
        ax6.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                 f'{val:.3f}', ha='center', va='bottom', color='white', fontsize=10)
    ax6.set_title('Performance Metrics', color='white', fontsize=14, fontweight='bold')
    ax6.set_ylim(0, 1.15)
    ax6.tick_params(colors='white'); ax6.grid(alpha=0.2, axis='y')

    plt.suptitle('Brain Tumour Detection — CNN Results', color='white',
                 fontsize=18, fontweight='bold', y=1.01)
    plt.tight_layout()
    plt.savefig(os.path.join(RESULTS_DIR, 'training_results.png'),
                dpi=150, bbox_inches='tight', facecolor='#0d0d0d')
    plt.close()
    print(f"[INFO] Results graph saved.")


# ─── 5. Single Image Prediction ────────────────────────────────────────────────
def predict_single(image_path, model_path=MODEL_PATH):
    """Predict tumour from a single MRI image."""
    model = tf.keras.models.load_model(model_path)
    img = cv2.imread(image_path)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    img = cv2.resize(img, (IMG_SIZE, IMG_SIZE))
    img = img / 255.0
    img = np.expand_dims(img, axis=0)

    prob = model.predict(img)[0][0]
    label = "TUMOUR DETECTED" if prob >= 0.5 else "NO TUMOUR"
    confidence = prob if prob >= 0.5 else 1 - prob

    return {
        "label": label,
        "confidence": round(float(confidence) * 100, 2),
        "probability": round(float(prob) * 100, 2)
    }


if __name__ == "__main__":
    train(use_transfer_learning=True)
