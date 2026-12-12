import functools

import torch
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
)

from core.constants import (
    DANGEROUS_LABEL_INDEX,
    NON_TOXIC_LABEL_INDEX,
    TOXICITY_MODEL_NAME,
    TOXICITY_THRESHOLD,
)


@functools.cache
def load_model():
    """Загрузить токенизатор и модель при первом обращении."""
    tokenizer = AutoTokenizer.from_pretrained(TOXICITY_MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(
        TOXICITY_MODEL_NAME
    )
    model.eval()
    return tokenizer, model


def get_toxicity_score(text: str) -> float:
    """Вернуть оценку токсичности от 0 до 1."""
    tokenizer, model = load_model()
    with torch.inference_mode():
        inputs = tokenizer(
            text,
            return_tensors='pt',
            truncation=True,
            padding=True,
        )
        outputs = model(**inputs)
        proba = torch.sigmoid(outputs.logits).cpu().numpy()[0]
        score = 1 - (
            proba[NON_TOXIC_LABEL_INDEX] * (1 - proba[DANGEROUS_LABEL_INDEX])
        )
        return float(score)


def is_toxic(text: str) -> bool:
    """Определить, достигла ли оценка заданного порога."""
    return get_toxicity_score(text) >= TOXICITY_THRESHOLD
