// Skupne pomožne funkcije

function formatDate(isoString) {
    const date = new Date(isoString);
    return date.toLocaleDateString('sl-SI', {
        day: 'numeric',
        month: 'long',
        year: 'numeric'
    });
}

function dayName(dayNumber) {
    const dni = ['Ponedeljek', 'Torek', 'Sreda', 'Četrtek', 'Petek', 'Sobota', 'Nedelja'];
    return dni[(dayNumber - 1) % 7] || `Dan ${dayNumber}`;
}
