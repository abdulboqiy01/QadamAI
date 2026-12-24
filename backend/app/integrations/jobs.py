"""Provider contract only. No provider is enabled by credentials alone."""

from datetime import datetime
from typing import Protocol

from pydantic import BaseModel, Field, HttpUrl


class Filters(BaseModel):
    query: str = Field(min_length=1, max_length=200)
    location: str | None = None
    minimum_salary: int | None = Field(default=None, ge=0)
    currency: str | None = None
    employment: str | None = None
    experience: str | None = None


class Vacancy(BaseModel):
    title: str
    source: str
    url: HttpUrl
    company: str | None = None
    location: str | None = None
    salary: str | None = None
    employment: str | None = None
    experience: str | None = None
    published: datetime | None = None

    def render(self, language):
        labels = {
            "uz": "Kompaniya|Joy|Maosh|Bandlik|Tajriba|Sana|Manba",
            "ru": "Компания|Город|Зарплата|Занятость|Опыт|Дата|Источник",
            "en": "Company|Location|Salary|Employment|Experience|Published|Source",
        }[language].split("|")
        values = [
            self.company,
            self.location,
            self.salary,
            self.employment,
            self.experience,
            self.published,
            self.source,
        ]
        return "\n".join(
            [
                self.title,
                *[f"{k}: {v}" for k, v in zip(labels, values, strict=True) if v],
                str(self.url),
            ]
        )


class JobProvider(Protocol):
    async def search(self, filters: Filters) -> list[Vacancy]: ...
