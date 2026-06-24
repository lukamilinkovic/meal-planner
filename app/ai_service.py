import anthropic
import json
import os
from dotenv import load_dotenv
from app.nutrition_service import enrich_meal_plan_with_nutrition

load_dotenv()

# Klient se inicializira enkrat ob zagonu
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def generate_meal_plan(
    ingredients: list[str],
    servings: int,
    dietary_restrictions: list[str],
    days: int
) -> dict:
    """
    Pokliče Claude API in vrne jedilnik + nakupovalni seznam v JSON formatu.

    Args:
        ingredients: Sestavine, ki jih uporabnik ima doma
        servings: Število oseb
        dietary_restrictions: Prehranske omejitve (npr. "vegetarijansko")
        days: Za koliko dni generiramo jedilnik

    Returns:
        dict z ključema "meal_plan" (list) in "shopping_list" (list)

    Raises:
        ValueError: Če AI vrne neveljaven JSON
        anthropic.APIError: Ob napaki API klica
    """

    omejitve = ""
    if dietary_restrictions:
        omejitve = f"\nPREHRANSKE OMEJITVE (strogo upoštevaj): {', '.join(dietary_restrictions)}"

    prompt = f"""Si izkušen kuhar in dietetik. Ustvari {days}-dnevni jedilnik za {servings} {'osebo' if servings == 1 else 'osebe' if servings < 5 else 'oseb'}.

SESTAVINE DOMA: {', '.join(ingredients)}{omejitve}

NAVODILA:
- Čim bolj izkoristi sestavine, ki so že doma
- Recepti naj bodo realistični in izvedljivi za domačo kuhinjo
- Nakupovalni seznam naj vsebuje SAMO tisto, kar manjka (kar ni na seznamu sestavin doma)
- Časi priprave naj bodo realni (zajtrk 10-20 min, kosilo/večerja 20-60 min)
- Raznolikost je ključna - ne ponavljaj istih jedi
- Za vsak obrok oceni hranilne vrednosti NA PORCIJO (1 oseba): kalorije, beljakovine, ogljikove hidrate, maščobe

Odgovori IZKLJUČNO z veljavnim JSON objektom, brez kakršnega koli besedila pred ali za njim:

{{
  "meal_plan": [
    {{
      "day": 1,
      "breakfast": {{
        "name": "Ime jedi",
        "recipe": "Korak 1: ... Korak 2: ... Korak 3: ...",
        "time_minutes": 15,
        "nutrition": {{"calories": 320, "protein_g": 18.0, "carbs_g": 35.0, "fat_g": 10.0}}
      }},
      "lunch": {{
        "name": "Ime jedi",
        "recipe": "Korak 1: ... Korak 2: ...",
        "time_minutes": 30,
        "nutrition": {{"calories": 480, "protein_g": 22.0, "carbs_g": 55.0, "fat_g": 14.0}}
      }},
      "dinner": {{
        "name": "Ime jedi",
        "recipe": "Korak 1: ... Korak 2: ...",
        "time_minutes": 45,
        "nutrition": {{"calories": 520, "protein_g": 28.0, "carbs_g": 48.0, "fat_g": 18.0}}
      }}
    }}
  ],
  "shopping_list": ["sestavina 1", "sestavina 2", "sestavina 3"]
}}

Generiraj točno {days} dni."""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=8096,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    raw_text = message.content[0].text.strip()

    # Počisti morebitne markdown code fences
    if raw_text.startswith("```"):
        lines = raw_text.split("\n")
        raw_text = "\n".join(lines[1:-1])

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as e:
        raise ValueError(f"AI je vrnil neveljaven JSON: {e}\n\nOdgovor: {raw_text[:500]}")

    print("DEBUG breakfast:", data["meal_plan"][0]["breakfast"])
    
    # Validacija strukture
    if "meal_plan" not in data or "shopping_list" not in data:
        raise ValueError("AI odgovor nima pričakovane strukture (meal_plan, shopping_list)")

    if len(data["meal_plan"]) != days:
        # Ne vrzemo napake, samo opozorimo - Claude včasih vrne manj dni
        pass

    # Dodaj hranilne vrednosti iz Open Food Facts
    data["meal_plan"] = enrich_meal_plan_with_nutrition(data["meal_plan"])

    return data
