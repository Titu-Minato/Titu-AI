"""
Titu AI — Model trainer.
Reads intents.json, trains a feedforward classifier, and saves the model.
"""
import json
import os
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader

from core.nlp import tokenize, stem, bag_of_words
from core.brain import NeuralNet
import config as cfg


class ChatDataset(Dataset):
    def __init__(self, x_data, y_data):
        self.n_samples = len(x_data)
        self.x_data = x_data
        self.y_data = y_data

    def __getitem__(self, index):
        return self.x_data[index], self.y_data[index]

    def __len__(self):
        return self.n_samples


def train():
    # ── Load intents ──────────────────────────────────────────────
    with open(cfg.INTENTS_FILE, "r", encoding="utf-8") as f:
        intents = json.load(f)

    all_words = []
    tags = []
    xy = []
    ignore_chars = {",", "/", "?", ".", "!", "@", "#", "$"}

    for intent in intents["intents"]:
        tag = intent["tag"]
        tags.append(tag)
        for pattern in intent["pattern"]:
            words = tokenize(pattern)
            all_words.extend(words)
            xy.append((words, tag))

    all_words = sorted(set(stem(w) for w in all_words if w not in ignore_chars))
    tags = sorted(set(tags))

    # ── Prepare training data ─────────────────────────────────────
    x_train, y_train = [], []
    for pattern_sentence, tag in xy:
        bag = bag_of_words(pattern_sentence, all_words)
        x_train.append(bag)
        y_train.append(tags.index(tag))

    x_train = np.array(x_train)
    y_train = np.array(y_train)

    input_size = len(x_train[0])
    output_size = len(tags)

    # ── Train ─────────────────────────────────────────────────────
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dataset = ChatDataset(x_train, y_train)
    loader = DataLoader(dataset, batch_size=cfg.BATCH_SIZE, shuffle=True, num_workers=0)

    model = NeuralNet(input_size, cfg.HIDDEN_SIZE, output_size).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=cfg.LEARNING_RATE)

    print(f"Training Titu AI — {cfg.NUM_EPOCHS} epochs …")
    for epoch in range(cfg.NUM_EPOCHS):
        for words, labels in loader:
            words = words.to(device)
            labels = labels.to(dtype=torch.long).to(device)

            outputs = model(words)
            loss = criterion(outputs, labels)

            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

        if (epoch + 1) % 100 == 0:
            print(f"  Epoch [{epoch + 1}/{cfg.NUM_EPOCHS}], Loss: {loss.item():.4f}")

    print(f"Final loss: {loss.item():.4f}")

    # ── Save ──────────────────────────────────────────────────────
    os.makedirs(os.path.dirname(cfg.MODEL_FILE), exist_ok=True)
    data = {
        "model_state": model.state_dict(),
        "input_size": input_size,
        "hidden_size": cfg.HIDDEN_SIZE,
        "output_size": output_size,
        "all_words": all_words,
        "tags": tags,
    }
    torch.save(data, cfg.MODEL_FILE)
    print(f"  ✓ PyTorch model saved to {cfg.MODEL_FILE}")

    # Also train the smart TF-IDF model
    train_smart()


def train_smart():
    """Train the TF-IDF SmartNLP model from intents.json."""
    from core.smart_nlp import SmartNLP
    SmartNLP.train(
        intents_path=cfg.INTENTS_FILE,
        save_path=cfg.SMART_MODEL_FILE,
    )


if __name__ == "__main__":
    train()
    train_smart()
