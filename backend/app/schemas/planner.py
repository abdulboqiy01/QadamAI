"""Схема структурированного ответа Gemini для Life Planner."""
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class TaskDraft(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=1000)
    due_date: str | None = Field(default=None, description="YYYY-MM-DD or null if unknown")


class StageDraft(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=1000)
    tasks: list[TaskDraft] = Field(min_length=1, max_length=12)


class PlannerResult(BaseModel):
    status: Literal["need_info", "plan"]
    questions: list[str] = Field(default_factory=list, max_length=5)
    title: str = Field(default="", max_length=200)
    summary: str = Field(default="", max_length=2000)
    stages: list[StageDraft] = Field(default_factory=list, max_length=10)
    assumptions: list[str] = Field(default_factory=list, max_length=10)
    verify: list[str] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def consistent(self):
        if self.status == "need_info" and not self.questions:
            raise ValueError("need_info requires questions")
        if self.status == "plan" and not (self.stages and self.title.strip()):
            raise ValueError("plan requires title and stages")
        return self
