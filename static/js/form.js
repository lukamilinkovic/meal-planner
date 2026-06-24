// ─── Tag input za sestavine ───────────────────────────────────────────────────

const tagContainer = document.getElementById('tagContainer');
const ingredientInput = document.getElementById('ingredientInput');
let ingredients = [];

function addIngredient(value) {
    const clean = value.trim().toLowerCase();
    if (!clean || ingredients.includes(clean)) return;
    ingredients.push(clean);
    renderTags();
}

function removeIngredient(value) {
    ingredients = ingredients.filter(i => i !== value);
    renderTags();
}

function renderTags() {
    tagContainer.innerHTML = '';
    ingredients.forEach(ing => {
        const tag = document.createElement('span');
        tag.className = 'tag';
        tag.innerHTML = `${ing} <button class="tag-remove" aria-label="Odstrani ${ing}">×</button>`;
        tag.querySelector('.tag-remove').addEventListener('click', () => removeIngredient(ing));
        tagContainer.appendChild(tag);
    });
}

ingredientInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ',') {
        e.preventDefault();
        addIngredient(ingredientInput.value.replace(',', ''));
        ingredientInput.value = '';
    }
    if (e.key === 'Backspace' && ingredientInput.value === '' && ingredients.length > 0) {
        removeIngredient(ingredients[ingredients.length - 1]);
    }
});

ingredientInput.addEventListener('blur', () => {
    if (ingredientInput.value.trim()) {
        addIngredient(ingredientInput.value);
        ingredientInput.value = '';
    }
});

// Klik na wrapper fokusira input
document.querySelector('.tag-input-wrapper').addEventListener('click', () => {
    ingredientInput.focus();
});

// ─── Number input (+/-) ───────────────────────────────────────────────────────

document.querySelectorAll('.num-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        const targetId = btn.dataset.target;
        const input = document.getElementById(targetId);
        const min = parseInt(input.min);
        const max = parseInt(input.max);
        let val = parseInt(input.value);

        if (btn.dataset.action === 'inc') val = Math.min(val + 1, max);
        if (btn.dataset.action === 'dec') val = Math.max(val - 1, min);

        input.value = val;
    });
});

// ─── Form submit ──────────────────────────────────────────────────────────────

const form = document.getElementById('mealPlanForm');
const loadingState = document.getElementById('loadingState');
const errorState = document.getElementById('errorState');
const errorText = document.getElementById('errorText');

form.addEventListener('submit', async (e) => {
    e.preventDefault();

    // Validacija
    if (ingredients.length === 0) {
        ingredientInput.focus();
        ingredientInput.placeholder = '⚠ Dodaj vsaj eno sestavino!';
        return;
    }

    const title = document.getElementById('title').value.trim();
    if (!title) {
        document.getElementById('title').focus();
        return;
    }

    const servings = parseInt(document.getElementById('servings').value);
    const days = parseInt(document.getElementById('days').value);
    const restrictions = Array.from(document.querySelectorAll('input[name="restrictions"]:checked'))
                              .map(cb => cb.value);

    // Pokaži loading
    form.classList.add('hidden');
    loadingState.classList.remove('hidden');

    try {
        const response = await fetch('/api/meal-plans', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                title,
                ingredients,
                servings,
                dietary_restrictions: restrictions,
                days
            })
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || `Napaka ${response.status}`);
        }

        const plan = await response.json();
        // Preusmeri na stran z jedilnikom
        window.location.href = `/plan/${plan.id}`;

    } catch (err) {
        loadingState.classList.add('hidden');
        errorState.classList.remove('hidden');
        errorText.textContent = err.message || 'Prišlo je do neznane napake. Preveri API ključ in poskusi znova.';
    }
});

function resetForm() {
    errorState.classList.add('hidden');
    form.classList.remove('hidden');
}
