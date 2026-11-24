import unittest
from pydantic import ValidationError

from app.landing.application.use_cases import GetLandingConfig, SaveLandingConfig
from app.landing.api.schemas import LandingConfigUpdate
from app.landing.domain.defaults import DEFAULT_LANDING_CONFIG
from tests.fakes import InMemoryLandingRepository


class LandingTests(unittest.TestCase):
    def test_full_default_config_matches_structured_schema(self):
        payload = LandingConfigUpdate(config=DEFAULT_LANDING_CONFIG)
        self.assertEqual(payload.config.model_dump(), DEFAULT_LANDING_CONFIG)

    def test_landing_schema_requires_full_config(self):
        with self.assertRaises(ValidationError):
            LandingConfigUpdate(config={"heroTitle": "Hola"})

    def test_landing_schema_preserves_additional_fields_when_saved(self):
        extra_fields = {
            "heroRole": "Frontend Developer",
            "logoImage": "/logo.svg",
            "brandText": "Miguel Trejo",
            "profileImage": "/profile.webp",
            "projects": [{"title": "Portfolio", "technologies": ["React"]}],
            "contacts": [{"type": "email", "value": "miguel@example.com"}],
        }
        config = dict(DEFAULT_LANDING_CONFIG, **extra_fields)
        payload = LandingConfigUpdate(config=config)
        values = payload.config.model_dump()

        repository = InMemoryLandingRepository()
        saved = SaveLandingConfig(repository).execute(values)

        self.assertEqual(saved.values, config)
        self.assertEqual(repository.stored, config)

    def test_landing_schema_validates_nested_item_shapes(self):
        invalid = dict(DEFAULT_LANDING_CONFIG)
        invalid["aboutItems"] = [{"id": 1, "title": "About", "body": "Text", "extra": "no"}]
        with self.assertRaises(ValidationError):
            LandingConfigUpdate(config=invalid)

    def test_defaults_when_nothing_stored(self):
        config = GetLandingConfig(InMemoryLandingRepository()).execute()
        self.assertTrue(config.is_default)
        self.assertEqual(config.values, DEFAULT_LANDING_CONFIG)
        config.values["heroTitle"] = "mutado"
        self.assertNotEqual(DEFAULT_LANDING_CONFIG["heroTitle"], "mutado")

    def test_save_then_get(self):
        repository = InMemoryLandingRepository()
        saved = SaveLandingConfig(repository).execute({"heroTitle": "Hola"})
        self.assertEqual(saved.values, {"heroTitle": "Hola"})
        config = GetLandingConfig(repository).execute()
        self.assertFalse(config.is_default)
        self.assertEqual(config.values, {"heroTitle": "Hola"})


if __name__ == "__main__":
    unittest.main()
