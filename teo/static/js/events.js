(() => {
    const groups = [...document.querySelectorAll('.group')];
    const query = document.getElementById('query');
    const kind = document.getElementById('kind');
    const scope = document.getElementById('scope');
    const only = document.getElementById('only');
    const saved = JSON.parse(document.querySelector('main').dataset.saved);
    const favorites = new Set(saved.favorites || []);
    const contentKey = 'teo.wallet.content.v1';
    let access = saved.access || [];
    kind.value = saved.kind || '';
    scope.value = saved.scope || '';
    only.setAttribute('aria-pressed', String(Boolean(saved.only)));
    const normalize = value => value.toLowerCase().replaceAll('’', "'");
    const schedule = [...document.getElementById('schedule').content.children].map(node => {
        const name = node.querySelector('strong').textContent;
        const id = node.dataset.content;
        const label = [...scope.options].find(option => option.value === id).text;
        const aliases = id === 'S4' ? 'LWS4' : id === 'S5' ? 'LWS5 Season 5 IBS' : '';
        return {node, name, starts:node.dataset.starts.split(',').map(Number),
            text:normalize(node.textContent + ' ' + label + ' ' + aliases)};
    });
    let pending = Promise.resolve();
    function save() {
        const body = JSON.stringify({favorites:[...favorites], kind:kind.value, scope:scope.value,
            only:only.getAttribute('aria-pressed') === 'true', access});
        pending = pending.then(async () => {
            const response = await fetch('/events/preferences', {method:'POST', keepalive:true,
                headers:{'Content-Type':'application/json','X-TEO':'wallet'}, body});
            if (!response.ok) throw Error();
            document.getElementById('save-error').hidden = true;
        }).catch(() => { document.getElementById('save-error').hidden = false; });
    }
    function syncAccess() {
        try {
            const selected = JSON.parse(localStorage.getItem(contentKey));
            if (Array.isArray(selected) && JSON.stringify(selected) !== JSON.stringify(access)) {
                access = selected;
                save();
            }
        } catch { /* Continue with the last saved event selection. */ }
        tick();
    }
    const day = 86400;
    const pad = n => String(n).padStart(2, '0');
    function duration(seconds) {
        const hours = Math.floor(seconds / 3600);
        return (hours ? hours + ':' : '') + pad(Math.floor(seconds / 60) % 60) + ':' + pad(seconds % 60);
    }
    let previous = '';
    function tick() {
        const now = Math.floor(Date.now() / 1000);
        const midnight = now - now % day;
        const search = normalize(query.value.trim());
        const slots = [];
        const starred = only.getAttribute('aria-pressed') === 'true';
        let count = 0;
        schedule.forEach(({node, name, starts, text}, index) => {
            if (starred && !favorites.has(name)) return;
            const id = node.dataset.content;
            if (scope.value === 'mine' ? id !== 'Core' && !access.includes(id) :
                scope.value && scope.value !== id) return;
            if ((kind.value && node.dataset.kind !== kind.value) || !text.includes(search)) return;
            count++;
            const times = starts.map(m => midnight + m * 60);
            const next = times.findIndex(t => t > now);
            const last = next === 0 ? times.at(-1) - day : times[next < 0 ? times.length - 1 : next - 1];
            const start = next < 0 ? times[0] + day : times[next];
            if (now - last < 600) slots.push({node, index, at:last, group:0});
            slots.push({node, index, at:start, group:start - now <= 900 ? 1 : 2});
        });
        const summary = count + ' events · ' + favorites.size + ' favorites' +
            (scope.value === 'mine' ? ' · Core + selected content' : '');
        const counts = document.getElementById('counts');
        if (counts.textContent !== summary) counts.textContent = summary;
        slots.sort((a,b) => a.at - b.at);
        const signature = JSON.stringify(slots.map(s => [s.index,s.at,s.group]));
        if (signature !== previous) {
            previous = signature;
            for (const section of groups) {
                section.hidden = true;
                section.querySelector('.rows').replaceChildren();
            }
            document.getElementById('empty').hidden = slots.length > 0;
            for (const {node, at, group} of slots) {
                const row = node.cloneNode(true);
                const date = new Date(at * 1000);
                const time = row.querySelector('time');
                time.dateTime = date.toISOString();
                time.textContent = date.toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'});
                time.title = date.toUTCString();
                groups[group].hidden = false;
                groups[group].querySelector('.rows').append(row);
            }
        }
        document.querySelectorAll('.rows .star').forEach((button,i) => {
            const on = favorites.has(schedule[slots[i].index].name);
            if (button.getAttribute('aria-pressed') !== String(on)) {
                button.setAttribute('aria-pressed', String(on));
                button.textContent = on ? '★' : '☆';
            }
        });
        document.querySelectorAll('.rows b').forEach((clock,i) => {
            const delta = slots[i].at - now;
            clock.textContent = delta > 0 ? 'In ' + duration(delta) : duration(-delta) + ' ago';
        });
    }
    query.addEventListener('input', tick);
    function change() { tick(); save(); }
    for (const select of [kind, scope]) select.addEventListener('change', change);
    only.onclick = () => {
        only.setAttribute('aria-pressed', String(only.getAttribute('aria-pressed') !== 'true'));
        change();
    };
    document.getElementById('reset').onclick = () => {
        kind.value = scope.value = query.value = '';
        only.setAttribute('aria-pressed', 'false');
        change();
        query.focus();
    };
    document.addEventListener('click', event => {
        const button = event.target.closest('.star');
        if (!button) return;
        const name = button.closest('article').querySelector('strong').textContent;
        if (favorites.has(name)) favorites.delete(name);
        else favorites.add(name);
        change();
        if (!button.isConnected) only.focus();
    });
    window.addEventListener('storage', event => { if (event.key === contentKey) syncAccess(); });
    window.addEventListener('pageshow', syncAccess);
    document.addEventListener('visibilitychange', tick);
    tick();
    setInterval(tick, 1000);
})();
