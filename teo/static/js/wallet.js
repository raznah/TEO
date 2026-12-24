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
    const ticketKey = 'teo.wallet.ticket';
    const account = field('account-sync');
    let running = false, profile, epoch = 0;
    function ticket(value) {
        try {
            if (value) sessionStorage.setItem(ticketKey, value);
            else if (value === null) sessionStorage.removeItem(ticketKey);
            return sessionStorage.getItem(ticketKey);
        } catch { return null; }
    }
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
        for (const id of ['once', 'refresh']) field(id).disabled = value || running;
        if (account) account.disabled = value || running || profile === undefined;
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
        const pending = post(action, {catalogue: Boolean(directory), session: !importing,
            reuse: automatic ? ticket() : null, key: importing ? token.value.trim() : undefined});
        token.value = '';
        try {
            const response = await pending;
            ticket(response.ticket || null);
            if (action !== 'refresh') {
                directory?.forgetScan();
                if (account) {
                    profile = undefined;
                    field('account-summary').textContent = 'One-time wallet. Refresh saved wallet before refreshing the account.';
                    field('account-report').hidden = true;
                }
            }
            if (action !== 'refresh' && typeof BroadcastChannel === 'function') {
                const channel = new BroadcastChannel('teo.inventory.rules');
                channel.postMessage('account');
                channel.close();
            }
            if (response.saved === false) {
                if (account) profile = undefined;
                status.textContent = 'Set up a key in Advanced Settings or enter balances manually.';
                return;
            }
            if (account && !importing && profile === undefined) await loadProfile();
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
            status.textContent = (response.reused ? 'Saved wallet · cached' : source[action]) +
                ' · ' + new Date(response.checked || Date.now()).toLocaleTimeString();
            await calculate();
            return response.checked;
        } catch (error) {
            if (error.name !== 'AbortError') {
                status.textContent = error.message;
                if (account && automatic && profile === undefined) {
                    try { await loadProfile(); } catch { /* Leave unavailable. */ }
                }
            }
        } finally {
            busy(false);
        }
    }
    async function request(path, data) {
        const response = await fetch('/wallet/'+path, {
            method:'POST', credentials:'omit', cache:'no-store', redirect:'error',
            headers:{'Content-Type':'application/json','X-TEO':'wallet'},
            body:JSON.stringify(data)
        });
        return response.json();
    }
    async function loadProfile() {
        const start = epoch;
        const data = await request('sources', {});
        if (start !== epoch) throw new DOMException('Changed account','AbortError');
        if (data.error) {
            field('account-summary').textContent = data.error;
            return;
        }
        profile = data.selection;
        const sources = profile?.sources.map(id => id === 'bank' ? 'Bank' : 'Material Storage');
        field('account-summary').textContent = field('account-summary').dataset.selection = profile ?
            'Refresh account · Wallet + '+[...sources, ...profile.characters].join(' + ') :
            'Refresh account uses Wallet and this tab’s selected sources. Remember sources in Inventory.';
    }
    if (account) account.onclick = async () => {
        if (running || profile === undefined) return;
        const start = epoch;
        const report = field('source-report');
        const panel = field('account-report');
        const summary = field('account-summary');
        const items = field('refresh-items');
        const reviewKey = 'teo.inventory.review.v1';
        const sourcesKey = 'teo.inventory.sources.v1';
        const line = text => {
            const row = document.createElement('p');
            row.textContent = text;
            report.append(row);
        };
        const describe = row => line(row.name+' · '+(row.ok ? 'Updated' : 'Failed')+' · '+
            new Date(row.checked).toLocaleTimeString());
        running = true;
        const wasDisabled = items.disabled;
        items.disabled = field('clear').disabled = true;
        busy(true);
        report.replaceChildren();
        panel.hidden = false;
        panel.open = false;
        const heading = summary.dataset.selection || '';
        summary.textContent = 'Refreshing account…';
        try {
            const saved = JSON.parse(sessionStorage.getItem(reviewKey) || '{}');
            const sources = JSON.parse(sessionStorage.getItem(sourcesKey) || '[]');
            const scan = profile || (!wasDisabled && !saved.oneTime && (sources.length || saved.review));
            const checked = await sync('refresh');
            if (start !== epoch) return;
            describe({name:'Wallet', ok:Boolean(checked), checked:checked || Date.now()});
            let failed = !checked;
            if (scan && profile !== undefined) {
                const result = await request('inventory', {action:'account', selection:profile,
                    review:profile ? undefined : saved.review, sources});
                if (start !== epoch) return;
                for (const row of result.progress || []) describe(row);
                if (result.error) {
                    failed = true;
                    line(result.error+' Earlier inventory may be stale.');
                } else {
                    failed ||= result.progress.some(row => !row.ok);
                    sessionStorage.setItem(sourcesKey, JSON.stringify(result.sources));
                    sessionStorage.setItem(reviewKey, JSON.stringify({review:result.review, finder:true}));
                    await directory.restoreScan();
                }
            } else line('No saved inventory sources selected for refresh.');
            if (start !== epoch) return;
            summary.textContent = (failed ? 'Some updates failed. ' : 'Updated. ')+heading;
            panel.open = failed;
        } catch {
            if (start === epoch) {
                summary.textContent = 'Refresh incomplete. Reload Wallet and check selected sources.';
                panel.open = true;
            }
        } finally {
            running = false;
            field('clear').disabled = false;
            if (start === epoch && items.disabled) items.disabled = wasDisabled;
            busy(false);
        }
    };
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
        epoch++;
        if (account) {
            profile = undefined;
            field('account-summary').textContent = '';
            field('source-report').replaceChildren();
            field('account-report').hidden = true;
        }
        reset();
        directory?.update(null);
        form.reset();
        syncIcon();
        field('token').value = '';
        status.textContent = '';
    }
    field('clear').onclick = () => {
        ticket(null);
        clear();
        status.textContent = 'Balances cleared. Manage your key in Advanced Settings.';
    };
    window.addEventListener('pageshow', () => sync('refresh', true));
    window.addEventListener('pagehide', clear);
})();
