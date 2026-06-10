"""Tests for core/classify.py — prefix extraction and validation logic."""

import pytest

from core.classify import ClassifyService, _extract_prefix, VALID_TIPOS


class TestExtractPrefix:
	def test_no_prefix(self):
		tipo, text = _extract_prefix("hola mundo")
		assert tipo is None
		assert text == "hola mundo"

	def test_concepto_prefix(self):
		tipo, text = _extract_prefix("/concepto transformers son geniales")
		assert tipo == "concepto"
		assert text == "transformers son geniales"

	def test_journal_prefix(self):
		tipo, text = _extract_prefix("/journal hoy aprendí algo")
		assert tipo == "journal"
		assert text == "hoy aprendí algo"

	def test_investigar_prefix(self):
		tipo, text = _extract_prefix("/investigar quantum computing")
		assert tipo == "investigacion"
		assert text == "quantum computing"

	def test_proyecto_prefix(self):
		tipo, text = _extract_prefix("/proyecto nuevo sistema PKM")
		assert tipo == "proyecto"
		assert text == "nuevo sistema PKM"

	def test_prefix_case_insensitive(self):
		tipo, text = _extract_prefix("/CONCEPTO algo")
		assert tipo == "concepto"

	def test_prefix_strips_surrounding_whitespace(self):
		_, text = _extract_prefix("/concepto   texto con espacios   ")
		assert text == "texto con espacios"

	def test_unknown_prefix_treated_as_text(self):
		tipo, text = _extract_prefix("/unknown foo")
		assert tipo is None
		assert text == "/unknown foo"


class TestValidTipos:
	def test_all_tipos_present(self):
		assert VALID_TIPOS == {"concepto", "journal", "proyecto", "investigacion"}

	def test_classify_result_keys(self):
		from core.classify import ClassifyResult
		expected = {"tipo", "nombre", "area", "tags", "related", "resumen", "fuente", "raw_input"}
		assert set(ClassifyResult.__annotations__.keys()) == expected
