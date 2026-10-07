# src/evaluate_local.py

import numpy as np
import matplotlib.pyplot as plt
import tensorflow as tf
from tensorflow.keras import layers, Model
from tensorflow.keras.applications import EfficientNetB3
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from sklearn.metrics import confusion_matrix
import seaborn as sns
import json
from pathlib import Path


WEIGHTS_PATH = Path("C:/Users/Eduard/Desktop/nn/models/model_b3_local_weights.weights.h5")
DATA_DIR     = Path("C:/Users/Eduard/Desktop/nn/data/train")
PLOTS_DIR    = Path("C:/Users/Eduard/Desktop/nn/outputs/plots")
HISTORY_PATH = PLOTS_DIR / "training_history.json"
PLOTS_DIR.mkdir(parents=True, exist_ok=True)


IMG_SIZE   = 300
BATCH_SIZE = 24


print("Plotting training history...")

with open(HISTORY_PATH, 'r') as f:
    history = json.load(f)

epochs = range(1, len(history['accuracy']) + 1)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

ax1.plot(epochs, history['accuracy'], 'b-o', label='Train Accuracy')
ax1.plot(epochs, history['val_accuracy'], 'r-o', label='Val Accuracy')
ax1.set_title('Model Accuracy')
ax1.set_xlabel('Epoch')
ax1.set_ylabel('Accuracy')
ax1.legend()
ax1.grid(True)

ax2.plot(epochs, history['loss'], 'b-o', label='Train Loss')
ax2.plot(epochs, history['val_loss'], 'r-o', label='Val Loss')
ax2.set_title('Model Loss')
ax2.set_xlabel('Epoch')
ax2.set_ylabel('Loss')
ax2.legend()
ax2.grid(True)

plt.tight_layout()
plt.savefig(PLOTS_DIR / 'training_history.png', dpi=150)
plt.show()
print("Training history saved!")


def build_model(num_classes, img_size=IMG_SIZE):
    base = EfficientNetB3(include_top=False, weights="imagenet", input_shape=(img_size, img_size, 3))
    base.trainable = False
    inputs = tf.keras.Input(shape=(img_size, img_size, 3))
    x = base(inputs, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.BatchNormalization()(x)
    x = layers.Dense(512, activation="relu")(x)
    x = layers.Dropout(0.4)(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.Dropout(0.3)(x)
    outputs = layers.Dense(num_classes, activation="softmax", dtype="float32")(x)
    return Model(inputs, outputs)


datagen = ImageDataGenerator(
    validation_split       = 0.2,
    preprocessing_function = tf.keras.applications.efficientnet.preprocess_input,
)

val_gen = datagen.flow_from_directory(
    DATA_DIR, target_size=(IMG_SIZE, IMG_SIZE),
    batch_size=BATCH_SIZE, class_mode="categorical",
    subset="validation", shuffle=False, seed=42,
)

class_names = list(val_gen.class_indices.keys())
NUM_CLASSES = len(class_names)

print(f"Loading model with {NUM_CLASSES} classes...")
model = build_model(NUM_CLASSES)
model.load_weights(WEIGHTS_PATH)
print("Model loaded!")


print("Running predictions...")
y_pred_probs = model.predict(val_gen, verbose=1)
y_pred = np.argmax(y_pred_probs, axis=1)
y_true = val_gen.classes

top1_acc = np.mean(y_pred == y_true)
top5_acc = np.mean([y_true[i] in np.argsort(y_pred_probs[i])[-5:] for i in range(len(y_true))])
print(f"\nTop-1 Accuracy: {top1_acc*100:.2f}%")
print(f"Top-5 Accuracy: {top5_acc*100:.2f}%")


print("Generating confusion matrix...")

# Get top 20 most common classes
top20_idx = np.argsort(np.bincount(y_true))[-20:]
mask = np.isin(y_true, top20_idx)
y_true_top20 = y_true[mask]
y_pred_top20 = y_pred[mask]

# Remap to 0-19
mapping = {old: new for new, old in enumerate(top20_idx)}
y_true_mapped = np.array([mapping[y] for y in y_true_top20])
y_pred_mapped = np.array([mapping.get(y, -1) for y in y_pred_top20])

valid = y_pred_mapped != -1
y_true_mapped = y_true_mapped[valid]
y_pred_mapped = y_pred_mapped[valid]

top20_names = [class_names[i].split(" ", 1)[-1] for i in top20_idx]
cm = confusion_matrix(y_true_mapped, y_pred_mapped)

plt.figure(figsize=(16, 14))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
            xticklabels=top20_names,
            yticklabels=top20_names)
plt.title('Confusion Matrix (Top 20 Classes)')
plt.xlabel('Predicted')
plt.ylabel('True')
plt.xticks(rotation=45, ha='right', fontsize=8)
plt.yticks(rotation=0, fontsize=8)
plt.tight_layout()
plt.savefig(PLOTS_DIR / 'confusion_matrix.png', dpi=150)
plt.show()
print("Confusion matrix saved!")

print(f"\nFinal Results:")
print(f"  Top-1 Accuracy: {top1_acc*100:.2f}%")
print(f"  Top-5 Accuracy: {top5_acc*100:.2f}%")