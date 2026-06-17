"""
Dataset Setup Helper
====================
Downloads the Brain MRI dataset from Kaggle automatically.

Prerequisites:
    pip install kaggle
    Place your kaggle.json API token in ~/.kaggle/kaggle.json
    (Get it from: https://www.kaggle.com/settings → API → Create New Token)

Usage:
    python download_dataset.py
"""

import os, subprocess, sys, zipfile, shutil

DATASET = "navoneel/brain-mri-images-for-brain-tumor-detection"
DEST    = "dataset"

def download_kaggle():
    print("[INFO] Checking for kaggle CLI...")
    try:
        subprocess.run(["kaggle", "--version"], check=True, capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("[INFO] Installing kaggle CLI...")
        subprocess.run([sys.executable, "-m", "pip", "install", "kaggle", "-q"], check=True)

    token = os.path.expanduser("~/.kaggle/kaggle.json")
    if not os.path.exists(token):
        print("\n[ERROR] kaggle.json not found.")
        print("  1. Go to https://www.kaggle.com/settings")
        print("  2. API → Create New Token → download kaggle.json")
        print(f"  3. Place it at: {token}")
        sys.exit(1)
    os.chmod(token, 0o600)

    print(f"[INFO] Downloading dataset: {DATASET}")
    os.makedirs(DEST, exist_ok=True)
    subprocess.run(["kaggle", "datasets", "download", "-d", DATASET, "-p", DEST], check=True)

    # Unzip
    zip_path = os.path.join(DEST, os.path.basename(DATASET.split("/")[1]) + ".zip")
    zips = [f for f in os.listdir(DEST) if f.endswith('.zip')]
    if zips:
        with zipfile.ZipFile(os.path.join(DEST, zips[0]), 'r') as z:
            z.extractall(DEST)
        os.remove(os.path.join(DEST, zips[0]))
        print("[INFO] Dataset extracted.")

    # Normalise folder names to yes / no
    for name in os.listdir(DEST):
        path = os.path.join(DEST, name)
        if os.path.isdir(path):
            lower = name.lower()
            if lower in ('yes', 'tumor', 'tumour', 'brain_tumor', 'brain_tumour'):
                shutil.move(path, os.path.join(DEST, 'yes'))
            elif lower in ('no', 'normal', 'notumor', 'no_tumor'):
                shutil.move(path, os.path.join(DEST, 'no'))

    # Summary
    for cls in ('yes', 'no'):
        folder = os.path.join(DEST, cls)
        if os.path.exists(folder):
            count = len([f for f in os.listdir(folder) if f.lower().endswith(('.jpg','.jpeg','.png'))])
            label = "Tumour" if cls == "yes" else "No Tumour"
            print(f"  {label}: {count} images")

    print("\n[DONE] Dataset ready. Now run:  python train_model.py")


def manual_instructions():
    print("""
Manual Dataset Setup (if Kaggle download fails)
================================================
1. Go to: https://www.kaggle.com/datasets/navoneel/brain-mri-images-for-brain-tumor-detection
2. Download and unzip the dataset
3. Create this folder structure in your project:

    dataset/
        yes/      ← MRI images WITH tumour
        no/       ← MRI images WITHOUT tumour

4. Run:  python train_model.py
""")


if __name__ == "__main__":
    if "--manual" in sys.argv:
        manual_instructions()
    else:
        try:
            download_kaggle()
        except Exception as e:
            print(f"\n[ERROR] {e}")
            manual_instructions()
