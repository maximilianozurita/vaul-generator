"""
core/classify.py — Classification service.

Takes raw text and returns a structured ClassifyResult with:
tipo, nombre, area, tags, related, resumen.

Uses LangChain chain: ChatPromptTemplate | LLM | JsonOutputParser.
Retries once if the LLM returns invalid JSON.
"""

import json
from datetime import date
from pathlib import Path
from typing import TypedDict

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

from core.llm import get_llm
from core.logger import get_logger

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "classify.txt"

log = get_logger("pipeline")

# Prefix → forced tipo. The prefix is stripped from the text before classification.
PREFIX_OVERRIDES: dict[str, str] = {
	"/concepto":    "concepto",
	"/journal":     "journal",
	"/proyecto":    "proyecto",
	"/investigar":  "investigacion",
}

VALID_TIPOS: frozenset[str] = frozenset({"concepto", "journal", "proyecto", "investigacion"})


def _extract_prefix(text: str) -> tuple[str | None, str]:
	"""
	Detect a leading prefix and return (forced_tipo, cleaned_text).
	Returns (None, original_text) if no prefix matches.
	"""
	lower = text.lower()
	for prefix, tipo in PREFIX_OVERRIDES.items():
		if lower.startswith(prefix):
			return tipo, text[len(prefix):].strip()
	return None, text


class ClassifyResult(TypedDict):
	tipo: str        # "concepto" | "journal" | "proyecto" | "investigacion"
	nombre: str      # note filename without .md
	area: str        # vault subfolder e.g. "Tech/IA"
	tags: list[str]
	related: list[str]   # existing WikiLink targets
	resumen: str     # one-sentence summary
	fuente: str      # "telegram" | "api"
	raw_input: str   # original text, preserved


class ClassifyService:
	def __init__(self) -> None:
		self._prompt_template = PROMPT_PATH.read_text()
		self._parser = JsonOutputParser()

	def classify(self, text: str, source: str = "telegram") -> ClassifyResult:
		"""
		Classify raw text. Returns ClassifyResult.

		If the text starts with a known prefix (e.g. /investigar, /concepto),
		that prefix is stripped and the tipo is forced — the LLM still infers
		nombre, area, tags, related, and resumen from the cleaned text.

		Retries once on JSON parse failure.
		"""
		forced_tipo, clean_text = _extract_prefix(text)

		if forced_tipo and not clean_text:
			prefix = next(k for k, v in PREFIX_OVERRIDES.items() if v == forced_tipo)
			raise ValueError(
				f"Comando inválido: falta el texto. "
				f"Usá {prefix} [texto]. Ejemplo: {prefix} Descripción del contenido"
			)

		today = date.today().isoformat()

		log.info(
			f"classify start — source={source} forced_tipo={forced_tipo!r} "
			f"text_len={len(clean_text)}"
		)

		prompt = ChatPromptTemplate.from_messages([
			("system", self._prompt_template),
			("human", "TEXTO A CLASIFICAR:\n\n{text}"),
		]).partial(today_date=today)
		chain = prompt | get_llm() | self._parser

		try:
			result: dict = chain.invoke({"text": clean_text})
		except Exception:
			log.warning("classify: JSON parse failed — retrying with explicit JSON reminder", exc_info=True)
			retry_prompt = ChatPromptTemplate.from_messages([
				("system", self._prompt_template),
				("human", (
					"TEXTO A CLASIFICAR:\n\n{text}\n\n"
					"IMPORTANTE: Respondé ÚNICAMENTE con JSON válido, sin texto adicional."
				)),
			]).partial(today_date=today)
			result = (retry_prompt | get_llm() | self._parser).invoke({"text": clean_text})

		# Hard override: prefix always wins over LLM classification
		if forced_tipo:
			result["tipo"] = forced_tipo

		result["fuente"] = source
		result["raw_input"] = text

		# Validate required keys
		required = {"tipo", "nombre", "area", "tags", "related", "resumen"}
		missing = required - set(result.keys())
		if missing:
			raise ValueError(f"LLM response missing keys: {missing}")

		if result["tipo"] not in VALID_TIPOS:
			raise ValueError(f"Invalid tipo: {result['tipo']!r}")

		log.info(
			f"classify done — tipo={result['tipo']} nombre={result['nombre']!r} "
			f"area={result.get('area')!r}"
		)
		return ClassifyResult(**{k: result[k] for k in ClassifyResult.__annotations__})
