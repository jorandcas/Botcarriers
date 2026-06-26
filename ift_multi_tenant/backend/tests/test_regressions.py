"""Regression tests that do not contact the IFT website."""

from pathlib import Path
import unittest

from app.utils.numbers import normalize_phone_number


BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent


class NumberNormalizationTests(unittest.TestCase):
    def test_supported_formats(self):
        values = [
            "5512345678",
            "55-1234-5678",
            "(55) 1234-5678",
            "+52 55 1234 5678",
        ]
        for value in values:
            with self.subTest(value=value):
                self.assertEqual(normalize_phone_number(value), "5512345678")

    def test_invalid_values(self):
        for value in ("numero", "", "12345", None):
            with self.subTest(value=value):
                self.assertIsNone(normalize_phone_number(value))


class StaticRegressionTests(unittest.TestCase):
    def require_project_file(self, relative_path):
        path = PROJECT_ROOT / relative_path
        if not path.exists():
            self.skipTest(f"{relative_path} is not mounted in this container")
        return path

    def test_reprocess_field_name(self):
        source = (BACKEND_ROOT / "app/api/consultations.py").read_text(encoding="utf-8")
        self.assertNotIn("proveedor_que_atiente", source)

    def test_celery_uses_internal_redis_in_compose(self):
        compose = self.require_project_file("docker-compose.yml").read_text(encoding="utf-8")
        self.assertIn("CELERY_BROKER_URL: redis://redis:6379/0", compose)
        self.assertNotIn('"6379:6379"', compose)
        self.assertNotIn('"5433:5432"', compose)
        self.assertNotIn("tu_clave_secreta", compose)

    def test_frontend_uses_api_status_values(self):
        dashboard = self.require_project_file("frontend/dist/dashboard.html").read_text(encoding="utf-8")
        for status in ("PENDING", "PROCESSING", "COMPLETED", "FAILED"):
            self.assertNotIn(f"=== '{status}'", dashboard)

    def test_frontend_has_preview_and_clean_encoding(self):
        dashboard = self.require_project_file("frontend/dist/dashboard.html").read_text(encoding="utf-8")
        self.assertIn(">Resultados</h3>", dashboard)
        self.assertIn("Descargar CSV", dashboard)
        for marker in ("Ã", "Â", "ðŸ", "âœ", "â", "â"):
            self.assertNotIn(marker, dashboard)

    def test_results_modal_shares_dashboard_state_and_only_shows_dn_operator(self):
        dashboard = self.require_project_file("frontend/dist/dashboard.html").read_text(encoding="utf-8")
        modal = dashboard.split('id="resultsModal"', 1)[1]
        self.assertIn('<body class="bg-gray-50 min-h-screen" x-data="dashboardPage()">', dashboard)
        self.assertIn(">DN</th>", modal)
        self.assertIn(">Operador</th>", modal)
        for heading in ("Estado</th>", "Proveedor</th>", "Duración</th>", "Mensaje</th>"):
            self.assertNotIn(heading, modal)
        self.assertIn("h-[88vh] max-h-[760px] flex flex-col overflow-hidden", modal)
        self.assertIn("overflow-auto flex-1 min-h-0", modal)
        self.assertNotIn("max-h-[94vh] overflow-y-auto", modal)

    def test_reprocess_filters_only_missing_operator(self):
        api = (BACKEND_ROOT / "app/api/consultations.py").read_text(encoding="utf-8")
        task = (BACKEND_ROOT / "app/tasks/process_consultations.py").read_text(encoding="utf-8")
        for source in (api, task):
            self.assertIn("func.trim(ConsultationResult.proveedor_que_atiende) == \"\"", source)
        reprocess_task = task.split("def reprocess_consultation_task", 1)[1]
        self.assertNotIn('ConsultationResult.estado == "ERROR"', reprocess_task)
        self.assertNotIn('ConsultationResult.estado == "NO_ENCONTRADO"', reprocess_task)

    def test_progress_counts_every_attempt(self):
        dashboard = self.require_project_file("frontend/dist/dashboard.html").read_text(encoding="utf-8")
        task = (BACKEND_ROOT / "app/tasks/process_consultations.py").read_text(encoding="utf-8")
        api = (BACKEND_ROOT / "app/api/consultations.py").read_text(encoding="utf-8")
        self.assertIn("consultation.processed_count + '/' + consultation.total_numbers", dashboard)
        self.assertNotIn("if idx % 10 == 0:", task)
        self.assertIn("consultation_db.processed_count = idx", task)
        self.assertIn("consultation.processed_count = base_processed_count + idx", task)
        self.assertIn("consultation.processed_count = max(0, consultation.total_numbers - failed_count)", api)

    def test_dashboard_uses_responsive_header_instead_of_sidebar(self):
        dashboard = self.require_project_file("frontend/dist/dashboard.html").read_text(encoding="utf-8")
        self.assertIn("<header class=\"bg-white border-b border-gray-200 sticky top-0 z-40\">", dashboard)
        self.assertIn('<main class="max-w-7xl mx-auto p-4 sm:p-6 lg:p-8">', dashboard)
        self.assertIn("grid grid-cols-3 gap-3 text-sm", dashboard)
        for obsolete in ("<!-- Sidebar -->", "<aside", "ml-64", "fixed h-full"):
            self.assertNotIn(obsolete, dashboard)

    def test_history_actions_use_accessible_icon_buttons(self):
        dashboard = self.require_project_file("frontend/dist/dashboard.html").read_text(encoding="utf-8")
        history = dashboard.split("<!-- Consultations History -->", 1)[1].split("<script>", 1)[0]
        for label in ("Ver resultados", "Reprocesar faltantes", "Descargar CSV"):
            self.assertIn(f'aria-label="{label}"', history)
        self.assertIn('class="p-2 bg-green-600', history)
        self.assertIn('class="p-2 bg-orange-500', history)
        self.assertIn('class="p-2 bg-blue-600', history)
        self.assertNotIn(">Ver Resultados</button>", history)
        self.assertNotIn("<span>Reprocesar</span>", history)
        self.assertNotIn(">Descargar CSV</button>", history)

    def test_dashboard_top_area_is_compact(self):
        dashboard = self.require_project_file("frontend/dist/dashboard.html").read_text(encoding="utf-8")
        top = dashboard.split("<!-- Main Content -->", 1)[1].split("<!-- Consultations History -->", 1)[0]
        self.assertIn("Gestión de consultas de numeración", top)
        self.assertIn("bg-white rounded-xl shadow-sm px-4 py-3 mb-3", top)
        self.assertIn("border-2 border-dashed border-gray-300 rounded-lg p-3", top)
        self.assertIn("CSV o Excel, números de 10 dígitos, máximo 10MB", top)
        for obsolete in ("Dashboard</h1>", "Gestiona tus consultas", "Estado de Suscripción", "Formato esperado:", "rounded-xl p-8 text-center"):
            self.assertNotIn(obsolete, top)


    def test_frontend_api_list_urls_include_query_separator(self):
        dashboard = self.require_project_file("frontend/dist/dashboard.html").read_text(encoding="utf-8")
        admin = self.require_project_file("frontend/dist/admin.html").read_text(encoding="utf-8")
        self.assertIn("/api/consultations?page=${this.currentPage}&page_size=${this.itemsPerPage}", dashboard)
        self.assertNotIn("/api/consultationspage=", dashboard)
        self.assertIn("/api/admin/tenants?page=${this.currentPage}&page_size=${this.pageSize}", admin)
        self.assertNotIn("/api/admin/tenantspage=", admin)


if __name__ == "__main__":
    unittest.main()
