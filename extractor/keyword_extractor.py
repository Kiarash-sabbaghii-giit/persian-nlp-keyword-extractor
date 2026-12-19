import os
import re
import pickle
import numpy as np
import torch
from django.conf import settings
from transformers import AutoTokenizer, AutoModelForTokenClassification

MODELS_DIR = settings.MODELS_DIR
BERT_DIR = settings.BERT_DIR
BERT_MAX_LEN = settings.BERT_MAX_LEN
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')


def load_stopwords():
    path = os.path.join(MODELS_DIR, 'persian_stopwords.txt')
    words = set()
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                w = line.strip()
                if w:
                    words.add(w)
    extra = {
        'و', 'در', 'به', 'از', 'که', 'این', 'آن', 'را', 'با',
        'برای', 'تا', 'هم', 'یا', 'بر', 'است', 'بود', 'شد', 'می', 'نمی'
    }
    words.update(extra)
    return words


STOPWORDS = load_stopwords()


def fast_normalize(text):
    text = text.replace('ي', 'ی').replace('ك', 'ک').replace('ة', 'ه')
    text = re.sub(r'[^\w\s\u0600-\u06FF]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def tokenize_text(text):
    text = fast_normalize(text)
    return [w for w in text.split() if w not in STOPWORDS and len(w) > 1]


print('Loading ParsBERT model...')
tokenizer = AutoTokenizer.from_pretrained(str(BERT_DIR))
model_bert = AutoModelForTokenClassification.from_pretrained(str(BERT_DIR)).to(DEVICE)
model_bert.eval()
print(f'ParsBERT loaded on {DEVICE}')


def encode_for_bert(tokens):
    input_ids = [tokenizer.cls_token_id]
    word_ids = [-1]

    for word_idx, word in enumerate(tokens):
        subwords = tokenizer.tokenize(word)
        sub_ids = tokenizer.convert_tokens_to_ids(subwords)
        for sid in sub_ids:
            input_ids.append(sid)
            word_ids.append(word_idx)
        if len(input_ids) >= BERT_MAX_LEN - 1:
            break

    input_ids.append(tokenizer.sep_token_id)
    word_ids.append(-1)

    pad_len = BERT_MAX_LEN - len(input_ids)
    input_ids += [tokenizer.pad_token_id] * pad_len
    word_ids += [-1] * pad_len

    return input_ids[:BERT_MAX_LEN], word_ids[:BERT_MAX_LEN]


def extract_keywords(text, top_n=None, threshold=None):
    if top_n is None:
        top_n = settings.DEFAULT_TOP_N
    if threshold is None:
        threshold = settings.DEFAULT_THRESHOLD

    tokens = tokenize_text(text)
    if not tokens:
        return []

    ids, wids = encode_for_bert(tokens)
    input_ids = torch.tensor([ids]).to(DEVICE)

    with torch.no_grad():
        logits = model_bert(input_ids=input_ids).logits

    probs = torch.softmax(logits, -1)[0, :, 1].cpu().numpy()

    word_scores = {}
    for i, w_id in enumerate(wids):
        if w_id >= 0 and w_id < len(tokens):
            word_scores.setdefault(tokens[w_id], []).append(probs[i])

    final = []
    for w, sc in word_scores.items():
        mean_score = float(np.mean(sc))
        if mean_score > threshold:
            final.append((w, round(mean_score * 100, 1)))

    final.sort(key=lambda x: -x[1])
    return final[:top_n]