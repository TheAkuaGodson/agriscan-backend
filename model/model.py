from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
import numpy as np
import os

# Load the model only once
MODEL_PATH = "model.h5"
model = load_model(MODEL_PATH)

def predict_image(img_path):
    img = image.load_img(img_path, target_size=(224, 224))  # change size based on your model input
    img_array = image.img_to_array(img)
    img_array = np.expand_dims(img_array, axis=0)
    img_array /= 255.0  # normalize if your model was trained that way

    predictions = model.predict(img_array)
    predicted_class = np.argmax(predictions, axis=1)[0]

    return {
        "prediction": int(predicted_class),
        "confidence": float(np.max(predictions))
    }
