import random
import json
import torch
from brain import NeuralNet
from NeuralNetwork import bag_of_words, tokenize

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
with open("intents.json", 'r') as json_data:
    intents = json.load(json_data)

FILE = "Traindata.pth"
data = torch.load(FILE)

input_size = data["input_size"]
hidden_size = data["hidden_size"]
output_size = data["output_size"]
all_words = data["all_words"]
tags = data["tags"]
model_state = data["model_state"]

model = NeuralNet(input_size, hidden_size, output_size).to(device)
model.load_state_dict(model_state)
model.eval()

Name = "Titu"
from speak import Listen, Say
from features import execution
from features import execute


def Main():
    sentence = Listen()
    result = str(sentence)

    if sentence == "Bye":
        exit()

    sentence = tokenize(sentence)
    X = bag_of_words(sentence, all_words)
    X = X.reshape(1, X.shape[0])
    X = torch.from_numpy(X).to(device)

    output = model(X)

    _, predicted = torch.max(output, dim=1)  # tags made
    tag = tags[predicted.item()]  # tags made

    probs = torch.softmax(output, dim=1)
    prob = probs[0][predicted.item()]

    if prob.item() > 0.99:
        for intent in intents['intents']:
            if tag == intent["tag"]:
                reply = random.choice(intent["responses"])

                if "Time" in reply:
                    execution(reply)
                elif "Date" in reply:
                    execution(reply)
                elif "Day" in reply:
                    execution(reply)
                # elif "Wikipedia" in reply:
                #   execute(reply,sentence)
                # elif "Google" in reply:
                # +
                # execute(reply,result)
                else:
                    Say(reply)


while True:
    Main()
