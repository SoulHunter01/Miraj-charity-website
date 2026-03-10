import os

from dotenv import load_dotenv
import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    StoppingCriteria,
    StoppingCriteriaList,
)

from .ai_assistants import CharityAIAssistant

# Load .env so HUGGINGFACE_TOKEN is available when running scripts directly
load_dotenv()


# Change this if you'd like to use a different LLM model.
# Example: "mistralai/Mistral-7B-Instruct-v0.3".
# If you pick a different model make sure you accepted access on https://huggingface.co/<model-owner>.
MODEL_ID = os.environ.get("HF_LLM_MODEL", "mistralai/Mistral-7B-Instruct-v0.3")
HF_TOKEN = os.environ.get("HUGGINGFACE_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN")

# Optional: control where Hugging Face caches/downloads model files.
# If you have limited space on C:, point this to a drive with more room.
HF_CACHE_DIR = os.environ.get("HF_CACHE_DIR")
HF_OFFLOAD_DIR = os.environ.get("HF_OFFLOAD_DIR")
# Optional: enable 4-bit quantization on supported models (requires bitsandbytes)
HF_USE_4BIT = os.environ.get("HF_USE_4BIT", "0") in ("1", "true", "True")
HF_DEFAULT_MAX_NEW_TOKENS = int(os.environ.get("HF_MAX_NEW_TOKENS", "48"))

_model = None
_tokenizer = None


class StopOnTokens(StoppingCriteria):
    """Stop generation when any of the given token sequences appears."""

    def __init__(self, tokenizer, stop_strings):
        self.stop_ids = [tokenizer.encode(s, add_special_tokens=False) for s in stop_strings]

    def __call__(self, input_ids, scores, **kwargs):
        for stop in self.stop_ids:
            if len(input_ids[0]) >= len(stop) and input_ids[0][-len(stop) :].tolist() == stop:
                return True
        return False


def _load_model():
    global _model, _tokenizer

    if _model is not None and _tokenizer is not None:
        return _tokenizer, _model

    if not HF_TOKEN:
        raise RuntimeError(
            "Missing HUGGINGFACE_TOKEN environment variable. Set it in `.env` or your runtime environment."
        )

    # Optionally override HuggingFace cache/offload directory (useful if C: is low on space)
    if HF_CACHE_DIR:
        os.environ.setdefault("HF_HOME", HF_CACHE_DIR)
        os.environ.setdefault("TRANSFORMERS_CACHE", HF_CACHE_DIR)
    if HF_OFFLOAD_DIR:
        os.environ.setdefault("HF_HUB_OFFLOAD_DIR", HF_OFFLOAD_DIR)

    # Load tokenizer + model once.
    _tokenizer = AutoTokenizer.from_pretrained(
        MODEL_ID,
        use_fast=False,
        token=HF_TOKEN,
    )

    # Prefer float16 with CUDA; CPU falls back to float32.
    has_cuda = torch.cuda.is_available()
    dtype = torch.float16 if has_cuda else torch.float32
    offload_folder = HF_OFFLOAD_DIR or None

    load_in_4bit = HF_USE_4BIT
    # 4-bit mode requires bitsandbytes and reduces memory usage dramatically.
    # It also changes which kwargs are accepted.
    model_kwargs = dict(
        torch_dtype=dtype,
        device_map="auto" if has_cuda else "cpu",
        trust_remote_code=True,
        token=HF_TOKEN,
        offload_folder=offload_folder,
        offload_state_dict=has_cuda,
        low_cpu_mem_usage=True,
    )

    if load_in_4bit:
        model_kwargs.update(
            {
                "load_in_4bit": True,
                "bnb_4bit_compute_dtype": torch.float16,
                "bnb_4bit_use_double_quant": True,
                "bnb_4bit_quant_type": "nf4",
            }
        )

    _model = AutoModelForCausalLM.from_pretrained(MODEL_ID, **model_kwargs)

    return _tokenizer, _model


def generate_reply(user_message: str, max_new_tokens: int = 256) -> str:
    """Generate an assistant reply for a single user message."""

    tokenizer, model = _load_model()
    max_new_tokens = min(max_new_tokens or HF_DEFAULT_MAX_NEW_TOKENS, HF_DEFAULT_MAX_NEW_TOKENS)

    # Build a prompt using the assistant instructions as a "system" prompt.
    # Include a short instruction telling the model to answer concisely and not repeat the system text.
    system_prompt = (
        CharityAIAssistant.instructions.strip()
        + "\n\nAnswer the user directly without repeating these instructions."
    )
    prompt = f"{system_prompt}\n\nUser: {user_message}\nAssistant:"

    inputs = tokenizer(prompt, return_tensors="pt")
    inputs = {k: v.to(model.device) for k, v in inputs.items()}

    stop_criteria = StoppingCriteriaList([
        StopOnTokens(tokenizer, ["User:", "Assistant:"])
    ])

    out = model.generate(
        **inputs,
        max_new_tokens=max_new_tokens,
        do_sample=True,
        top_p=0.9,
        temperature=0.8,
        use_cache=True,
        pad_token_id=tokenizer.eos_token_id,
        stopping_criteria=stop_criteria,
    )

    decoded = tokenizer.decode(out[0], skip_special_tokens=True)

    # If the model echoes the system prompt / conversation markers, keep only the assistant response.
    # We expect the model response to follow the first "Assistant:" token.
    if "Assistant:" in decoded:
        decoded = decoded.split("Assistant:", 1)[-1].strip()

    # Trim trailing markers if the model ends with them.
    for marker in ("User:", "Assistant:"):
        if decoded.endswith(marker):
            decoded = decoded[: -len(marker)].strip()

    return decoded
