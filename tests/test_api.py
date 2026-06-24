"""
Testi za AI Meal Planner API.

Zaženi: pytest tests/ -v
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch

from app.main import app
from app.database import get_db, Base
from app import models

# Testna SQLite baza (v pomnilniku - ne piše na disk)
TEST_DATABASE_URL = "sqlite:///./test_meal_planner.db"
test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_db():
    """Ustvari tabele pred vsakim testom in jih pobriše po njem."""
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def client():
    return TestClient(app)


# ─── Mock AI odgovor (ne kličemo pravega Claude API med testi) ─────────────────

MOCK_AI_RESPONSE = {
    "meal_plan": [
        {
            "day": 1,
            "breakfast": {
                "name": "Jajca z zelenjavo",
                "recipe": "Korak 1: Razžgej jajca.",
                "time_minutes": 10,
                "nutrition": {"calories": 280, "protein_g": 18.0, "carbs_g": 12.0, "fat_g": 14.0}
            },
            "lunch": {
                "name": "Testenine s paradižnikom",
                "recipe": "Korak 1: Skuhaj testenine.",
                "time_minutes": 25,
                "nutrition": {"calories": 420, "protein_g": 14.0, "carbs_g": 68.0, "fat_g": 8.0}
            },
            "dinner": {
                "name": "Pečen krompir",
                "recipe": "Korak 1: Olupite krompir.",
                "time_minutes": 40,
                "nutrition": {"calories": 350, "protein_g": 8.0, "carbs_g": 55.0, "fat_g": 10.0}
            }
        }
    ],
    "shopping_list": ["olive olje", "sol", "poper"]
}


# ─── Testi ────────────────────────────────────────────────────────────────────

def test_health_check(client):
    """Zdravstveni pregled mora vrniti 200."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_meal_plan(client):
    """Ustvarjanje jedilnika mora vrniti 201 z ID-jem."""
    with patch("app.main.generate_meal_plan", return_value=MOCK_AI_RESPONSE):
        response = client.post("/api/meal-plans", json={
            "title": "Testni jedilnik",
            "ingredients": ["jajca", "krompir", "testenine"],
            "servings": 4,
            "dietary_restrictions": [],
            "days": 1
        })

    assert response.status_code == 201
    data = response.json()
    assert data["id"] is not None
    assert data["title"] == "Testni jedilnik"
    assert len(data["meal_plan_data"]) == 1
    assert data["shopping_list"] == ["olive olje", "sol", "poper"]


def test_create_meal_plan_validation(client):
    """Prazni ingredients morajo vrniti 422."""
    response = client.post("/api/meal-plans", json={
        "title": "Test",
        "ingredients": [],   # prazen seznam - napaka!
        "servings": 4,
        "days": 7
    })
    assert response.status_code == 422


def test_list_meal_plans_empty(client):
    """Seznam jedilnikov mora biti prazen na začetku."""
    response = client.get("/api/meal-plans")
    assert response.status_code == 200
    assert response.json() == []


def test_list_meal_plans(client):
    """Po dodajanju mora seznam vsebovati en jedilnik."""
    with patch("app.main.generate_meal_plan", return_value=MOCK_AI_RESPONSE):
        client.post("/api/meal-plans", json={
            "title": "Testni jedilnik",
            "ingredients": ["jajca"],
            "servings": 2,
            "days": 1
        })

    response = client.get("/api/meal-plans")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Testni jedilnik"


def test_get_meal_plan(client):
    """Pridobivanje posameznega jedilnika po ID-ju."""
    with patch("app.main.generate_meal_plan", return_value=MOCK_AI_RESPONSE):
        create_resp = client.post("/api/meal-plans", json={
            "title": "Moj jedilnik",
            "ingredients": ["krompir"],
            "servings": 3,
            "days": 1
        })
    plan_id = create_resp.json()["id"]

    response = client.get(f"/api/meal-plans/{plan_id}")
    assert response.status_code == 200
    assert response.json()["id"] == plan_id


def test_get_meal_plan_not_found(client):
    """Neobstoječ ID mora vrniti 404."""
    response = client.get("/api/meal-plans/9999")
    assert response.status_code == 404


def test_delete_meal_plan(client):
    """Brisanje jedilnika mora vrniti 204."""
    with patch("app.main.generate_meal_plan", return_value=MOCK_AI_RESPONSE):
        create_resp = client.post("/api/meal-plans", json={
            "title": "Izbrisi me",
            "ingredients": ["sol"],
            "servings": 1,
            "days": 1
        })
    plan_id = create_resp.json()["id"]

    delete_resp = client.delete(f"/api/meal-plans/{plan_id}")
    assert delete_resp.status_code == 204

    # Preveri, da je res izbrisan
    get_resp = client.get(f"/api/meal-plans/{plan_id}")
    assert get_resp.status_code == 404


# ─── Testi za nutrition servis ─────────────────────────────────────────────────

def test_nutrition_in_meal_plan_response(client):
    """Odgovor mora vsebovati nutrition polje za vsako jed."""
    with patch("app.main.generate_meal_plan", return_value=MOCK_AI_RESPONSE):
        response = client.post("/api/meal-plans", json={
            "title": "Nutrition test",
            "ingredients": ["jajca"],
            "servings": 2,
            "days": 1
        })

    assert response.status_code == 201
    meal = response.json()["meal_plan_data"][0]["breakfast"]
    assert "nutrition" in meal
    assert meal["nutrition"]["calories"] == 280
    assert meal["nutrition"]["protein_g"] == 18.0
