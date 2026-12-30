from sklearn.ensemble import RandomForestRegressor
import random

# Training data
X = []
y = []

random.seed(42)

for i in range(1000):

    # Input features
    location_match = random.randint(0, 1)
    quantity_ratio = random.uniform(0, 2)
    hours_left = random.uniform(0, 12)

    # Synthetic suitability score
    score = 0

    if location_match == 1:
        score += 50

    if quantity_ratio >= 1:
        score += 30
    else:
        score += quantity_ratio * 30

    if hours_left <= 2:
        score += 20
    elif hours_left <= 6:
        score += 10

    X.append([
        location_match,
        quantity_ratio,
        hours_left
    ])

    y.append(score)

# Train Random Forest model
model = RandomForestRegressor(
    n_estimators=100,
    random_state=42
)

model.fit(X, y)


# Predict donation suitability
def predict_match(location_match,
                  quantity_ratio,
                  hours_left):

    features = [[
        location_match,
        min(quantity_ratio, 2),
        min(hours_left, 12)
    ]]

    prediction = model.predict(features)[0]

    return round(float(prediction), 1)