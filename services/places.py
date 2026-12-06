# In services/places.py:

def classify_restaurant(
    name,
    primary_type,
    types,
    editorial_summary="",
    reviews_text="",
    query_intent=None,
    serves_breakfast=False,
    serves_brunch=False,
    serves_dinner=True,
    serves_beer=False
):
    evidence = Counter()

    # 1. Check ML Model First
    ml_cuisine, ml_conf = predict_from_learned_rules(
        name, primary_type, types, summary=editorial_summary, reviews_text=reviews_text
    )
    if ml_cuisine:
        # Scale ML evidence proportionally to its confidence (up to 12.0)
        evidence[ml_cuisine] += ml_conf * 12.0

    # 2. Score Restaurant Name (Weight: 10.0)
    evidence.update(score_text(name, field_multiplier=10.0))

    # 3. Score Google Primary Type (Weight: 8.0)
    primary_clean = (primary_type or "").lower()
    if primary_clean in GOOGLE_TYPE_TO_CUISINE:
        evidence[GOOGLE_TYPE_TO_CUISINE[primary_clean]] += 8.0

    for t in (types or []):
        t_clean = t.lower()
        if t_clean in GOOGLE_TYPE_TO_CUISINE:
            evidence[GOOGLE_TYPE_TO_CUISINE[t_clean]] += 4.0

    # 4. Score Google Editorial Summary (Weight: 4.0)
    if editorial_summary and editorial_summary.lower() != "nan":
        evidence.update(score_text(editorial_summary, field_multiplier=4.0))

    # 5. Score Customer Reviews (Weight: 1.0)
    if reviews_text:
        evidence.update(score_text(reviews_text, field_multiplier=1.0))

    # 6. Search Provenance Boost (Weight: 6.0)
    if query_intent:
        evidence[query_intent] += 6.0

    # Determine Top Scoring Cuisine
    if evidence:
        top_cuisine, top_score = evidence.most_common(1)[0]
        cuisine = top_cuisine if top_score >= 4.0 else "American"
    else:
        cuisine = "American"

    # ... remaining dish / meal extraction logic ...
