import os
import re

from dotenv import load_dotenv
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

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
HF_DEFAULT_MAX_NEW_TOKENS = int(os.environ.get("HF_MAX_NEW_TOKENS", "140"))
# Set HF_MAX_TIME=0 to disable time-based cutoffs (recommended for complete responses).
HF_MAX_GENERATION_TIME = float(os.environ.get("HF_MAX_TIME", "0"))
HF_FAST_REPLY_MODE = os.environ.get("HF_FAST_REPLY_MODE", "1") in ("1", "true", "True")
HF_MIN_WORDS = int(os.environ.get("HF_MIN_WORDS", "5"))
HF_CONTINUATION_ROUNDS = int(os.environ.get("HF_CONTINUATION_ROUNDS", "2"))

_model = None
_tokenizer = None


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


def _match_any(text: str, patterns) -> bool:
    return any(re.search(pattern, text) for pattern in patterns)


def _fast_reply(user_message: str) -> str | None:
    """
    Return immediate guidance for common fundraiser questions.
    This avoids heavy model inference for frequent intents.
    """
    if not HF_FAST_REPLY_MODE:
        return None

    text = (user_message or "").strip().lower()
    if not text:
        return None

    has_greeting = _match_any(text, [r"\b(hi|hello|hey|salam|assalam)\b", r"\bhow are you\b", r"\bhow are you doing\b"])
    has_help_intent = _match_any(text, [r"\bwhat can you help me with\b", r"\bhow can you help\b", r"\bwhat do you do\b"])
    has_intro_intent = _match_any(
        text,
        [
            r"\bintroduce\b.*\b(website|platform|site)\b",
            r"\bwhat is this (website|platform|site)\b",
            r"\babout this (website|platform|site)\b",
        ],
    )

    # Prioritize substantive intents over greetings when both appear in one message.
    if has_help_intent:
        return (
            "I can help with fundraiser planning and writing, including:\n"
            "1) Picking the best category for your case\n"
            "2) Writing a strong title and campaign story\n"
            "3) Deciding a realistic goal amount and cost breakdown\n"
            "4) Improving trust with photos, documents, and updates\n"
            "5) Explaining payouts, bank details, and common donation issues\n"
            "Tell me your exact case and I will guide you step by step."
        )

    if has_intro_intent:
        return (
            "This website is a crowdfunding platform where people can create fundraisers for "
            "medical, education, emergency, and community needs, and donors can support those causes.\n"
            "You can create a campaign, add your story and documents, receive donations, and "
            "set up payouts to transfer collected funds."
        )

    if has_greeting:
        return (
            "I'm doing well, thank you for asking. "
            "How can I help you with your fundraiser today?"
        )

    if _match_any(text, [r"\b(start|create|open)\b.*\b(fundraiser|campaign)\b", r"\bhow to start\b"]):
        return (
            "Great question. To start a fundraiser quickly:\n"
            "1) Choose the most accurate category.\n"
            "2) Write a clear title: who needs help + why.\n"
            "3) Add your story (what happened, what funds cover, timeline).\n"
            "4) Set a realistic target amount with a simple cost breakdown.\n"
            "5) Add 1-3 real photos/documents to build trust.\n"
            "6) Publish and share first with close friends/family for early support."
        )

    if _match_any(text, [r"\btitle\b", r"\bdescription\b", r"\bstory\b", r"\bwrite\b.*\bcampaign\b"]):
        return (
            "Use this writing formula:\n"
            "- Opening: who you are and what happened.\n"
            "- Need: exact purpose of funds (treatment, fees, rent, etc.).\n"
            "- Amount: short breakdown by major costs.\n"
            "- Credibility: updates, photos, and relevant documents.\n"
            "- Closing: polite request to donate/share.\n"
            "Keep it honest, specific, and short paragraphs."
        )

    if _match_any(text, [r"\bcategory\b", r"\bwhich category\b", r"\bmedical\b", r"\beducation\b", r"\bemergency\b"]):
        return (
            "Pick the closest real-life purpose, not the broadest one.\n"
            "- Medical: treatment, surgeries, medicine, hospital costs\n"
            "- Education: tuition, fees, exams, study support\n"
            "- Emergency: urgent incidents, disaster, immediate relief\n"
            "- Community/Other: shared social causes\n"
            "If you want, tell me your exact case and I can suggest the best category."
        )

    if _match_any(text, [r"\bpayout\b", r"\bwithdraw\b", r"\bbank\b", r"\btransfer\b", r"\bwhen.*money\b"]):
        return (
            "Payouts usually require:\n"
            "1) Correct beneficiary name and account details.\n"
            "2) Any required verification documents.\n"
            "3) Completed payout settings in your fundraiser flow.\n"
            "After this, transfers are processed according to your selected method and platform schedule."
        )

    if _match_any(
        text,
        [
            r"\btrust\b",
            r"\btrustworthy\b",
            r"\btrustworthiness\b",
            r"\bcredible\b",
            r"\blegit\b",
            r"\bverify\b",
            r"\bproof\b",
            r"\bdocument\b",
        ],
    ):
        return (
            "To make your fundraiser look trustworthy:\n"
            "- Use real names and consistent details.\n"
            "- Add clear photos and relevant proof documents.\n"
            "- Share a specific amount breakdown.\n"
            "- Post updates regularly (progress, receipts, milestones).\n"
            "- Keep language factual and avoid exaggerated claims."
        )

    if _match_any(text, [r"\bdonate\b", r"\bpayment\b", r"\bcard\b", r"\bfailed\b", r"\berror\b"]):
        return (
            "If a donation payment fails, check:\n"
            "- Card/wallet details and expiry\n"
            "- Sufficient balance or transaction limits\n"
            "- Stable internet and retry once\n"
            "- Whether your bank/payment provider blocked the charge\n"
            "If it keeps failing, try another payment method and contact support with the time/amount."
        )

    return None


