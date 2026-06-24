// PLAN_ID je definiran v HTML templatu

async function loadPlan() {
    const container = document.getElementById('planDetail');

    try {
        const res = await fetch(`/api/meal-plans/${PLAN_ID}`);
        if (!res.ok) throw new Error('Jedilnik ni bil najden.');
        const plan = await res.json();
        renderPlan(container, plan);
    } catch (err) {
        container.innerHTML = `
            <div class="error-state">
                <p class="error-icon">⚠️</p>
                <p class="error-text">${err.message}</p>
                <a href="/" class="btn-retry">Nazaj na začetek</a>
            </div>`;
    }
}

function renderPlan(container, plan) {
    const restrictions = plan.dietary_restrictions.length > 0
        ? plan.dietary_restrictions.map(r => `<span class="meta-badge">🥗 ${r}</span>`).join('')
        : '';

    const shoppingItems = plan.shopping_list.map((item, i) => `
        <label class="shopping-item" id="shop-${i}">
            <input type="checkbox" onchange="toggleItem(${i})">
            <span>${item}</span>
        </label>
    `).join('');

    const mealTypes = [
        { key: 'breakfast', label: 'Zajtrk', icon: '☀️' },
        { key: 'lunch',     label: 'Kosilo', icon: '🍽' },
        { key: 'dinner',    label: 'Večerja', icon: '🌙' }
    ];

    const dayCards = plan.meal_plan_data.map((day) => {
        // Seštej kalorije za cel dan
        const dailyKcal = ['breakfast','lunch','dinner'].reduce((sum, key) => {
            return sum + (day[key]?.nutrition?.calories || 0);
        }, 0);
        const kcalBadge = dailyKcal > 0
            ? `<span class="day-kcal">🔥 ${dailyKcal} kcal / dan</span>`
            : '';
        const mealsHtml = mealTypes.map(({ key, label, icon }) => {
            const meal = day[key];
            const id = `recipe-${day.day}-${key}`;
            const n = meal.nutrition;
            const nutritionHtml = n && n.calories ? `
                <div class="nutrition-row">
                    <span class="nutr-badge nutr-kcal">🔥 ${n.calories} kcal</span>
                    <span class="nutr-badge nutr-protein">💪 ${n.protein_g}g beljakovin</span>
                    <span class="nutr-badge nutr-carbs">🌾 ${n.carbs_g}g OH</span>
                    <span class="nutr-badge nutr-fat">🫒 ${n.fat_g}g maščob</span>
                </div>` : '';
            return `
                <div class="meal-row">
                    <div class="meal-type">${icon} ${label}</div>
                    <div class="meal-content">
                        <div class="meal-name">${meal.name}</div>
                        <div class="meal-time">⏱ ${meal.time_minutes} min</div>
                        ${nutritionHtml}
                        <button class="meal-recipe-toggle" onclick="toggleRecipe('${id}', this)">
                            Pokaži recept
                        </button>
                        <div class="meal-recipe" id="${id}">${formatRecipe(meal.recipe)}</div>
                    </div>
                </div>`;
        }).join('');

        return `
            <div class="day-card">
                <div class="day-card-header">
                    <span class="day-label">${dayName(day.day)}</span>
                    ${kcalBadge}
                </div>
                <div class="day-meals">${mealsHtml}</div>
            </div>`;
    }).join('');

    container.innerHTML = `
        <div class="plan-header">
            <h1>${plan.title}</h1>
            <div class="plan-meta">
                <span class="meta-badge">👥 ${plan.servings} ${plan.servings === 1 ? 'oseba' : plan.servings < 5 ? 'osebe' : 'oseb'}</span>
                <span class="meta-badge">📅 ${plan.days} dni</span>
                ${restrictions}
            </div>
            <p class="plan-date">Ustvarjen ${formatDate(plan.created_at)}</p>
            <div class="plan-actions">
                <a href="/" class="btn-delete">← Nazaj</a>
                <button class="btn-delete" onclick="deletePlan(${plan.id})">🗑 Izbriši jedilnik</button>
            </div>
        </div>

        <div class="shopping-section">
            <h2>🛒 Nakupovalni seznam</h2>
            <div class="shopping-grid">${shoppingItems}</div>
        </div>

        <div class="days-list">${dayCards}</div>
    `;
}

function formatRecipe(text) {
    // Pretvori "Korak 1: ..." v bolj berljiv format
    return text
        .replace(/Korak (\d+):/g, '<strong>Korak $1:</strong>')
        .replace(/\n/g, '<br>');
}

function toggleRecipe(id, btn) {
    const el = document.getElementById(id);
    const isOpen = el.classList.toggle('open');
    btn.textContent = isOpen ? 'Skrij recept' : 'Pokaži recept';
}

function toggleItem(index) {
    const item = document.getElementById(`shop-${index}`);
    item.classList.toggle('checked');
}

async function deletePlan(id) {
    if (!confirm('Res želiš izbrisati ta jedilnik?')) return;

    const res = await fetch(`/api/meal-plans/${id}`, { method: 'DELETE' });
    if (res.ok) {
        window.location.href = '/history';
    } else {
        alert('Napaka pri brisanju.');
    }
}

loadPlan();
