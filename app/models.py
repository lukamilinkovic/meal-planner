from sqlalchemy import Column, Integer, String, Text, DateTime, JSON
from sqlalchemy.sql import func
from app.database import Base


class MealPlan(Base):
    """Shranjeni jedilniki."""
    __tablename__ = "meal_plans"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    servings = Column(Integer, default=4)
    days = Column(Integer, default=7)
    dietary_restrictions = Column(JSON, default=list)  # ["vegetarijansko", "brez glutena"]
    ingredients_available = Column(JSON, default=list)  # sestavine doma
    meal_plan_data = Column(JSON, nullable=False)       # generiran jedilnik
    shopping_list = Column(JSON, default=list)          # nakupovalni seznam
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        return f"<MealPlan id={self.id} title='{self.title}' days={self.days}>"
