from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv

from app.database import engine, get_db
from app import models, schemas
from app.ai_service import generate_meal_plan

load_dotenv()

# Ustvari tabele ob zagonu (v produkciji bi uporabili Alembic migracije)
@asynccontextmanager
async def lifespan(app: FastAPI):
    models.Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(
    title="AI Meal Planner",
    description="Generira tedenski jedilnik in nakupovalni seznam s pomočjo Claude AI",
    version="1.0.0",
    lifespan=lifespan
)

# Statični fajli in Jinja2 templati
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="app/templates")


# ─── HTML strani ──────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Glavna stran - forma za nov jedilnik."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/history", response_class=HTMLResponse)
async def history_page(request: Request):
    """Stran z zgodovino shranjenih jedilnikov."""
    return templates.TemplateResponse("history.html", {"request": request})


@app.get("/plan/{plan_id}", response_class=HTMLResponse)
async def plan_detail_page(request: Request, plan_id: int):
    """Stran za prikaz posameznega jedilnika."""
    return templates.TemplateResponse("plan_detail.html", {"request": request, "plan_id": plan_id})


# ─── API endpointi ─────────────────────────────────────────────────────────────

@app.post(
    "/api/meal-plans",
    response_model=schemas.MealPlanResponse,
    status_code=201,
    summary="Ustvari nov jedilnik",
    tags=["Jedilniki"]
)
async def create_meal_plan(
    request: schemas.MealPlanRequest,
    db: Session = Depends(get_db)
):
    """
    Pokliče Claude AI, ki generira jedilnik in nakupovalni seznam,
    ter rezultat shrani v bazo podatkov.
    """
    try:
        ai_result = generate_meal_plan(
            ingredients=request.ingredients,
            servings=request.servings,
            dietary_restrictions=request.dietary_restrictions,
            days=request.days
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Napaka pri komunikaciji z AI: {str(e)}"
        )

    # Shrani v bazo
    db_plan = models.MealPlan(
        title=request.title,
        servings=request.servings,
        days=request.days,
        dietary_restrictions=request.dietary_restrictions,
        ingredients_available=request.ingredients,
        meal_plan_data=ai_result["meal_plan"],
        shopping_list=ai_result["shopping_list"]
    )
    db.add(db_plan)
    db.commit()
    db.refresh(db_plan)

    return db_plan


@app.get(
    "/api/meal-plans",
    response_model=list[schemas.MealPlanSummary],
    summary="Seznam vseh jedilnikov",
    tags=["Jedilniki"]
)
async def list_meal_plans(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """Vrne seznam vseh shranjenih jedilnikov (brez podrobnosti receptov)."""
    plans = db.query(models.MealPlan)\
              .order_by(models.MealPlan.created_at.desc())\
              .offset(skip)\
              .limit(limit)\
              .all()
    return plans


@app.get(
    "/api/meal-plans/{plan_id}",
    response_model=schemas.MealPlanResponse,
    summary="Podrobnosti jedilnika",
    tags=["Jedilniki"]
)
async def get_meal_plan(plan_id: int, db: Session = Depends(get_db)):
    """Vrne celoten jedilnik z recepti in nakupalnim seznamom."""
    plan = db.query(models.MealPlan).filter(models.MealPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Jedilnik ni bil najden")
    return plan


@app.delete(
    "/api/meal-plans/{plan_id}",
    status_code=204,
    summary="Izbriši jedilnik",
    tags=["Jedilniki"]
)
async def delete_meal_plan(plan_id: int, db: Session = Depends(get_db)):
    """Izbriše jedilnik iz baze."""
    plan = db.query(models.MealPlan).filter(models.MealPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Jedilnik ni bil najden")
    db.delete(plan)
    db.commit()
    return None


# ─── Health check ──────────────────────────────────────────────────────────────

@app.get("/health", tags=["System"])
async def health_check():
    """Preveri, ali aplikacija deluje."""
    api_key_set = bool(os.getenv("ANTHROPIC_API_KEY"))
    return {
        "status": "ok",
        "api_key_configured": api_key_set
    }



@app.get("/debug/test-ai", tags=["Debug"])
async def debug_ai():
    """Testira Claude API in vrne surov odgovor."""
    from app.ai_service import generate_meal_plan
    result = generate_meal_plan(
        ingredients=["jajca", "krompir"],
        servings=1,
        dietary_restrictions=[],
        days=1
    )
    return result