def _build_inputs(tokenizer, model, user_message: str):
    """Build model inputs using the tokenizer chat template when available."""
    system_prompt = (
        CharityAIAssistant.instructions.strip()
        + "\n\nAnswer naturally in complete sentences. Keep it practical and concise."
    )

    if getattr(tokenizer, "chat_template", None):
        chat_messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
        templated = tokenizer.apply_chat_template(
            chat_messages,
            tokenize=True,
            add_generation_prompt=True,
            return_tensors="pt",
        )

        # Transformers versions differ here: some return a Tensor, others BatchEncoding.
        if isinstance(templated, torch.Tensor):
            input_ids = templated.to(model.device)
            return {
                "input_ids": input_ids,
                "attention_mask": torch.ones_like(input_ids),
            }

        if hasattr(templated, "to"):
            templated = templated.to(model.device)

        input_ids = templated["input_ids"]
        attention_mask = templated.get("attention_mask")
        if attention_mask is None:
            attention_mask = torch.ones_like(input_ids)

        return {"input_ids": input_ids, "attention_mask": attention_mask}

    prompt = f"{system_prompt}\n\nUser: {user_message}\nAssistant:"
    inputs = tokenizer(prompt, return_tensors="pt")
    return {k: v.to(model.device) for k, v in inputs.items()}


def _decode_new_tokens(tokenizer, generated_ids, prompt_len: int) -> str:
    """Decode only tokens generated after the prompt to avoid accidental truncation."""
    completion_ids = generated_ids[0][prompt_len:]
    decoded = tokenizer.decode(completion_ids, skip_special_tokens=True).strip()
    return decoded


def _merge_continuation(base: str, continuation: str) -> str:
    """Join continuation text while minimizing repeated prefix fragments."""
    base = (base or "").strip()
    continuation = (continuation or "").strip()
    if not continuation:
        return base

    # If continuation already starts with base tail words, trim overlap.
    base_words = base.split()
    cont_words = continuation.split()
    max_overlap = min(10, len(base_words), len(cont_words))
    overlap = 0
    for n in range(max_overlap, 0, -1):
        if base_words[-n:] == cont_words[:n]:
            overlap = n
            break

    if overlap:
        continuation = " ".join(cont_words[overlap:]).strip()

    if not continuation:
        return base

    separator = "" if base.endswith((" ", "\n")) else " "
    return f"{base}{separator}{continuation}".strip()


