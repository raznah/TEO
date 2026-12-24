(() => {
    const field = id => document.getElementById(id);
    const selected = selector => [...document.querySelectorAll(selector)].map(i => i.value);
    const titles = {mounts:'Mounts', masteries:'Trained masteries', characters:'Characters'};
    const labels = {unlocks:'Unlocks', progression:'Progression', characters:'Characters'};
    const node = (tag, text) => {
        const element = document.createElement(tag);
        element.textContent = text;
        return element;
    };
    async function post(url, data, signal) {
        const response = await fetch(url, {method:'POST', signal,
            headers:{'Content-Type':'application/json','X-TEO':'wallet'}, body:JSON.stringify(data)});
        if (response.status === 204) return;
        const body = await response.json();
        if (!response.ok) throw new Error(body.error || 'Request failed. Please retry.');
        return body;
    }
    // Remember layout only. Deep links reveal the requested panel.
    for (const panel of document.querySelectorAll('main details[id]')) {
        const key = 'teo.settings.panel.v1.' + panel.id;
        try {
            if (localStorage.getItem(key) === 'open') panel.open = true;
        } catch { /* Panels still work with browser storage disabled. */ }
        let previous = panel.open;
        panel.addEventListener('toggle', () => {
            if (panel.open === previous) return;
            previous = panel.open;
            try {
                if (panel.open) localStorage.setItem(key, 'open');
                else localStorage.removeItem(key);
            } catch { /* Layout persistence is optional. */ }
        });
    }
    function reveal() {
        const panel = document.getElementById(location.hash.slice(1));
        if (panel?.tagName === 'DETAILS') {
            panel.open = true;
            panel.scrollIntoView();
        }
    }
    window.addEventListener('hashchange', reveal);
    reveal();

    const prefs = field('interests');
    if (prefs) {
        const notice = field('notice');
        prefs.onchange = () => { notice.textContent = 'Unsaved changes'; };
        field('neutral').onclick = () => {
            for (const select of prefs.querySelectorAll('select')) select.value = '';
            notice.textContent = 'Save to reset play style and interests.';
        };
        prefs.onsubmit = async event => {
            event.preventDefault();
            const values = Object.fromEntries(new FormData(prefs));
            const controls = prefs.querySelectorAll('button,select');
            controls.forEach(el => el.disabled = true);
            try {
                await post('/preferences', values);
                notice.textContent = 'Play style and interests saved.';
            } catch { notice.textContent = 'Preferences were not saved. Try again.'; }
            finally { controls.forEach(el => el.disabled = false); }
        };
    }

    let eventAccessWrite = Promise.resolve();
    function rememberEventAccess(access) {
        eventAccessWrite = eventAccessWrite.then(async () => {
            const response = await fetch('/events/preferences', {method:'POST', keepalive:true,
                headers:{'Content-Type':'application/json','X-TEO':'wallet'},
                body:JSON.stringify({access})});
            if (!response.ok) throw Error();
        }).catch(() => {
            field('selection').textContent = 'Saved in this browser. Open Events to retry saving for restart.';
        });
    }
    function choices(selector, key, tabOnly, message) {
        const boxes = [...document.querySelectorAll(selector)];
        const storage = () => tabOnly ? sessionStorage : localStorage;
        function restore() {
            let ids = [];
            try {
                const stored = JSON.parse(storage().getItem(key) || '[]');
                if (Array.isArray(stored)) ids = stored;
            } catch { field(message).textContent = 'Unable to load these choices.'; }
            boxes.forEach(box => box.checked = ids.includes(box.value));
        }
        function save() {
            try {
                if (tabOnly) sessionStorage.removeItem('teo.inventory.review.v1');
                const ids = selected(selector + ':checked');
                storage().setItem(key, JSON.stringify(ids));
                if (!tabOnly) rememberEventAccess(ids);
                field(message).textContent = tabOnly ? 'Saved for this tab.' : 'Saved in this browser.';
            } catch {
                restore();
                field(message).textContent = 'Unable to save. Check browser storage permissions.';
            }
        }
        boxes.forEach(box => box.onchange = save);
        window.addEventListener('pageshow', restore);
        window.addEventListener('storage', e => { if (e.key === key) restore(); });
        restore();
        return () => { boxes.forEach(box => box.checked = false); save(); };
    }
    field('restore').onclick = choices('.content-choice','teo.wallet.content.v1',false,'selection');
    choices('.source','teo.inventory.sources.v1',true,'source-state');

    const input = field('new-key');
    window.addEventListener('pagehide', () => { input.value = ''; });
    async function manageKey(forget) {
        if (forget && !confirm('Forget the saved API key for this Windows user?')) return;
        const key = input.value.trim();
        input.value = '';
        const status = field('key-state');
        if (!forget && !key) { status.textContent = 'Enter a new key first.'; return; }
        input.disabled = field('connect-key').disabled = field('forget-key').disabled = true;
        status.textContent = forget ? 'Removing key…' : 'Checking permissions…';
        clear();
        try {
            await post(forget ? '/wallet/forget' : '/wallet/connect', forget ? {} : {key});
            if (typeof BroadcastChannel === 'function') {
                const channel = new BroadcastChannel('teo.inventory.rules');
                channel.postMessage('account');
                channel.close();
            }
            clear();
            status.textContent = forget ? 'Saved key removed.' : 'Key verified and saved.';
        } catch { status.textContent = 'Could not update the key. Check permissions and try again.'; }
        finally { input.disabled = field('connect-key').disabled = field('forget-key').disabled = false; }
    }
    field('connect-key').onclick = () => manageKey(false);
    field('forget-key').onclick = () => manageKey(true);
    function render(name, section) {
        const card = document.createElement('section');
        const rows = section.rows || [];
        card.append(node('h2', titles[name] + (section.state === 'ok' ? ' · ' + rows.length : '')));
        if (section.state === 'permission') {
            card.append(node('p', 'This key needs ' + labels[section.permission] + ' permission for this section.'));
        } else if (section.state !== 'ok') {
            card.append(node('p', 'Unavailable. Retry later. Your unlocks are unknown.'));
        } else if (!rows.length) {
            card.append(node('p', 'No entries reported by Guild Wars 2.'));
        } else {
            const list = document.createElement('ul');
            for (const row of rows) {
                const item = node('li', name === 'mounts' ? row : row.name);
                if (name === 'characters') item.append(node('span', row.profession ?
                    row.profession + ' · Level ' + row.level : 'Details unavailable. Retry later.'));
                if (name === 'masteries') item.append(node('span', 'Trained ' + row.trained +
                    (row.total ? '/' + row.total : '') + (row.latest ? ' · ' + row.latest : '')));
                list.append(item);
            }
            card.append(list);
        }
        field('results').append(card);
    }
    let active;
    function clear() {
        active?.abort();
        field('report').hidden = true;
        field('results').replaceChildren();
        field('temporary').value = '';
        field('fishing').textContent = '';
        field('scan-message').textContent = '';
        field('check').disabled = false;
    }
    field('clear-scan').onclick = clear;
    window.addEventListener('pagehide', clear);
    field('check').onclick = async () => {
        const sections = selected('.scope:checked');
        if (!sections.length) {
            field('scan-message').textContent = 'Select at least one section.';
            return;
        }
        const key = field('temporary').value.trim();
        clear();
        active = new AbortController();
        const signal = active.signal;
        field('check').disabled = true;
        field('scan-message').textContent = 'Checking the selected sections…';
        try {
            const result = await post('/wallet/capabilities', key ? {sections,key} : {sections}, signal);
            if (signal.aborted) return;
            field('fishing').textContent = result.fishing;
            for (const name of sections) render(name, result.sections[name]);
            field('report').hidden = false;
            field('scan-message').textContent = 'Checked at ' + new Date().toLocaleTimeString() +
                (key ? ' · One-time key' : ' · Saved Wallet key');
        } catch (error) {
            if (!signal.aborted) field('scan-message').textContent = error.message;
        } finally {
            if (!signal.aborted) field('check').disabled = false;
        }
    };
    const manual = [...document.querySelectorAll('.manual')];
    const dirty = () => {field('manual-message').textContent = 'Unsaved changes.';};
    manual.forEach(input => input.onchange = dirty);
    field('reset-manual').onclick = () => {
        manual.forEach(input => input.checked = false);
        dirty();
    };
    field('save-manual').onclick = async () => {
        field('save-manual').disabled = true;
        const keys = selected('.manual:checked');
        try {
            await post('/planner/equipment', {keys, visible:selected('.manual')});
            field('manual-message').textContent = keys.join() === selected('.manual:checked').join()
                ? 'Saved for Planner.' : 'Additional changes are unsaved.';
        } catch {
            field('manual-message').textContent = 'Could not save your settings. Try again.';
        } finally {
            field('save-manual').disabled = false;
        }
    };
})();
