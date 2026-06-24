async function loadHistory() {
    const container = document.getElementById('historyContainer');

    try {
        const res = await fetch('/api/meal-plans');
        const plans = await res.json();

        if (plans.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <p>🍽</p>
                    <p>Še nimaš shranjenih jedilnikov.</p>
                    <p><a href="/">Ustvari prvega →</a></p>
                </div>`;
            return;
        }

        container.innerHTML = plans.map(plan => {
            const restrictions = plan.dietary_restrictions
                .map(r => `<span class="meta-badge">${r}</span>`)
                .join('');

            return `
                <a href="/plan/${plan.id}" class="history-card">
                    <div class="history-card-title">${plan.title}</div>
                    <div class="history-card-meta">
                        <span class="meta-badge">👥 ${plan.servings}</span>
                        <span class="meta-badge">📅 ${plan.days} dni</span>
                        ${restrictions}
                    </div>
                    <div class="history-card-date">${formatDate(plan.created_at)}</div>
                </a>`;
        }).join('');

    } catch (err) {
        container.innerHTML = `<p style="color: var(--ink-muted); text-align:center; padding: 3rem;">Napaka pri nalaganju.</p>`;
    }
}

loadHistory();
