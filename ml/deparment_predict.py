def predict_department(category, description):

    category = category.lower()

    mapping = {
        "roads": "Roads Department",
        "garbage": "Sanitation Department",
        "water supply": "Water Supply Department",
        "electricity": "Electrical Department"
    }

    return mapping.get(
        category,
        "General Administration"
    )