from pathlib import Path

from gensim.models import KeyedVectors
from huggingface_hub import hf_hub_download
from safetensors.numpy import load_file

# Change to 300d to pick the bigger model
REPO = "nilc-nlp/word2vec-skip-gram-50d"
OUT = Path("models/w2v.kv")

emb_path = hf_hub_download(REPO, "embeddings.safetensors")
vocab_path = hf_hub_download(REPO, "vocab.txt")

vectors = load_file(emb_path)["embeddings"]
with open(vocab_path, encoding="utf-8") as f:
    vocab = [line.strip() for line in f]

assert len(vocab) == vectors.shape[0], (len(vocab), vectors.shape)

kv = KeyedVectors(vector_size=vectors.shape[1])
kv.add_vectors(vocab, vectors)

OUT.parent.mkdir(exist_ok=True)
kv.save(str(OUT))
print(f"Salvo em {OUT}: {len(kv)} palavras, {kv.vector_size} dimensões")