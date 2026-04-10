import os
from pathlib import Path

from datasets import load_dataset
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    DataCollatorWithPadding,
    Trainer,
    TrainingArguments,
)


PROJECT_DIR = Path(__file__).resolve().parent
CACHE_DIR = PROJECT_DIR / ".hf_cache"
MODEL_DIR = PROJECT_DIR / "model"
RESULTS_DIR = PROJECT_DIR / "results"

CACHE_DIR.mkdir(exist_ok=True)
os.environ["HF_HOME"] = str(CACHE_DIR)
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"


def tokenize_function(examples, tokenizer):
    return tokenizer(examples["utt"], truncation=True)


def main() -> None:
    print("Loading MASSIVE dataset...")
    dataset = load_dataset("AmazonScience/massive", "en-US")

    train_data = dataset["train"].select(range(500))
    test_data = dataset["test"].select(range(100))

    label_names = dataset["train"].features["intent"].names
    id2label = {index: name for index, name in enumerate(label_names)}
    label2id = {name: index for index, name in enumerate(label_names)}

    print("Loading tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained("bert-base-uncased")

    print("Tokenizing text...")
    train_data = train_data.map(lambda batch: tokenize_function(batch, tokenizer), batched=True)
    test_data = test_data.map(lambda batch: tokenize_function(batch, tokenizer), batched=True)

    train_data = train_data.rename_column("intent", "labels")
    test_data = test_data.rename_column("intent", "labels")

    columns_to_keep = ["input_ids", "attention_mask", "labels"]
    train_data = train_data.remove_columns([col for col in train_data.column_names if col not in columns_to_keep])
    test_data = test_data.remove_columns([col for col in test_data.column_names if col not in columns_to_keep])

    train_data.set_format(type="torch", columns=columns_to_keep)
    test_data.set_format(type="torch", columns=columns_to_keep)

    print("Loading BERT model...")
    model = AutoModelForSequenceClassification.from_pretrained(
        "bert-base-uncased",
        num_labels=60,
        id2label=id2label,
        label2id=label2id,
    )

    training_args = TrainingArguments(
        output_dir=str(RESULTS_DIR),
        num_train_epochs=1,
        per_device_train_batch_size=8,
        per_device_eval_batch_size=8,
        evaluation_strategy="epoch",
        save_strategy="no",
        logging_strategy="epoch",
        report_to="none",
    )

    data_collator = DataCollatorWithPadding(tokenizer=tokenizer)

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_data,
        eval_dataset=test_data,
        tokenizer=tokenizer,
        data_collator=data_collator,
    )

    print("Training model...")
    trainer.train()

    print("Saving model to model/ ...")
    MODEL_DIR.mkdir(exist_ok=True)
    model.save_pretrained(str(MODEL_DIR))
    tokenizer.save_pretrained(str(MODEL_DIR))

    print("Training complete.")
    print(f"Saved model files to: {MODEL_DIR}")


if __name__ == "__main__":
    main()
