(() => {
    const field = id => document.getElementById(id);
    const form = field('balances');
    const results = field('results');
    const status = field('status');
    const focus = field('focus');
    const syncIcon = () => { focus.dataset.currency = focus.value; };
    focus.addEventListener('change', syncIcon);
    window.addEventListener('pageshow', syncIcon);
    let active;
    const storageKey = 'teo.wallet.content.v1';
    function selected() {
        try {
            const saved = JSON.parse(localStorage.getItem(storageKey) || '[]');
            return Array.isArray(saved) ? saved : [];
        } catch { return []; }
    }
    const directory = field('directory') ? window.currencyDirectory(selected) : null;
    window.addEventListener('storage', event => {
        if (event.key === storageKey || event.key === null) {
            directory?.render();
            if (!field('refresh').disabled) calculate();
        }
    });
    const reset = () => {
        active?.abort();
        active = undefined;
        busy(false);
        results.replaceChildren();
        directory?.prices();
    };
    async function post(url, data) {
        active = new AbortController();
        const response = await fetch('/wallet/' + url, {
            method: 'POST', credentials: 'omit', redirect: 'error', cache: 'no-store',
            headers: {'Content-Type': 'application/json', 'X-TEO': 'wallet'},
            body: JSON.stringify(data), signal: active.signal
        });
        if (!response.ok) {
            if (url !== 'plan' && response.headers.get('content-type')?.includes('json')) throw new Error((await response.json()).error);
            throw new Error('Unable to calculate. Check your balances and local connection.');
        }
        return url === 'plan' ? response.text() : response.json();
    }
    function copper(id) {
        return field(id + '-g').valueAsNumber * 10000 +
               field(id + '-s').valueAsNumber * 100 + field(id + '-c').valueAsNumber;
    }
    async function calculate() {
        reset();
        if (!form.reportValidity()) return;
        const data = {coin: copper('coin'), reserve: copper('reserve')};
        for (const input of form.querySelectorAll('input:not(.coins input)')) {
            data[input.id] = input.valueAsNumber;
        }
        data.gifts ??= 0;
        data.exchange = form.dataset.mode === 'exchange';
        if (data.exchange) data.lockprice = Number(field('lockprice').value);
        data.access = selected();
        data.focus = field('focus').value;
        results.textContent = 'Checking Trading Post bids…';
        try {
            const html = await post('plan', data);
            results.innerHTML = html;
            directory?.prices();
        } catch (error) {
            if (error.name !== 'AbortError') results.textContent = error.message;
        }
    }
    function busy(value) {
        for (const id of ['once', 'refresh']) field(id).disabled = value;
    }
    async function sync(action, automatic = false) {
        const token = field('token');
        const importing = action === 'import';
        if (importing && !token.value.trim()) {
            status.textContent = 'Enter a new API key first.';
            return;
        }
        reset();
        busy(true);
        status.textContent = 'Reading wallet…';
        const pending = post(action, {catalogue: Boolean(directory), key: importing ? token.value.trim() : undefined});
        token.value = '';
        try {
            const response = await pending;
            if (action !== 'refresh') directory?.forgetScan();
            if (action !== 'refresh' && typeof BroadcastChannel === 'function') {
                const channel = new BroadcastChannel('teo.inventory.rules');
                channel.postMessage('account');
                channel.close();
            }
            if (response.saved === false) {
                status.textContent = 'Set up a key in Advanced Settings or enter balances manually.';
                return;
            }
            const wallet = action === 'import' ? response : response.balances;
            directory?.update(wallet.amounts);
            for (const [key, value] of Object.entries(wallet)) {
                if (key === 'amounts') continue;
                if (key === 'coin') {
                    field('coin-g').value = Math.floor(value / 10000);
                    field('coin-s').value = Math.floor(value / 100) % 100;
                    field('coin-c').value = value % 100;
                } else {
                    field(key).value = value;
                }
            }
            const source = {import: 'One-time import', refresh: 'Saved wallet refreshed'};
            status.textContent = source[action] + ' · ' + new Date().toLocaleTimeString();
            await calculate();
        } catch (error) {
            if (error.name !== 'AbortError') status.textContent = error.message;
        } finally {
            busy(false);
        }
    }
    field('once').onclick = () => sync('import');
    field('refresh').onclick = () => sync('refresh');
    if (typeof BroadcastChannel === 'function') {
        const channel = new BroadcastChannel('teo.inventory.rules');
        channel.onmessage = event => {
            if (event.data === 'account') {
                clear();
                status.textContent = 'Account changed. Refresh wallet to reload balances.';
            }
        };
    }
    results.addEventListener('click', async event => {
        const button = event.target.closest('[data-copy]');
        if (!button) return;
        try {
            await navigator.clipboard.writeText(button.dataset.copy);
            button.textContent = 'Copied';
            setTimeout(() => { button.textContent = 'Copy'; }, 1400);
        } catch { button.textContent = 'Select the code to copy'; }
    });
    form.onsubmit = event => { event.preventDefault(); calculate(); };
    form.oninput = () => { reset(); status.textContent = 'Balances edited. Compare again to refresh.'; };
    function clear() {
        reset();
        directory?.update(null);
        form.reset();
        syncIcon();
        field('token').value = '';
        status.textContent = '';
    }
    field('clear').onclick = () => {
        clear();
        status.textContent = 'Balances cleared. Manage your key in Advanced Settings.';
    };
    window.addEventListener('pageshow', () => sync('refresh', true));
    window.addEventListener('pagehide', clear);
})();
