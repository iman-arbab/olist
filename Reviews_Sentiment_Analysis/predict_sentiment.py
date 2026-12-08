import os
import sys
import pickle

MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sentiment_model.pkl")

with open(MODEL_PATH, "rb") as f:
    tfidf, model = pickle.load(f)


def get_priority(p):
    if p >= 0.7:
        return "High"
    if p >= 0.35:
        return "Medium"
    return "Low"


def predict(text):
    prob = model.predict_proba(tfidf.transform([text]))[0, 1]
    sentiment = "Dissatisfied" if prob >= 0.5 else "Satisfied"
    print(f"Sentiment: {sentiment} | Prob: {prob:.3f} | Priority: {get_priority(prob)}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        predict(" ".join(sys.argv[1:]))
    else:
        while True:
            txt = input("Text (q to quit): ").strip()
            if txt.lower() == "q":
                break
            if txt:
                predict(txt)
