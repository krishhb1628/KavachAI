"""
STEP 2: Train the Scam Text Classifier (DistilBERT)
---------------------------------------------------
What this script does:
1. Reads 'scam_dataset.csv' created in Step 1.
2. Downloads a pre-trained AI language model ('distilbert-base-uncased') from Hugging Face.
3. Fine-tunes (trains) it on your 1,000 scam/normal sentences so it learns Indian scam phrases.
4. Saves the trained model into a local folder called './saved_text_model' so Step 4 can use it!

Tip: If your laptop is slow, run this exact file on Google Colab (with T4 GPU turned on),
zip the 'saved_text_model' folder, and download it back to your project folder.
"""

import pandas as pd
from datasets import Dataset
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    TrainingArguments,
    Trainer
)

# 1. Load the CSV dataset using pandas
print("Loading dataset...")
df = pd.read_csv("scam_dataset.csv")

# Convert pandas DataFrame into a Hugging Face Dataset and split 80% train / 20% test
dataset = Dataset.from_pandas(df)
dataset = dataset.train_test_split(test_size=0.2)

# 2. Load the Tokenizer (converts English words into numbers that DistilBERT understands)
model_name = "distilbert-base-uncased"
tokenizer = AutoTokenizer.from_pretrained(model_name)

def tokenize_function(examples):
    # Truncate or pad all sentences to a fixed length of 128 tokens
    return tokenizer(examples["text"], padding="max_length", truncation=True, max_length=128)

print("Tokenizing text...")
tokenized_datasets = dataset.map(tokenize_function, batched=True)

# 3. Load the DistilBERT model with 2 output classes (0 = Normal, 1 = Scam)
print("Downloading/Loading DistilBERT...")
model = AutoModelForSequenceClassification.from_pretrained(model_name, num_labels=2)

# 4. Set up training rules (3 epochs = passes over the dataset 3 times)
training_args = TrainingArguments(
    output_dir="./results",
    num_train_epochs=3,
    per_device_train_batch_size=16,
    per_device_eval_batch_size=16,
    logging_steps=20,
    save_strategy="no"  # Saves disk space during training
)

# 5. Create the Trainer (handles all the complex Deep Learning math automatically)
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=tokenized_datasets["train"],
    eval_dataset=tokenized_datasets["test"],
)

# 6. Start training!
print("Training DistilBERT model...")
trainer.train()

# 7. Save the trained model and tokenizer to a folder for Step 4
save_path = "./saved_text_model"
model.save_pretrained(save_path)
tokenizer.save_pretrained(save_path)
print(f"Done! Model saved to '{save_path}'.")
