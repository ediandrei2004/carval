# src/train_local.py


import tensorflow as tf
from tensorflow.keras import layers, Model
from tensorflow.keras.applications import EfficientNetB3
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


DATA_DIR   = Path("/nn_data/train")
MODELS_DIR = Path("/workspace/models")
PLOTS_DIR  = Path("/workspace/outputs/plots")
MODELS_DIR.mkdir(parents=True, exist_ok=True)
PLOTS_DIR.mkdir(parents=True, exist_ok=True)


IMG_SIZE   = 300  # B3 native size
BATCH_SIZE = 24   # smaller batch for 300px images


datagen = ImageDataGenerator(
    validation_split       = 0.2,
    rotation_range         = 15,
    width_shift_range      = 0.1,
    height_shift_range     = 0.1,
    horizontal_flip        = True,
    zoom_range             = 0.1,
    brightness_range       = [0.8, 1.2],
    preprocessing_function = tf.keras.applications.efficientnet.preprocess_input,
)

train_gen = datagen.flow_from_directory(
    DATA_DIR, target_size=(IMG_SIZE, IMG_SIZE),
    batch_size=BATCH_SIZE, class_mode="categorical",
    subset="training", shuffle=True, seed=42,
)

val_gen = datagen.flow_from_directory(
    DATA_DIR, target_size=(IMG_SIZE, IMG_SIZE),
    batch_size=BATCH_SIZE, class_mode="categorical",
    subset="validation", shuffle=False, seed=42,
)

NUM_CLASSES = train_gen.num_classes
print(f"Classes: {NUM_CLASSES} | Train: {train_gen.samples} | Val: {val_gen.samples}")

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

model = build_model(NUM_CLASSES)

model.compile(
    optimizer=tf.keras.optimizers.Adam(1e-3),
    loss=tf.keras.losses.CategoricalCrossentropy(label_smoothing=0.1),
    metrics=["accuracy"]
)


history = model.fit(
    train_gen, epochs=40, validation_data=val_gen,
    callbacks=[
        tf.keras.callbacks.ModelCheckpoint(
            str(MODELS_DIR / "best_model_b3_local.keras"),
            save_best_only=True, monitor="val_accuracy", verbose=1
        ),
        tf.keras.callbacks.EarlyStopping(monitor="val_accuracy", patience=8, verbose=1),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_accuracy", factor=0.5, patience=3,
            min_delta=0.01, verbose=1, min_lr=1e-7
        ),
    ]
)

best_acc = max(history.history['val_accuracy'])
print(f"\nBest val_accuracy: {best_acc*100:.2f}%")


model.save_weights(str(MODELS_DIR / "model_b3_local_weights.weights.h5"))
print("Weights saved!")


history_data = {
    'accuracy':     history.history['accuracy'],
    'val_accuracy': history.history['val_accuracy'],
    'loss':         history.history['loss'],
    'val_loss':     history.history['val_loss'],
}
with open(str(PLOTS_DIR / 'training_history.json'), 'w') as f:
    json.dump(history_data, f)
print("History saved!")


epochs_range = range(1, len(history.history['accuracy']) + 1)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

ax1.plot(epochs_range, history.history['accuracy'], 'b-o', label='Train')
ax1.plot(epochs_range, history.history['val_accuracy'], 'r-o', label='Val')
ax1.set_title('Model Accuracy')
ax1.set_xlabel('Epoch')
ax1.set_ylabel('Accuracy')
ax1.legend()
ax1.grid(True)

ax2.plot(epochs_range, history.history['loss'], 'b-o', label='Train')
ax2.plot(epochs_range, history.history['val_loss'], 'r-o', label='Val')
ax2.set_title('Model Loss')
ax2.set_xlabel('Epoch')
ax2.set_ylabel('Loss')
ax2.legend()
ax2.grid(True)

plt.tight_layout()
plt.savefig(str(PLOTS_DIR / 'training_history_local.png'), dpi=150)
print("Plot saved!")