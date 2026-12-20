(() => {
    // Seconds since the start of a two-hour UTC cycle.
    function phase(seconds, region) {
        const [dawn, day, dusk, night] = region === 'cantha'
            ? [35, 40, 95, 100] : [25, 30, 100, 105];
        const steps = [[dawn, 'Night'], [day, 'Dawn'], [dusk, 'Day'],
                       [night, 'Dusk'], [120 + dawn, 'Night']];
        const [end, name] = steps.find(([limit]) => seconds < limit * 60);
        return {name, left: end * 60 - seconds};
    }

    function tick() {
        const now = Math.floor(Date.now() / 1000) % 7200;
        document.querySelectorAll('[data-clock]').forEach(node => {
            const {name, left} = phase(now, node.dataset.clock);
            node.textContent = name + ' · ' + Math.floor(left / 60) + 'm ' +
                String(left % 60).padStart(2, '0') + 's left';
        });
        document.querySelectorAll('[data-window]').forEach(node => {
            const {name} = phase(now, node.dataset.cycle);
            const windowName = node.dataset.window;
            const twilight = name === 'Dawn' || name === 'Dusk';
            const open = twilight || windowName === 'any' || windowName === name.toLowerCase();
            node.textContent = name + (open ? ' · Fish now' : ' · Outside window');
            node.classList.toggle('open-window', open);
        });
    }

    function money(copper) {
        if (!Number.isFinite(copper)) return 'Unavailable';
        return Math.floor(copper / 10000) + 'g ' + Math.floor(copper / 100) % 100 +
            's ' + copper % 100 + 'c';
    }

    const market = document.getElementById('market');
    let prices = {};
    function proceeds() {
        if (!market) return;
        const row = document.querySelector('[data-ambergris]');
        const amber = Number(row?.dataset.ambergris);
        const fillet = Number(row?.dataset.fillets);
        const gross = (amber ? prices.ambergris * amber : 0) + (fillet ? prices.fillet * fillet : 0);
        document.getElementById('net').textContent = amber || fillet ? money(Math.floor(gross * 0.85)) : '—';
    }

    async function updatePrices() {
        if (document.hidden) return;
        const note = document.getElementById('market-note');
        try {
            const result = await fetch(market.dataset.url, {cache: 'no-store', signal: AbortSignal.timeout(9000)});
            if (!result.ok) throw new Error();
            const data = await result.json();
            prices = data.bids;
            note.textContent = Object.keys(prices).length
                ? 'Selected trades after 15% fees, before costs · ' + data.checked
                : 'No buy orders available. Retrying shortly.';
        } catch {
            prices = {};
            note.textContent = 'Trading Post unavailable. Retrying shortly.';
        }
        for (const key of ['ambergris', 'fillet']) document.getElementById(key).textContent = money(prices[key]);
        proceeds();
    }

    document.addEventListener('click', async event => {
        const button = event.target.closest('[data-copy]');
        if (!button) return;
        const original = button.dataset.label ||= button.textContent;
        try {
            await navigator.clipboard.writeText(button.dataset.copy);
            button.textContent = 'Copied!';
            setTimeout(() => { button.textContent = original; }, 1600);
        } catch {
            button.textContent = button.dataset.copy;
        }
    });
    tick();
    setInterval(tick, 1000);
    if (market) {
        document.addEventListener('catches-updated', () => { tick(); proceeds(); });
        document.addEventListener('visibilitychange', updatePrices);
        updatePrices();
        setInterval(updatePrices, 60000);
    }
})();
