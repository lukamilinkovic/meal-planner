"""
Servis za pridobivanje hranilnih vrednosti iz Open Food Facts API.
Brezplačen, brez registracije, brez API ključa.

API dokumentacija: https://wiki.openfoodfacts.org/API
"""
import urllib.request
import urllib.parse
import json
import time

# Preprosta cache (v pomnilniku) - da ne kličemo API za isto sestavino večkrat
_cache: dict[str, dict] = {}


def get_nutrition_for_ingredient(ingredient: str) -> dict | None:
    """
    Poišče hranilne vrednosti za sestavino na Open Food Facts.

    Vrne dict s kcal, beljakovinami, ogljikovimi hidrati in maščobami
    na 100g — ali None, če sestavina ni najdena.
    """
    clean = ingredient.strip().lower()

    if clean in _cache:
        return _cache[clean]

    try:
        encoded = urllib.parse.quote(clean)
        url = (
            f"https://world.openfoodfacts.org/cgi/search.pl"
            f"?search_terms={encoded}"
            f"&search_simple=1"
            f"&action=process"
            f"&json=1"
            f"&page_size=1"
            f"&fields=product_name,nutriments"
        )

        req = urllib.request.Request(url, headers={"User-Agent": "MealPlannerApp/1.0"})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())

        products = data.get("products", [])
        if not products:
            _cache[clean] = None
            return None

        nutriments = products[0].get("nutriments", {})

        result = {
            "calories_per_100g":  round(nutriments.get("energy-kcal_100g", 0)),
            "protein_per_100g":   round(nutriments.get("proteins_100g", 0), 1),
            "carbs_per_100g":     round(nutriments.get("carbohydrates_100g", 0), 1),
            "fat_per_100g":       round(nutriments.get("fat_100g", 0), 1),
        }

        _cache[clean] = result
        return result

    except Exception:
        # Če API ne odgovori ali pride do napake — tiho vrnemo None
        _cache[clean] = None
        return None


def get_nutrition_for_meal(meal_name: str, ingredients_in_meal: list[str]) -> dict:
    """
    Pridobi skupne hranilne vrednosti za jed na podlagi njenih sestavin.
    Predpostavi povprečno porcijo 300g na osebo.

    Vrne dict z vsotami ali None vrednostmi, če podatki niso dostopni.
    """
    total = {"calories": 0, "protein_g": 0, "carbs_g": 0, "fat_g": 0}
    found_any = False

    for ingredient in ingredients_in_meal:
        nutrition = get_nutrition_for_ingredient(ingredient)
        if nutrition:
            found_any = True
            # Predpostavljamo ~80g te sestavine na porcijo (skupaj ~300g za 3-4 sestavine)
            portion_g = 80
            total["calories"]  += nutrition["calories_per_100g"]  * portion_g / 100
            total["protein_g"] += nutrition["protein_per_100g"]   * portion_g / 100
            total["carbs_g"]   += nutrition["carbs_per_100g"]     * portion_g / 100
            total["fat_g"]     += nutrition["fat_per_100g"]        * portion_g / 100

        # Majhna pavza, da ne preobremenimo API
        time.sleep(0.1)

    if not found_any:
        return {"calories": None, "protein_g": None, "carbs_g": None, "fat_g": None}

    return {
        "calories":  round(total["calories"]),
        "protein_g": round(total["protein_g"], 1),
        "carbs_g":   round(total["carbs_g"], 1),
        "fat_g":     round(total["fat_g"], 1),
    }


def enrich_meal_plan_with_nutrition(meal_plan: list[dict]) -> list[dict]:
    """
    Doda hranilne vrednosti vsaki jedi v jedilniku.
    Kliče Open Food Facts za vsako jed.

    meal_plan: seznam dnevnih načrtov (iz Claude AI odgovora)
    Vrne posodobljen seznam z dodanimi "nutrition" polji.
    """
    meal_types = ["breakfast", "lunch", "dinner"]

    for day in meal_plan:
        for meal_type in meal_types:
            meal = day.get(meal_type, {})
            if not meal:
                continue

            # Iz imena jedi izluščimo sestavine za iskanje
            # (enostavna hevristika — besede iz imena jedi)
            meal_name = meal.get("name", "")
            words = [w for w in meal_name.lower().split() if len(w) > 3]

            nutrition = get_nutrition_for_meal(meal_name, words[:3])  # max 3 sestavine
            meal["nutrition"] = nutrition

    return meal_plan
