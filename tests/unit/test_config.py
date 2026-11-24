import os
import unittest
from unittest.mock import patch

from app.config import _cors_origins


class CorsConfigurationTests(unittest.TestCase):
    def test_localhost_is_the_default_cors_origin(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(_cors_origins(), ["http://localhost:3000"])

    def test_wildcard_origin_is_rejected(self):
        with patch.dict(os.environ, {"CORS_ORIGINS": "https://frontend.example.com,*"}):
            with self.assertRaises(ValueError):
                _cors_origins()

    def test_configured_origins_are_kept_as_exact_entries(self):
        with patch.dict(os.environ, {"CORS_ORIGINS": "https://one.example, http://localhost:3000"}):
            self.assertEqual(_cors_origins(), ["https://one.example", "http://localhost:3000"])


if __name__ == "__main__":
    unittest.main()
