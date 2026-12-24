const menuToggle = document.querySelector('.teo-menu button');
menuToggle.addEventListener('click', () => {
    menuToggle.setAttribute('aria-expanded', String(menuToggle.getAttribute('aria-expanded') !== 'true'));
});

// One delegated handler also covers refreshed plans, catches and event rows.
document.addEventListener('click', async event => {
    const button = event.target.closest('button.wp-copy[data-copy]');
    if (!button || button.dataset.copying) return;
    button.dataset.copying = 'true';
    const original = button.textContent;
    const code = button.dataset.copy;
    try {
        await navigator.clipboard.writeText(code);
        button.textContent = 'Copied!';
        setTimeout(() => {
            button.textContent = original;
            delete button.dataset.copying;
        }, 1600);
    } catch {
        delete button.dataset.copying;
        window.prompt('Copy this waypoint and paste it into GW2 chat.', code);
    }
});
