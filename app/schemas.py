from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# --- Request sheme ---

class MealPlanRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, description="Ime jedilnika")
    ingredients: list[str] = Field(..., min_length=1, description="Sestavine, ki jih imaš doma")
    servings: int = Field(default=4, ge=1, le=20, description="Število oseb")
    dietary_restrictions: list[str] = Field(default=[], description="Prehranske omejitve")
    days: int = Field(default=7, ge=1, le=14, description="Število dni jedilnika")

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Tedenski jedilnik",
                "ingredients": ["jajca", "krompir", "čebula", "paradižnik", "testenine"],
                "servings": 4,
                "dietary_restrictions": ["vegetarijansko"],
                "days": 7
            }
        }
    }


# --- Response sheme ---

class NutritionInfo(BaseModel):
    calories: Optional[int] = None
    protein_g: Optional[float] = None
    carbs_g: Optional[float] = None
    fat_g: Optional[float] = None


class MealItem(BaseModel):
    name: str
    recipe: str
    time_minutes: int
    nutrition: Optional[NutritionInfo] = None


class DayPlan(BaseModel):
    day: int
    breakfast: MealItem
    lunch: MealItem
    dinner: MealItem


class MealPlanResponse(BaseModel):
    id: int
    title: str
    servings: int
    days: int
    dietary_restrictions: list[str]
    ingredients_available: list[str]
    meal_plan_data: list[DayPlan]
    shopping_list: list[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class MealPlanSummary(BaseModel):
    """Skrajšana verzija za seznam vseh jedilnikov."""
    id: int
    title: str
    servings: int
    days: int
    dietary_restrictions: list[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class ErrorResponse(BaseModel):
    detail: str
