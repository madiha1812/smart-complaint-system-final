import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.metrics import accuracy_score

# Load dataset
df = pd.read_csv("dataset/complaint_dataset.csv")

# Features and labels
X = df["complaint_text"]
y = df["priority"]

# Split
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42
)

# TF-IDF
vectorizer = TfidfVectorizer()

X_train_vec = vectorizer.fit_transform(X_train)
X_test_vec = vectorizer.transform(X_test)

# Model
model = MultinomialNB()

model.fit(
    X_train_vec,
    y_train
)

# Prediction
predictions = model.predict(X_test_vec)

accuracy = accuracy_score(
    y_test,
    predictions
)

print("Accuracy:", accuracy)

# Save files
joblib.dump(
    model,
    "ml/complaint_model.pkl"
)

joblib.dump(
    vectorizer,
    "ml/vectorizer.pkl"
)

print("Model Saved!")