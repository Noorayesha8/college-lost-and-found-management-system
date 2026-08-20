from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def calculate_match_score(lost_item, found_item):

    reasons = []

    texts = [
        lost_item.description,
        found_item.description
    ]

    vectorizer = TfidfVectorizer(stop_words="english")

    vectors = vectorizer.fit_transform(texts)

    similarity = cosine_similarity(vectors[0], vectors[1])[0][0]

    score = similarity * 70

    # Category
    if lost_item.category.lower() == found_item.category.lower():
        score += 15
        reasons.append("Same category")

    # Location
    if lost_item.location.lower() == found_item.location.lower():
        score += 10
        reasons.append("Same location")

    # Item name
    if lost_item.item_name.lower() == found_item.item_name.lower():
        score += 5
        reasons.append("Same item name")

    return round(min(score, 100), 2), reasons