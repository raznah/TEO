(() => {
    const panel = document.getElementById('daily-catch');
    let busy = false;
    let last = 0;
    async function refresh() {
        if (busy || document.hidden) return;
        busy = true;
        last = Date.now();
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 12000);
        try {
            const response = await fetch(panel.dataset.url, {signal: controller.signal});
            if (!response.ok) throw new Error('Daily Catch unavailable');
            const html = await response.text();
            const expanded = [...panel.querySelectorAll('details[open]')].map(el => el.dataset.route);
            panel.innerHTML = html;
            panel.querySelectorAll('details').forEach(el => { el.open = expanded.includes(el.dataset.route); });
        } catch {
            panel.textContent = 'Daily Catch unavailable. Reload to try again.';
        } finally {
            clearTimeout(timeout);
            document.dispatchEvent(new Event('catches-updated'));
            busy = false;
        }
    }
    function check() {
        const utc = ms => new Date(ms).toISOString().slice(0, 10);
        if (utc(last) !== utc(Date.now())) {
            panel.textContent = 'Checking the new UTC day…';
            document.dispatchEvent(new Event('catches-updated'));
            last = 0;
        }
        if (Date.now() - last >= 180000) refresh();
    }
    document.addEventListener('visibilitychange', check);
    setInterval(check, 15000);
    refresh();
})();
