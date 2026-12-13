from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from faq_chat import DEFAULT_KNOWLEDGE_BASE, Entry, FAQIndex, load_entries, tokenize

SCRIPT = Path(__file__).resolve().parents[1] / "faq_chat.py"


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.index = FAQIndex(load_entries(DEFAULT_KNOWLEDGE_BASE))

    def test_normalizes_accents_and_common_words(self):
        self.assertEqual(tokenize("¿Dónde puedo IMPRIMIR un documento?"), ["imprimir", "documento"])

    def test_returns_grounded_answer_with_matching_terms(self):
        match = self.index.retrieve("¿Cómo renuevo mi PRÉSTAMO?")
        self.assertIsNotNone(match.entry)
        self.assertEqual(match.entry.id, "prestamo")
        self.assertEqual(match.shared_terms, ("prestamo", "renuevo"))
        self.assertIn("desde el catálogo", match.entry.answer)

    def test_abstains_outside_knowledge_base(self):
        match = self.index.retrieve("¿Cómo pago una hipoteca?")
        self.assertIsNone(match.entry)
        self.assertEqual(match.score, 0)
        self.assertEqual(match.reason, "sin vocabulario compartido")

    def test_does_not_ignore_all_unseen_words(self):
        match = self.index.retrieve("imprimir hipoteca y formulario tributario")
        self.assertIsNone(match.entry)
        self.assertEqual(match.shared_terms, ("imprimir",))
        self.assertEqual(match.reason, "evidencia insuficiente")

    def test_abstains_for_tied_matches(self):
        index = FAQIndex([
            Entry("a", "Usar el ordenador", ("biblioteca",), "A"),
            Entry("b", "Usar el ordenador", ("biblioteca",), "B"),
        ])
        match = index.retrieve("usar ordenador")
        self.assertIsNone(match.entry)
        self.assertEqual(match.margin, 0)
        self.assertEqual(match.reason, "pregunta ambigua")

    def test_rejects_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as workdir:
            path = Path(workdir) / "malformada.json"
            record = '{"id":"repite","question":"abrir libros","answer":"Ejemplo"}'
            path.write_text(f"[{record},{record}]", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "identificador duplicado"):
                load_entries(path)


class TerminalTests(unittest.TestCase):
    def run_cli(self, *args):
        with tempfile.TemporaryDirectory() as workdir:
            return subprocess.run(
                [sys.executable, str(SCRIPT), *args],
                cwd=workdir,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )

    def test_default_base_resolves_from_another_working_directory(self):
        result = self.run_cli("--explicar", "¿Dónde imprimir documentos?")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("mostrador de informática", result.stdout)
        self.assertIn("Coincidencia: impresion", result.stdout)
        self.assertIn("documentos, imprimir", result.stdout)

    def test_unknown_question_returns_a_fallback(self):
        result = self.run_cli("¿Cómo pago una hipoteca?")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No encontré una respuesta fiable", result.stdout)

    def test_invalid_base_returns_status_two(self):
        result = self.run_cli("--base", "no-existe.json", "¿Dónde imprimir documentos?")
        self.assertEqual(result.returncode, 2)
        self.assertIn("No se pudo cargar la base", result.stderr)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
