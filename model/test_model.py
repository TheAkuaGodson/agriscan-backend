import tensorflow as tf

try:
    model = tf.keras.models.load_model("model/model.h5")
    print("✅ Model loaded successfully!")
except Exception as e:
    print("❌ Failed to load model:", e)
