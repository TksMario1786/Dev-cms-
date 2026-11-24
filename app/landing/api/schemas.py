from typing import List

from pydantic import BaseModel, ConfigDict


class LandingAboutItem(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    id: int
    title: str
    body: str


class LandingStackItem(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    id: int
    title: str
    body: str
    techs: List[str]


class LandingConfig(BaseModel):
    model_config = ConfigDict(extra="allow", strict=True)

    heroBadge: str
    heroTitle: str
    heroSubtitle: str
    ctaText: str
    ctaHref: str
    secondaryCtaText: str
    secondaryCtaHref: str
    aboutEyebrow: str
    aboutHeading: str
    aboutItems: List[LandingAboutItem]
    stackEyebrow: str
    stackHeading: str
    stackItems: List[LandingStackItem]
    blogEyebrow: str
    blogCardTitle: str
    blogCardBody: str
    blogCardCta: str
    contactEyebrow: str
    contactHeading: str
    contactBody: str
    contactCtaText: str
    contactHref: str


class LandingConfigUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    config: LandingConfig
