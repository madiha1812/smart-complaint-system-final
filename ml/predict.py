import joblib

model = joblib.load("ml/complaint_model.pkl")
vectorizer = joblib.load("ml/vectorizer.pkl")


def predict_priority_ml(text):

    text_vector = vectorizer.transform([text])

    prediction = model.predict(text_vector)

    return prediction[0]