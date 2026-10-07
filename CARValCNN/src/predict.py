# src/predict.py


import numpy as np
import matplotlib.pyplot as plt
import tensorflow as tf
from tensorflow.keras import layers, Model
from tensorflow.keras.applications import EfficientNetB3
from tensorflow.keras.preprocessing.image import ImageDataGenerator, load_img, img_to_array
from pathlib import Path


IMAGE_PATH = Path("C:/Users/Eduard/Desktop/nn/test2.jpg")


WEIGHTS_PATH = Path("C:/Users/Eduard/Desktop/nn/models/model_b3_local_weights.weights.h5")
DATA_DIR     = Path("C:/Users/Eduard/Desktop/nn/data/train")
IMG_SIZE     = 300
BATCH_SIZE   = 24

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
gen = datagen.flow_from_directory(
    DATA_DIR, target_size=(IMG_SIZE, IMG_SIZE),
    batch_size=BATCH_SIZE, class_mode="categorical",
    subset="validation", shuffle=False, seed=42,
)
class_names = list(gen.class_indices.keys())


print("Loading model...")
model = build_model(num_classes=len(class_names))
model.load_weights(WEIGHTS_PATH)
print("Model loaded!\n")


img = load_img(IMAGE_PATH, target_size=(IMG_SIZE, IMG_SIZE))
img_array = tf.keras.applications.efficientnet.preprocess_input(
    np.expand_dims(img_to_array(img), axis=0)
)
pred_probs  = model.predict(img_array, verbose=0)[0]
top5_idx    = np.argsort(pred_probs)[-5:][::-1]
top5_names  = [class_names[i] for i in top5_idx]
top5_scores = [pred_probs[i] * 100 for i in top5_idx]


print("=" * 55)
print("           TOP 5 PREDICTIONS")
print("=" * 55)
for i, (name, score) in enumerate(zip(top5_names, top5_scores)):
    print(f"  {i+1}. {name:<45} {score:.1f}%")
print("=" * 55)


plt.figure(figsize=(6, 6))
plt.imshow(img)
plt.axis("off")
plt.title(f"1st: {top5_names[0]}\n({top5_scores[0]:.1f}% confidence)", fontsize=10)
plt.tight_layout()
plt.show()