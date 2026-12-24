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
            if (!running && !field('refresh').disabled) calculate();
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
        if (profile?.characters.length) sources.push(profile.characters.length+' selected character'+(profile.characters.length === 1 ? '' : 's'));
        field('account-summary').textContent = profile ?
            'Refresh account · Wallet + '+sources.join(' + ') :
            'Refresh account uses Wallet and this tab’s selected sources. Remember sources in Inventory.';
    }
    async function followRefresh(startNew) {
        if (running) return;
        const start = epoch;
        const report = field('source-report');
        const panel = field('account-report');
        const summary = field('account-summary') || status;
        const bar = field('refresh-progress');
        const items = field('refresh-items');
        const wasDisabled = items?.disabled;
        function progress(job) {
            const done = job.progress.length;
            const good = job.progress.filter(row => row.ok).length;
            const failed = job.error || good !== job.total;
            summary.textContent = job.done ?
                good+'/'+job.total+' sources updated'+(failed ? ' · Check refresh details' : '') :
                done+'/'+job.total+' sources checked · '+(done === job.total ? 'Finishing inventory…' : 'Refreshing…');
            if (!panel) return;
            bar.hidden = job.done;
            bar.max = job.total;
            bar.value = done;
            panel.hidden = false;
            if (job.done) panel.open = Boolean(failed);
            report.replaceChildren();
            for (const row of job.progress) {
                const line = document.createElement('p');
                line.textContent = row.name+' · '+(row.ok ? 'Updated' : 'Failed')+' · '+
                    new Date(row.checked).toLocaleTimeString();
                report.append(line);
            }
            if (job.error) report.append(document.createTextNode(job.error+' Earlier inventory may be stale.'));
        }
        running = true;
        field('clear').disabled = form.inert = true;
        if (items) items.disabled = true;
        busy(true);
        summary.textContent = 'Starting account refresh…';
        if (panel) { panel.open = false; panel.hidden = true; }
        try {
            let selection;
            if (startNew) {
                const saved = JSON.parse(sessionStorage.getItem('teo.inventory.review.v1') || '{}');
                selection = {selection:profile};
                if (!profile && !wasDisabled && !saved.oneTime) {
                    selection.review = saved.review;
                    selection.sources = JSON.parse(sessionStorage.getItem('teo.inventory.sources.v1') || '[]');
                }
            }
            const result = await accountJob.follow(progress, selection);
            if (!result || start !== epoch) return;
            if (directory && result.review) await directory.restoreScan();
            if (start !== epoch) return;
            if (result.ticket) {
                await sync('refresh', true);
                if (account && start === epoch) progress(result);
            } else {
                status.textContent = 'Wallet refresh failed. Earlier balances may be stale.';
                if (account && profile === undefined) await loadProfile();
                if (account && start === epoch) progress(result);
            }
        } catch (error) {
            if (start === epoch) {
                summary.textContent = error.message;
                if (account && profile === undefined) {
                    await sync('refresh', true);
                    summary.textContent = error.message;
                }
            }
        } finally {
            if (bar) bar.hidden = true;
            running = false;
            field('clear').disabled = form.inert = false;
            if (items && start === epoch && items.disabled) items.disabled = wasDisabled;
            busy(false);
        }
    }
    if (account) account.onclick = () => followRefresh(true);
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
        accountJob.stop();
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
    window.addEventListener('pageshow', () => {
        running = false;
        field('clear').disabled = form.inert = false;
        if (accountJob.current()) followRefresh(false);
        else sync('refresh', true);
    });
    window.addEventListener('pagehide', clear);
})();
