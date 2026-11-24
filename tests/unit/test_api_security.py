import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException

from app.activity.api.router import router as activity_router
from app.landing.api.router import router as landing_router
from app.posts.api.router import router as posts_router
from app.shared.api.security import require_api_key
from app.contact.api.router import router as contact_router


class ApiKeyTests(unittest.TestCase):
    def test_valid_key_is_accepted(self):
        with patch("app.shared.api.security.settings", SimpleNamespace(api_key="a-long-random-key")):
            self.assertIsNone(require_api_key("a-long-random-key"))

    def test_missing_or_invalid_key_is_rejected(self):
        with patch("app.shared.api.security.settings", SimpleNamespace(api_key="a-long-random-key")):
            for supplied_key in (None, "incorrect"):
                with self.subTest(supplied_key=supplied_key):
                    with self.assertRaises(HTTPException) as ctx:
                        require_api_key(supplied_key)
                    self.assertEqual(ctx.exception.status_code, 401)

    def test_missing_configuration_fails_closed(self):
        for configured_key in (None, ""):
            with self.subTest(configured_key=configured_key):
                with patch("app.shared.api.security.settings", SimpleNamespace(api_key=configured_key)):
                    with self.assertRaises(HTTPException) as ctx:
                        require_api_key("any-supplied-value")
                    self.assertEqual(ctx.exception.status_code, 503)

    def test_write_routes_are_protected_and_reads_remain_open(self):
        for router in (posts_router, landing_router):
            for route in router.routes:
                if route.methods.intersection({"POST", "PUT", "DELETE"}):
                    self.assertIn(require_api_key, [dependency.call for dependency in route.dependant.dependencies])
                else:
                    self.assertNotIn(require_api_key, [dependency.call for dependency in route.dependant.dependencies])

        for route in contact_router.routes:
            dependencies = [dependency.call for dependency in route.dependant.dependencies]
            if route.methods.intersection({"GET", "PATCH", "DELETE"}):
                self.assertIn(require_api_key, dependencies)
            else:
                self.assertNotIn(require_api_key, dependencies)

        for route in activity_router.routes:
            self.assertNotIn(require_api_key, [dependency.call for dependency in route.dependant.dependencies])


if __name__ == "__main__":
    unittest.main()
