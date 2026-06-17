# 🧠 Brain Tumour Detection Using AI & Machine Learning
### Final Year Project — CNN + Flask Web Application

---

## 📁 Project Structure

```
brain_tumour_detection/
├── train_model.py          ← CNN model training (VGG16 Transfer Learning)
├── app.py                  ← Flask web application
├── evaluate.py             ← Detailed evaluation & clinical metrics
├── download_dataset.py     ← Kaggle dataset auto-downloader
├── requirements.txt        ← Python dependencies
├── templates/
│   └── index.html          ← Web UI (dark medical theme)
├── models/
│   └── brain_tumour_cnn.h5 ← Saved model (generated after training)
├── dataset/
│   ├── yes/                ← Place tumour MRI images here
│   └── no/                 ← Place normal MRI images here
├── results/
│   ├── training_results.png
│   ├── evaluation_charts.png
│   └── metrics.json
└── static/uploads/         ← User-uploaded images (auto-created)
```

---

## ⚙️ Setup & Run

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Download Dataset
**Option A — Automatic (Kaggle API):**
```bash
# Place kaggle.json in ~/.kaggle/  (get from kaggle.com → Settings → API)
python download_dataset.py
```

**Option B — Manual:**
1. Download from: https://www.kaggle.com/datasets/navoneel/brain-mri-images-for-brain-tumor-detection
2. Extract and place images in `dataset/yes/` and `dataset/no/`

### 3. Train the Model
```bash
python train_model.py
```
This will:
- Train the VGG16 CNN with transfer learning
- Save the best model to `models/brain_tumour_cnn.h5`
- Generate performance charts in `results/`

### 4. (Optional) Run Evaluation
```bash
python evaluate.py
```

### 5. Start the Web Application
```bash
python app.py
```
Open: **http://localhost:5000**

---

## 🧪 How the Model Works

```
MRI Image Input
      ↓
Image Preprocessing (resize 224x224, normalize)
      ↓
VGG16 Feature Extractor (ImageNet pretrained)
      ↓
Custom Classification Head (Dense → Dropout → Sigmoid)
      ↓
Binary Prediction: Tumour / No Tumour
      ↓
Grad-CAM Heatmap (explainability overlay)
```

---

## 📊 Expected Results

| Metric      | Expected Value |
|-------------|---------------|
| Accuracy    | ≥ 92%         |
| Sensitivity | ≥ 93%         |
| Specificity | ≥ 90%         |
| ROC-AUC     | ≥ 0.96        |
| F1 Score    | ≥ 0.92        |

---

## 🌐 Web App Features

- Upload MRI scan (PNG/JPG)
- Real-time CNN prediction
- Confidence score + risk level
- **Grad-CAM heatmap** — shows what the model looked at
- Training performance charts embedded in UI
- Inference time display

---

## 📚 Dataset

**Kaggle: Brain MRI Images for Brain Tumor Detection**  
Link: https://www.kaggle.com/datasets/navoneel/brain-mri-images-for-brain-tumor-detection  
253 images | 155 tumour | 98 normal

---

## ⚠️ Disclaimer

This system is for **educational and research purposes only**.  
It is not a certified medical device and must not be used for clinical diagnosis without professional medical supervision.

---

## 🛠️ Tech Stack

`Python` · `TensorFlow/Keras` · `VGG16` · `OpenCV` · `Flask` · `Scikit-learn` · `Matplotlib` · `Seaborn`
