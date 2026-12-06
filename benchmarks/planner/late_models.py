"""Local CPU inference using only ONNX graphs and a pinned tokenizer."""
from string import punctuation

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

def load_model(root, name):
    folder = root / name
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(folder / "model.onnx", options, providers=["CPUExecutionProvider"])
    return session, Tokenizer.from_file(str(folder / "tokenizer.json"))


def maxsim(query, documents):
    return [(query @ doc.T).max(axis=1).sum().item() for doc in documents]


def rank(scores, depth=5):
    if not np.isfinite(scores).all():
        raise ValueError("ranking scores must be finite")
    return tuple(sorted(range(len(scores)), key=lambda index: -scores[index])[:depth])


class ColBERT:
    QUERY_LENGTH = 32
    DOCUMENT_LENGTH = 300

    def __init__(self, root):
        self.session, self.tokenizer = load_model(root, "colbert")
        self.punctuation_ids = {self.tokenizer.token_to_id(char) for char in punctuation}

    def _ids(self, text, marker, maximum):
        pieces = self.tokenizer.encode(text, add_special_tokens=False).ids[:maximum - 3]
        tokens = ["[CLS]", marker, "[SEP]"]
        start, prefix, end = (self.tokenizer.token_to_id(token) for token in tokens)
        return [start, prefix, *pieces, end]

    def _encode(self, ids, attention):
        input_ids = np.array([ids], dtype=np.int64)
        features = {
            "input_ids": input_ids,
            "attention_mask": np.array([attention], dtype=np.int64),
            "token_type_ids": np.zeros_like(input_ids),
        }
        token_vectors = self.session.run(None, features)[0][0]
        return token_vectors / np.maximum(np.linalg.norm(token_vectors, axis=1, keepdims=True), 1e-12)

    def encode_query(self, query):
        ids = self._ids(query, "[unused0]", self.QUERY_LENGTH)
        pad = self.QUERY_LENGTH - len(ids)
        return self._encode(ids + [self.tokenizer.token_to_id("[MASK]")] * pad,
                            [1] * len(ids) + [0] * pad)

    def encode_document(self, document):
        ids = self._ids(document, "[unused1]", self.DOCUMENT_LENGTH)
        vectors = self._encode(ids, [1] * len(ids))
        return vectors[[token not in self.punctuation_ids for token in ids]]

    def encode_documents(self, documents):
        return [self.encode_document(document) for document in documents]

    def score(self, query, document_vectors):
        return maxsim(self.encode_query(query), document_vectors)


class CrossEncoder:
    def __init__(self, root):
        self.session, self.tokenizer = load_model(root, "cross_encoder")
        self.tokenizer.enable_truncation(max_length=512)
        self.tokenizer.enable_padding()

    def score(self, query, documents):
        pairs = self.tokenizer.encode_batch([(query, document) for document in documents])
        features = {
            "input_ids": np.array([pair.ids for pair in pairs], dtype=np.int64),
            "attention_mask": np.array([pair.attention_mask for pair in pairs], dtype=np.int64),
            "token_type_ids": np.array([pair.type_ids for pair in pairs], dtype=np.int64),
        }
        return self.session.run(None, features)[0][:, 0].tolist()
