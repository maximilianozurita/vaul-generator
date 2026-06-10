"""
core/llm.py — LLM factory.

Single place to construct and cache the LLM instance.
All services call get_llm() — never instantiate the LLM directly.
Temperature=0 everywhere for deterministic, structured outputs.

Cross-provider fallback:
	Gemini primary  → falls back to OpenRouter free models if OPENROUTER_API_KEY is set.
	OpenRouter primary → falls back to remaining free models, then Gemini if GOOGLE_API_KEY is set.

OpenRouter free-tier fallback:
	Set LLM_PROVIDER=openrouter and LLM_MODEL=free (or leave LLM_MODEL unset).
	The system tries models in order; if one fails (rate limit, unavailable, etc.)
	it automatically falls back to the next one in FREE_OPENROUTER_MODELS.
	Set LLM_MODEL to a specific model ID to skip the fallback list.
"""

from functools import lru_cache

from core.config import settings

# Free models available on OpenRouter, ordered by priority for structured
# output tasks (JSON classification, Markdown generation, Spanish).
# List verified against OpenRouter API on 2026-04-08.
# Update by running: curl -s https://openrouter.ai/api/v1/models | python3 -c "
#   import json,sys; d=json.load(sys.stdin)['data']
#   free=[m for m in d if m['pricing']['prompt']=='0' and m['pricing']['completion']=='0']
#   [print(m['id'],'|',m['context_length']) for m in sorted(free,key=lambda m:m['context_length'],reverse=True)]
# "
FREE_OPENROUTER_MODELS = [
	"stepfun/step-3.5-flash:free",                  # 256k ctx, rápido
	"nousresearch/hermes-3-llama-3.1-405b:free",   # 405B, fine-tuned for instructions/JSON
	"nvidia/nemotron-3-super-120b-a12b:free",        # 120B, 262k context
	"openai/gpt-oss-120b:free",                      # 120B OpenAI OSS
	"meta-llama/llama-3.3-70b-instruct:free",        # 70B Llama, muy confiable
	"qwen/qwen3-next-80b-a3b-instruct:free",         # 80B Qwen3
	"google/gemma-4-31b-it:free",                    # 31B Gemma 4
	"openai/gpt-oss-20b:free",                       # 20B, fallback final
]


def _make_openrouter(model: str):
	from langchain_openai import ChatOpenAI
	return ChatOpenAI(
		model=model,
		openai_api_key=settings.OPENROUTER_API_KEY,
		openai_api_base="https://openrouter.ai/api/v1",
		temperature=0,
		max_tokens=4096,
	)


def _make_gemini(model: str = ""):
	from langchain_google_genai import ChatGoogleGenerativeAI
	return ChatGoogleGenerativeAI(
		model=model or settings.LLM_MODEL,
		google_api_key=settings.GOOGLE_API_KEY,
		temperature=0,
		max_output_tokens=4096,
	)


@lru_cache(maxsize=1)
def get_llm():
	"""Return a cached LLM instance with cross-provider fallback.

	Gemini primary  → falls back to OpenRouter free models if OPENROUTER_API_KEY is set.
	OpenRouter primary → falls back to remaining free models, then Gemini if GOOGLE_API_KEY is set.
	"""
	if settings.LLM_PROVIDER == "gemini":
		primary = _make_gemini()
		if settings.OPENROUTER_API_KEY:
			fallbacks = [_make_openrouter(m) for m in FREE_OPENROUTER_MODELS]
			return primary.with_fallbacks(fallbacks)
		return primary

	if settings.LLM_PROVIDER == "openrouter":
		model = settings.LLM_MODEL or "free"

		if model == "free":
			primary_id, *rest_ids = FREE_OPENROUTER_MODELS
			fallbacks = [_make_openrouter(m) for m in rest_ids]
		else:
			primary_id = model
			fallbacks = [_make_openrouter(m) for m in FREE_OPENROUTER_MODELS]

		if settings.GOOGLE_API_KEY:
			fallbacks.append(_make_gemini("gemini-2.5-flash"))

		return _make_openrouter(primary_id).with_fallbacks(fallbacks)

	raise ValueError(f"Unknown LLM_PROVIDER: {settings.LLM_PROVIDER!r}. Use 'gemini' or 'openrouter'.")
