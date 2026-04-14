from unsloth import FastLanguageModel
import torch
from trl import SFTTrainer
from transformers import TrainingArguments
from datasets import load_dataset

# 1. Configuration
max_seq_length = 2048 
dtype = None # None for auto detection
load_in_4bit = True # Use 4-bit quantization to save memory

# 2. Load Model and Tokenizer
model, tokenizer = FastLanguageModel.from_pretrained(
    model_name = "unsloth/llama-3.1-8b-bnb-4bit", # Or "unsloth/qwen2.5-7b-bnb-4bit"
    max_seq_length = max_seq_length,
    dtype = dtype,
    load_in_4bit = load_in_4bit,
)

# 3. Add QLoRA Adapters
model = FastLanguageModel.get_peft_model(
    model,
    r = 16, # Rank: higher = more "expressive" but more VRAM
    target_modules = ["q_proj", "k_proj", "v_proj", "o_proj",
                      "gate_proj", "up_proj", "down_proj"],
    lora_alpha = 32,
    lora_dropout = 0, # Optimized to 0 for Unsloth
    bias = "none",    
    use_gradient_checkpointing = "unsloth",
)

# 4. Load your Brand Dataset
dataset = load_dataset("json", data_files="brand_voice_data.json", split="train")

# 5. Set up the Trainer
trainer = SFTTrainer(
    model = model,
    train_dataset = dataset,
    dataset_text_field = "text", # Ensure your dataset mapping matches this
    max_seq_length = max_seq_length,
    args = TrainingArguments(
        per_device_train_batch_size = 2,
        gradient_accumulation_steps = 4,
        warmup_steps = 5,
        max_steps = 60, # Small steps often work for style transfer
        learning_rate = 2e-4,
        fp16 = not torch.cuda.is_bf16_supported(),
        bf16 = torch.cuda.is_bf16_supported(),
        logging_steps = 1,
        output_dir = "outputs",
    ),
)

# 6. Train!
trainer.train()


# 5. INFERENCE (TESTING THE AGENT)
# ==========================================
print("\nTesting the NVIDIA Brand Voice Agent:")
FastLanguageModel.for_inference(model)
inputs = tokenizer(
    [
        "### Instruction:\nWhat is the future of AI infrastructure?\n\n### Response:"
    ], return_tensors = "pt").to("cuda")

outputs = model.generate(**inputs, max_new_tokens = 150)
print(tokenizer.batch_decode(outputs, skip_special_tokens=True)[0])