"""
Brain Tumour Detection - Flask Web Application
===============================================
Run with:  python app.py
Then open: http://localhost:5000
"""

import os, json, time
from flask import Flask, request, render_template, jsonify
import numpy as np
import cv2
import tensorflow as tf
from werkzeug.utils import secure_filename
from datetime import datetime

app = Flask(__name__)
app.config['UPLOAD_FOLDER']   = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024   # 16 MB
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
IMG_SIZE   = 224
MODEL_PATH = 'models/brain_tumour_cnn.h5'

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ─── Load model once at startup ────────────────────────────────────────────────
model = None
def load_model():
    global model
    if os.path.exists(MODEL_PATH):
        model = tf.keras.models.load_model(MODEL_PATH)
        print("[INFO] Model loaded successfully.")
    else:
        print(f"[WARNING] Model not found at {MODEL_PATH}. Run train_model.py first.")

# ─── Helpers ───────────────────────────────────────────────────────────────────
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def preprocess_image(path):
    img = cv2.imread(path)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    img = cv2.resize(img, (IMG_SIZE, IMG_SIZE))
    img = img / 255.0
    return np.expand_dims(img.astype(np.float32), axis=0)

def get_grad_cam(img_array, model, last_conv_layer='block5_conv3'):
    """Generate Grad-CAM heatmap for explainability."""
    try:
        grad_model = tf.keras.models.Model(
            inputs=model.inputs,
            outputs=[model.get_layer(last_conv_layer).output, model.output]
        )
        with tf.GradientTape() as tape:
            conv_out, preds = grad_model(img_array)
            pred_index = tf.argmax(preds[0])
            class_channel = preds[:, 0]
        grads = tape.gradient(class_channel, conv_out)
        pooled = tf.reduce_mean(grads, axis=(0, 1, 2))
        conv_out = conv_out[0]
        heatmap = conv_out @ pooled[..., tf.newaxis]
        heatmap = tf.squeeze(heatmap)
        heatmap = tf.maximum(heatmap, 0) / (tf.math.reduce_max(heatmap) + 1e-8)
        return heatmap.numpy()
    except Exception:
        return None

def overlay_heatmap(original_path, heatmap):
    """Overlay Grad-CAM heatmap onto original image."""
    img = cv2.imread(original_path)
    img = cv2.resize(img, (IMG_SIZE, IMG_SIZE))
    heatmap_resized = cv2.resize(heatmap, (IMG_SIZE, IMG_SIZE))
    heatmap_uint8 = np.uint8(255 * heatmap_resized)
    heatmap_colored = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
    superimposed = cv2.addWeighted(img, 0.6, heatmap_colored, 0.4, 0)
    return superimposed

# ─── Routes ────────────────────────────────────────────────────────────────────
@app.route('/')
def index():
    metrics = {}
    metrics_path = 'results/metrics.json'
    if os.path.exists(metrics_path):
        with open(metrics_path) as f:
            metrics = json.load(f)
    return render_template('index.html', metrics=metrics)

@app.route('/predict', methods=['POST'])
def predict():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']
    if not file or not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file. Use PNG or JPG.'}), 400

    if model is None:
        # Demo mode — return a mock result if model not trained yet
        return jsonify({
            'label': 'NO MODEL',
            'confidence': 0,
            'probability': 0,
            'demo_mode': True,
            'message': 'Model not trained yet. Run train_model.py first.'
        })

    timestamp  = str(int(time.time()))
    filename   = secure_filename(f"{timestamp}_{file.filename}")
    filepath   = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    # Preprocess & predict
    img_array  = preprocess_image(filepath)
    start      = time.time()
    prob       = float(model.predict(img_array)[0][0])
    infer_time = round((time.time() - start) * 1000, 1)   # ms

    label      = "TUMOUR DETECTED" if prob >= 0.5 else "NO TUMOUR DETECTED"
    confidence = prob if prob >= 0.5 else 1 - prob
    risk_level = ("HIGH" if prob > 0.75 else "MEDIUM" if prob > 0.5 else
                  "LOW"  if prob > 0.25 else "VERY LOW")

    # Grad-CAM
    heatmap_url = None
    heatmap = get_grad_cam(img_array, model)
    if heatmap is not None:
        overlay    = overlay_heatmap(filepath, heatmap)
        hmap_name  = f"heatmap_{timestamp}.jpg"
        hmap_path  = os.path.join(app.config['UPLOAD_FOLDER'], hmap_name)
        cv2.imwrite(hmap_path, overlay)
        heatmap_url = f"/static/uploads/{hmap_name}"

    return jsonify({
        'label':        label,
        'confidence':   round(confidence * 100, 2),
        'probability':  round(prob * 100, 2),
        'risk_level':   risk_level,
        'infer_time':   infer_time,
        'image_url':    f"/static/uploads/{filename}",
        'heatmap_url':  heatmap_url,
        'timestamp':    datetime.now().strftime("%d %b %Y, %H:%M:%S"),
        'tumour':       prob >= 0.5
    })

@app.route('/results_image')
def results_image():
    path = 'results/training_results.png'
    if os.path.exists(path):
        from flask import send_file
        return send_file(path, mimetype='image/png')
    return "Not found", 404

if __name__ == '__main__':
    load_model()
    app.run(debug=True, host='0.0.0.0', port=5000)
