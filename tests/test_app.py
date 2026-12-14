import tempfile
import unittest
from pathlib import Path

from app import create_app


class HomeServicesAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database = str(Path(self.temp_dir.name) / "test.sqlite")
        self.app = create_app({"TESTING": True, "DATABASE": database})
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_homepage_lists_specialists_and_services(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Мастера, которым доверяют".encode(), response.data)
        self.assertIn("Сергей Волков".encode(), response.data)
        self.assertIn("Уборка".encode(), response.data)

    def test_search_and_category_filter(self):
        response = self.client.get("/?q=сантехник")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Сергей Волков".encode(), response.data)
        self.assertNotIn("Анна Петрова".encode(), response.data)

        response = self.client.get("/?category=electricity")
        self.assertIn("Алексей Орлов".encode(), response.data)
        self.assertNotIn("Сергей Волков".encode(), response.data)

    def test_search_matches_service_name_without_case_sensitivity(self):
        response = self.client.get("/?q=САНТЕХНИКА")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Сергей Волков".encode(), response.data)

    def test_valid_order_is_saved_and_confirmation_is_shown(self):
        response = self.client.post(
            "/order?specialist=sergey",
            data={
                "category": "plumbing",
                "name": "Иван",
                "phone": "+7 999 123-45-67",
                "address": "Москва, улица Мира, 10",
                "visit_date": "2099-12-31",
                "preferred_time": "12:30",
                "comment": "Проверить кран",
            },
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Заявка уже".encode(), response.data)
        self.assertIn("Сантехника".encode(), response.data)

    def test_invalid_order_is_not_saved(self):
        response = self.client.post(
            "/order",
            data={
                "category": "cleaning",
                "name": "А",
                "phone": "123",
                "address": "дом",
                "visit_date": "2000-01-01",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Проверьте форму".encode(), response.data)
        with self.app.app_context():
            from app import get_database

            count = get_database().execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            self.assertEqual(count, 0)

    def test_unknown_specialist_returns_not_found(self):
        response = self.client.get("/order?specialist=missing")

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
