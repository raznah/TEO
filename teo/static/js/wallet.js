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
    const choices = [...document.querySelectorAll('.content-choice')];
    const storageKey = 'teo.wallet.content.v1';
    const selected = () => choices.filter(box => box.checked).map(box => box.value);
    const storageWarning = () => {
        field('selection').textContent = 'Browser storage unavailable. Your choices apply to this page only.';
    };
    try {
        const saved = JSON.parse(localStorage.getItem(storageKey) || '[]');
        for (const box of choices) box.checked = Array.isArray(saved) && saved.includes(box.value);
    } catch { storageWarning(); }
    function changed() {
        try {
            localStorage.setItem(storageKey, JSON.stringify(selected()));
        } catch { storageWarning(); }
        calculate();
    }
    const reset = () => {
        active?.abort();
        active = undefined;
        busy(false);
        results.replaceChildren();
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
        } catch (error) {
            if (error.name !== 'AbortError') results.textContent = error.message;
        }
    }
    function busy(value) {
        for (const group of document.querySelectorAll('.access fieldset')) group.disabled = value;
        for (const id of ['load', 'once', 'refresh', 'forget', 'restore']) field(id).disabled = value;
    }
    async function sync(action, automatic = false) {
        const token = field('token');
        const importing = action === 'connect' || action === 'import';
        if (importing && !token.value.trim()) {
            status.textContent = 'Enter a new API key first.';
            return;
        }
        reset();
        busy(true);
        status.textContent = action === 'forget' ? 'Removing key…' : 'Reading wallet…';
        const pending = post(action, {key: importing ? token.value.trim() : undefined});
        token.value = '';
        try {
            const response = await pending;
            if (action !== 'refresh' && typeof BroadcastChannel === 'function') {
                const channel = new BroadcastChannel('teo.inventory.rules');
                channel.postMessage('account');
                channel.close();
            }
            if (action === 'forget') {
                clear();
                status.textContent = 'Saved key removed from this PC.';
                return;
            }
            if (response.saved === false) {
                status.textContent = automatic ? '' : 'No key saved. Use Save & import first.';
                return;
            }
            const wallet = action === 'import' ? response : response.balances;
            for (const [key, value] of Object.entries(wallet)) {
                if (key === 'coin') {
                    field('coin-g').value = Math.floor(value / 10000);
                    field('coin-s').value = Math.floor(value / 100) % 100;
                    field('coin-c').value = value % 100;
                } else {
                    field(key).value = value;
                }
            }
            const source = {connect: 'Key saved · Account, Wallet and Inventories verified', import: 'One-time import', refresh: 'Saved wallet refreshed'};
            status.textContent = source[action] + ' · ' + new Date().toLocaleTimeString();
            await calculate();
        } catch (error) {
            if (error.name !== 'AbortError') status.textContent = error.message;
        } finally {
            busy(false);
        }
    }
    for (const box of choices) box.onchange = changed;
    field('restore').onclick = () => {
        for (const box of choices) box.checked = false;
        changed();
    };
    field('load').onclick = () => sync('connect');
    field('once').onclick = () => sync('import');
    field('refresh').onclick = () => sync('refresh');
    field('forget').onclick = () => sync('forget');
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
        form.reset();
        syncIcon();
        field('token').value = '';
        status.textContent = '';
    }
    field('clear').onclick = () => {
        clear();
        status.textContent = 'Balances cleared. Use Forget key to remove a saved key.';
    };
    window.addEventListener('pageshow', () => sync('refresh', true));
    window.addEventListener('pagehide', clear);
})();