def _generate_once(tokenizer, model, inputs: dict, max_new_tokens: int, do_sample: bool, max_time: float):
    """Single generation call with optional max_time guard."""
    kwargs = dict(
        **inputs,
        max_new_tokens=max_new_tokens,
        min_new_tokens=min(24, max_new_tokens),
        do_sample=do_sample,
        use_cache=True,
        pad_token_id=tokenizer.eos_token_id,
    )
    if do_sample:
        kwargs.update({"temperature": 0.7, "top_p": 0.9})
    if max_time and max_time > 0:
        kwargs["max_time"] = max_time
    return model.generate(**kwargs)


def _looks_incomplete_response(text: str) -> bool:
    """Heuristic guard for visibly clipped model outputs."""
    if not text:
        return True

    stripped = text.strip()

    # Typical clipped endings seen during time-limited generation.
    if re.search(r"(:|,|;|\-|\(|\[)$", stripped):
        return True
    if re.search(r"\b\d+\.$", stripped):
        return True
    if re.search(r"\b(and|or|to|for|with|because|that|which|include|including)$", stripped.lower()):
        return True

    # Very short one-liners are usually low-quality / clipped for this UX.
    if len(stripped.split()) < HF_MIN_WORDS:
        return True

    return False


def generate_reply(user_message: str, max_new_tokens: int = 256) -> str:
    """Generate an assistant reply for a single user message."""

    fast = _fast_reply(user_message)
    if fast:
        return fast

    tokenizer, model = _load_model()
    max_new_tokens = min(max_new_tokens or HF_DEFAULT_MAX_NEW_TOKENS, HF_DEFAULT_MAX_NEW_TOKENS)

    inputs = _build_inputs(tokenizer, model, user_message)
    prompt_len = inputs["input_ids"].shape[-1]

    out = _generate_once(
        tokenizer=tokenizer,
        model=model,
        inputs=inputs,
        max_new_tokens=max_new_tokens,
        do_sample=False,
        max_time=HF_MAX_GENERATION_TIME,
    )
    decoded = _decode_new_tokens(tokenizer, out, prompt_len)

    if not _looks_incomplete_response(decoded):
        return decoded

    # Retry with sampling; deterministic decoding can terminate too aggressively.
    retry_max_new_tokens = max(max_new_tokens, 128)
    retry_out = _generate_once(
        tokenizer=tokenizer,
        model=model,
        inputs=inputs,
        max_new_tokens=retry_max_new_tokens,
        do_sample=True,
        max_time=(HF_MAX_GENERATION_TIME + 12) if HF_MAX_GENERATION_TIME > 0 else 0,
    )
    retry_decoded = _decode_new_tokens(tokenizer, retry_out, prompt_len)

    if not _looks_incomplete_response(retry_decoded):
        return retry_decoded

    # If still incomplete, ask the model to continue from the partial answer.
    combined = retry_decoded or decoded
    for _ in range(max(HF_CONTINUATION_ROUNDS, 0)):
        continue_prompt = (
            "Your previous answer was cut off. Continue it from exactly where it stopped. "
            "Do not restart the answer and do not repeat earlier lines. "
            "Finish with complete sentences.\n\n"
            f"Original user question: {user_message}\n"
            f"Partial assistant answer: {combined}\n\n"
            "Continue now:"
        )
        continue_inputs = _build_inputs(tokenizer, model, continue_prompt)
        continue_prompt_len = continue_inputs["input_ids"].shape[-1]
        continue_out = _generate_once(
            tokenizer=tokenizer,
            model=model,
            inputs=continue_inputs,
            max_new_tokens=max(96, max_new_tokens // 2),
            do_sample=True,
            max_time=(HF_MAX_GENERATION_TIME + 8) if HF_MAX_GENERATION_TIME > 0 else 0,
        )
        continuation = _decode_new_tokens(tokenizer, continue_out, continue_prompt_len)
        combined = _merge_continuation(combined, continuation)
        if not _looks_incomplete_response(combined):
            return combined

    # Last-resort fallback to avoid visibly broken partial answers.
    return (
        "I can help with fundraiser setup, campaign writing, category selection, "
        "payout guidance, and donation issues. Tell me your exact situation and "
        "I will guide you step by step."
    )
