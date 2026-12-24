(() => {
    const el = id => document.getElementById(id);
    const sources = ['bank', 'materials'];
    const selected = () => sources.filter(id => el(id).checked);
    const fmt = n => n.toLocaleString('en-US');
    const money = n => fmt(Math.floor(n / 10000)) + 'g ' +
        String(Math.floor(n / 100) % 100).padStart(2, '0') + 's ' +
        String(n % 100).padStart(2, '0') + 'c';
    const node = (tag, text) => {
        const element = document.createElement(tag);
        element.textContent = text;
        return element;
    };
    const updates = typeof BroadcastChannel === 'function' ? new BroadcastChannel('teo.inventory.rules') : null;
    let rows = [], rules = {}, generation = 0, pending, editing;
    function hideSales() {
        el('sales').hidden = true;
        el('list').replaceChildren();
        el('total').textContent = '';
    }
    const characters = () => el('bags').checked ?
        [...el('characters').querySelectorAll('input:checked')].map(box => box.value) : [];
    const canScan = () => el('bags').checked ? characters().length > 0 : selected().length > 0;
    const placeName = id => id === 'bank' ? 'Bank' : id === 'materials' ? 'Material Storage' : id.slice(5);
    let holdings = [];
    function switchView(finder) {
        el('finder').hidden = !finder;
        el('review').hidden = finder;
        el('sales').hidden = finder || !el('total').textContent;
        el('find-view').setAttribute('aria-pressed', String(finder));
        el('sell-view').setAttribute('aria-pressed', String(!finder));
    }
    el('find-view').onclick = () => switchView(true);
    el('sell-view').onclick = () => switchView(false);
    const mapOnly = el('map-only');
    const seasons = JSON.parse(mapOnly.dataset.seasons);
    const resetSeasonSearch = window.bindSeasonFilter(el('find'), mapOnly, findItems);
    function findItems() {
        const query = el('find').value.trim().toLowerCase();
        const searched = window.mapSeason(query);
        const filter = searched || mapOnly.value;
        const place = el('place').value;
        const matches = el('matches');
        matches.replaceChildren();
        for (const item of holdings) {
            if (filter && (filter === 'items' ? !seasons[item.id] : seasons[item.id] !== filter)) continue;
            if (!searched) {
                if (!item.name.toLowerCase().includes(query) && !String(item.id).includes(query)) continue;
            }
            const entries = Object.entries(item.locations);
            const total = entries.reduce((sum, [,n]) => sum+n, 0);
            const visible = entries.filter(([id]) => !place || id === place);
            if (!visible.length) continue;
            const line = node('div', '');
            line.className = 'holding';
            const icon = document.createElement('img');
            icon.alt = '';
            icon.loading = 'lazy';
            icon.width = icon.height = 40;
            if (item.icon) icon.src = item.icon;
            else icon.hidden = true;
            icon.onerror = () => { icon.hidden = true; };
            const info = node('div', '');
            info.append(node('strong', item.name), node('small', ' · #' + item.id),
                node('p', visible.map(([id,n]) => placeName(id) + ' × ' + fmt(n)).join(' · ')));
            if (item.bound) info.append(node('p', fmt(item.bound) + ' bound across scanned locations'));
            line.append(icon, info, node('b', 'Total ' + fmt(total)));
            matches.append(line);
        }
        el('found').textContent = matches.childElementCount ?
            fmt(matches.childElementCount) + ' item types · Totals include all scanned locations.' : 'No matching items.';
    }
    el('place').onchange = findItems;
    function drawRoster(names, chosen) {
        el('characters').replaceChildren();
        for (const name of names) {
            const box = document.createElement('input');
            box.type = 'checkbox';
            box.checked = chosen.includes(name);
            box.value = name;
            const label = node('label', '');
            label.append(box, ' ' + name);
            el('characters').append(label);
        }
        el('all-label').hidden = !names.length;
        el('all-chars').checked = names.length > 0 && names.length === chosen.length;
    }
    function clearBags() {
        el('bags').checked = false;
        el('bag-panel').hidden = true;
        drawRoster([], []);
    }
    el('roster').onclick = async () => {
        if (editing) return;
        const current = generation;
        const key = el('token').value.trim();
        el('roster').disabled = true;
        try {
            const result = await post({action:'roster', key:key || undefined});
            if (current !== generation) return;
            const chosen = characters().filter(name => result.characters.includes(name));
            if (chosen.length !== characters().length) changeSources();
            drawRoster(result.characters, chosen);
            el('scan').disabled = !canScan() || Boolean(editing);
            if (!review) el('status').textContent = result.characters.length ? 'Choose characters to scan.' : 'No characters found.';
        } catch (error) {
            if (current === generation) el('warnings').textContent = error.message;
        } finally { el('roster').disabled = false; }
    };
    el('bags').onchange = () => {
        el('bag-panel').hidden = !el('bags').checked;
        if (!el('bags').checked) clearBags();
        changeSources();
    };
    el('all-chars').onchange = () => {
        for (const box of el('characters').querySelectorAll('input')) box.checked = el('all-chars').checked;
        changeSources();
    };
    el('characters').onchange = () => {
        el('all-chars').checked = !el('characters').querySelector('input:not(:checked)');
        changeSources();
    };
    function reset() {
        el('save-sources').disabled = true;
        holdings = [];
        el('matches').replaceChildren();
        el('place').replaceChildren();
        resetSeasonSearch();
        mapOnly.value = '';
        el('find').value = '';
        el('views').hidden = el('finder').hidden = true;
        generation++;
        el('roster').disabled = false;
        el('scan').textContent = 'Scan selected sources';
        pending?.abort();
        rows = [];
        rules = {};
        editing = null;
        hideSales();
        el('review').hidden = true;
        el('suggest').disabled = false;
        el('sort').disabled = el('search').disabled = false;
        el('items').replaceChildren();
        el('search').value = el('token').value = '';
        el('status').textContent = el('warnings').textContent = '';
        el('scan').disabled = !canScan();
    }
    // Keep an unfinished checkbox choice in this tab, never roster names or credentials.
    const bagsKey = 'teo.inventory.bagsDraft.v1';
    function bagsDraft(value) {
        try {
            if (value === null) sessionStorage.removeItem(bagsKey);
            else if (value !== undefined) sessionStorage.setItem(bagsKey, String(value));
            return sessionStorage.getItem(bagsKey);
        } catch { return null; }
    }
    const sourceKey = 'teo.inventory.sources.v1';
    const reviewKey = 'teo.inventory.review.v1';
    let review, oneTimeReview;
    async function preference(action) {
        const note = el('source-note');
        try {
            const response = await fetch('/wallet/sources', {
                method:'POST', headers:{'Content-Type':'application/json','X-TEO':'wallet'},
                body:JSON.stringify({action, review})
            });
            const result = await response.json();
            if (!response.ok) throw Error(result.error);
            const saved = result.selection;
            note.textContent = saved ? 'Saved for Wallet · '+[...saved.sources.map(placeName), ...saved.characters].join(', ') :
                'No persistent selection. Tab choices are unchanged.';
            return saved;
        } catch (error) { note.textContent = error.message; }
    }
    el('save-sources').onclick = () => preference('save');
    el('forget-sources').onclick = () => preference('forget');
    function rememberReview() {
        if (!review) return;
        try {
            sessionStorage.setItem(reviewKey, JSON.stringify({
                review, oneTime:oneTimeReview, sales:!editing && Boolean(el('total').textContent),
                mapFilter:mapOnly.value, finder:!el('finder').hidden, query:el('find').value, place:el('place').selectedIndex,
                search:el('search').value, sort:el('sort').value, scroll:el('items').scrollTop
            }));
        } catch { el('warnings').textContent = 'This tab cannot remember the review.'; }
    }
    function discard() {
        try {
            const id = review || JSON.parse(sessionStorage.getItem(reviewKey) || 'null')?.review;
            sessionStorage.removeItem(reviewKey);
            if (id) fetch('/wallet/inventory/review', {
                method:'POST', headers:{'Content-Type':'application/json','X-TEO':'wallet'},
                body:JSON.stringify({review:id, discard:true}), keepalive:true
            }).catch(() => {});
        } catch { /* No stored review. */ }
        review = null;
    }
    function display(result, saved) {
        bagsDraft(null);
        rows = result.rows;
        holdings = result.finder.slice().sort((a,b) => a.name.localeCompare(b.name));
        if (saved && result.characters.length) {
            el('bags').checked = true;
            el('bag-panel').hidden = false;
            drawRoster(result.characters, result.characters);
            el('scan').disabled = false;
        }
        el('place').replaceChildren(new Option('All locations',''));
        for (const id of [...selected(), ...characters().map(n => 'char:'+n)]) {
            el('place').add(new Option(placeName(id), id));
        }
        el('place').selectedIndex = saved?.place || 0;
        mapOnly.value = saved?.mapFilter || (saved?.mapOnly ? 'items' : '');
        el('find').value = saved?.query || '';
        findItems();
        rules = result.rules;
        oneTimeReview = Boolean(result.oneTime);
        el('save-sources').disabled = oneTimeReview;
        review = saved?.review || result.review;
        warnings = result.warnings.join(' ');
        el('warnings').textContent = warnings;
        el('status').textContent = fmt(holdings.length) + ' item types · Last scan ' +
            new Date(result.checked).toLocaleString() + (saved ? ' · Restored' : '') +
            (result.oneTime ? ' · One-time key. Re-enter it to refresh this account.' : '');
        el('scan').textContent = 'Refresh selected sources';
        if (saved) {
            el('sort').value = saved.sort === 'unit' ? 'unit' : 'net';
            el('search').value = saved.search || '';
        }
        render();
        el('review').hidden = !rows.length;
        if (saved?.sales && rows.length) showSales(false);
        el('views').hidden = false;
        switchView(saved?.finder ?? true);
        el('items').scrollTop = saved?.scroll || 0;
        rememberReview();
    }
    async function restoreReview() {
        restoreSources();
        const current = generation;
        const profile = await preference('read');
        if (current !== generation) return;
        let saved;
        try {
            saved = JSON.parse(sessionStorage.getItem(reviewKey) || 'null');
            if (saved?.review) {
                const result = await post({review:saved.review, sources:selected()}, '/wallet/inventory/review');
                if (current === generation) display(result, saved);
                return;
            }
        } catch (error) {
            if (current !== generation) return;
            discard();
            reset();
            el('status').textContent = 'Review unavailable. Scan selected sources again.';
        }
        // Restore only explicit saved-key choices. Never start a scan here.
        const draft = bagsDraft();
        if (!saved?.review && draft !== null) {
            el('bags').checked = draft === 'true';
            el('bag-panel').hidden = !el('bags').checked;
            el('scan').disabled = !canScan();
            return;
        }
        if (!profile || saved?.oneTime || el('token').value || el('roster').disabled) return;
        for (const id of sources) el(id).checked = profile.sources.includes(id);
        const names = profile.characters;
        el('bags').checked = names.length > 0;
        el('bag-panel').hidden = !names.length;
        drawRoster(names, names);
        rememberSources();
        el('scan').disabled = !canScan();
    }
    function rememberSources() {
        try {
            const ids = selected();
            if (ids.length) sessionStorage.setItem(sourceKey, JSON.stringify(ids));
            else sessionStorage.removeItem(sourceKey);
        } catch {
            el('warnings').textContent = 'Browser storage unavailable. Check your sources after refreshing.';
        }
    }
    function restoreSources() {
        let saved = [];
        try {
            const ids = JSON.parse(sessionStorage.getItem(sourceKey) || '[]');
            if (Array.isArray(ids)) saved = ids;
        } catch { /* Leave both sources off if storage is unavailable or invalid. */ }
        for (const id of sources) el(id).checked = saved.includes(id);
        reset();
    }
    function clear() {
        clearBags();
        for (const id of sources) el(id).checked = false;
        reset();
    }
    async function post(data, path = '/wallet/inventory') {
        pending = new AbortController();
        const response = await fetch(path, {
            method:'POST', credentials:'omit', cache:'no-store', redirect:'error',
            headers:{'Content-Type':'application/json','X-TEO':'wallet'},
            body:JSON.stringify(data), signal:pending.signal
        });
        if (!response.headers.get('content-type')?.includes('json')) throw Error('Unable to complete review.');
        const result = await response.json();
        if (!response.ok) throw Error(result.error);
        return result;
    }
    function quote(row) {
        const rule = rules[row.id] || 0;
        const available = rule === 'all' ? 0 : Math.max(0, Object.values(row.locations).reduce((a,b) => a+b, 0) - rule);
        let qty = 0, gross = 0;
        for (const [price, volume] of row.bids) {
            const count = Math.min(available - qty, volume);
            gross += count * price;
            qty += count;
            if (qty === available) break;
        }
        return {row, available, qty, net:Math.floor(gross * 85 / 100)};
    }
    function ranked() {
        const unit = el('sort').value === 'unit';
        return rows.map(quote).map(q => {
            const price = q.row.bids[0]?.[0] || 0;
            const group = q.net > 0 ? 0 : price ? 1 : q.row.reason === 'Bound item' ? 3 : 2;
            return {...q, price, group};
        }).sort((a,b) => a.group - b.group ||
            (unit ? b.price - a.price : b.net - a.net) ||
            b.net - a.net || b.price - a.price ||
            a.row.name.localeCompare(b.row.name) || a.row.id - b.row.id);
    }
    function location(row) {
        return Object.entries(row.locations).map(([id,n]) => placeName(id) + ' ' + fmt(n)).join(' · ');
    }
    function filter() {
        const q = el('search').value.trim().toLowerCase();
        for (const item of el('items').children) item.hidden = !item.dataset.name.includes(q);
    }
    function render() {
        editing = null;
        const items = el('items');
        items.replaceChildren();
        for (const {row, net, qty} of ranked()) {
            const line = node('div', '');
            line.className = 'stock';
            line.dataset.name = row.name.toLowerCase() + ' ' + row.id;
            const label = node('div', '');
            const title = node('strong', row.name);
            title.title = 'Item ID ' + row.id;
            label.append(title, node('p', location(row)),
                node('p', row.bids.length ? 'Best bid ' + money(row.bids[0][0]) : (row.reason || 'Unpriced') + ' · excluded'));
            if (net > 0) {
                const subtotal = node('p', fmt(qty) + ' sellable · ' + money(net) + ' net');
                subtotal.className = 'net-value';
                label.append(subtotal);
            } else if (row.bids.length) {
                const note = node('p', qty ? 'No net proceeds' : 'Reserved · no surplus');
                note.className = 'reserved';
                label.append(note);
            }
            const mode = node('select', '');
            mode.setAttribute('aria-label', row.name + ' protection');
            mode.add(new Option('Unrestricted', 'none'));
            mode.add(new Option('Keep quantity', 'keep'));
            mode.add(new Option('Protect all', 'all'));
            const value = rules[row.id];
            mode.value = value === 'all' ? 'all' : value ? 'keep' : 'none';
            const keep = node('input', '');
            keep.type = 'number';
            keep.setAttribute('aria-label', row.name + ' minimum to keep');
            keep.min = '1';
            keep.max = '1000000000';
            keep.required = true;
            keep.placeholder = 'Keep';
            keep.disabled = mode.value !== 'keep';
            if (!keep.disabled) keep.value = value;
            const save = node('button', 'Save');
            save.disabled = true;
            const dirty = () => {
                hideSales();
                editing = line;
                keep.disabled = mode.value !== 'keep';
                save.disabled = false;
                el('suggest').disabled = el('scan').disabled = true;
                el('sort').disabled = el('search').disabled = true;
                for (const other of items.children) {
                    if (other !== line) other.querySelectorAll('input,select').forEach(x => x.disabled = true);
                }
            };
            mode.onchange = keep.oninput = dirty;
            save.onclick = async () => {
                if (mode.value === 'keep' && !keep.reportValidity()) return;
                const current = generation;
                const amount = mode.value === 'keep' ? keep.valueAsNumber : mode.value === 'all' ? 'all' : 0;
                save.disabled = mode.disabled = keep.disabled = true;
                const scroll = items.scrollTop;
                try {
                    const result = await post({action:'protect', id:row.id, value:amount});
                    if (current !== generation) return;
                    updates?.postMessage('changed');
                    rules = result.rules;
                    render();
                    items.scrollTop = scroll;
                    el('search').disabled = el('scan').disabled = el('suggest').disabled = false;
                    el('sort').disabled = false;
                    el('warnings').textContent = warnings + ' Saved rule for ' + row.name + '.';
                } catch (error) {
                    if (current !== generation) return;
                    save.disabled = mode.disabled = false;
                    keep.disabled = mode.value !== 'keep';
                    el('warnings').textContent = error.message;
                }
            };
            line.append(label, mode, keep, save);
            items.append(line);
        }
        filter();
    }
    let warnings = '';
    el('scan').onclick = async () => {
        discard();
        const data = {action:'scan', sources:selected(), characters:characters()};
        if (el('token').value.trim()) data.key = el('token').value.trim();
        reset();
        const current = generation;
        el('scan').disabled = true;
        el('roster').disabled = true;
        el('status').textContent = 'Reading selected sources and Trading Post orders…';
        try {
            const result = await post(data);
            if (current !== generation) return;
            display(result);
        } catch (error) {
            if (current === generation) el('status').textContent = error.message;
        } finally {
            if (current === generation) el('roster').disabled = el('scan').disabled = false;
        }
    };
    if (updates) updates.onmessage = event => {
        if (event.data === 'account') {
            bagsDraft(null);
            accountJob.stop();
            discard();
            clearBags();
            reset();
            el('status').textContent = 'Account changed. Scan selected sources again.';
            return;
        }
        hideSales();
        if (rows.length) el('warnings').textContent = 'Protection changed in another tab. Review again before selling.';
    };
    el('suggest').onclick = async () => {
        if (editing) return;
        hideSales();
        const current = generation;
        el('suggest').disabled = true;
        try {
            const result = await post({action:'rules'});
            if (generation !== current || editing) return;
            if (JSON.stringify(rules) !== JSON.stringify(result.rules)) {
                rules = result.rules;
                render();
                el('warnings').textContent = warnings + ' Protection changed. Check the updated rules and try again.';
                return;
            }
        } catch (error) {
            if (current === generation) el('warnings').textContent = error.message;
            return;
        } finally {
            if (current === generation && !editing) el('suggest').disabled = false;
        }
        showSales(true);
    };
    function showSales(scroll) {
        const offers = ranked().filter(x => x.net > 0);
        el('total').textContent = offers.length ? money(offers.reduce((n,x) => n+x.net,0)) +
            ' estimated net' : 'No priced surplus to sell';
        for (const {row, qty, net, available} of offers) {
            const line = node('div', '');
            line.className = 'sale';
            const label = node('div', '');
            label.append(node('strong', fmt(qty) + ' × ' + row.name),
                node('p', location(row) + ' · Surplus ' + fmt(available) +
                    (qty < available ? ' · Limited buy orders' : '')));
            line.append(label, node('b', money(net)));
            el('list').append(line);
        }
        el('sales').hidden = !el('finder').hidden;
        if (scroll && !el('sales').hidden) el('sales').scrollIntoView({block:'start'});
    };
    el('sort').onchange = () => {
        if (editing) return;
        const visible = !el('sales').hidden;
        render();
        el('items').scrollTop = 0;
        if (visible) el('suggest').click();
    };
    el('search').oninput = filter;
    for (const id of sources) el(id).onchange = changeSources;
    function changeSources() {
        bagsDraft(el('bags').checked);
        discard();
        const oneTime = el('token').value;
        reset();
        el('token').value = oneTime;
        rememberSources();
    };
    el('clear').onclick = () => {
        bagsDraft(false);
        discard();
        clear();
        rememberSources();
    };
    window.addEventListener('pageshow', async () => {
        el('scan').closest('section').inert = el('clear').disabled = false;
        if (!accountJob.current()) return restoreReview();
        const section = el('scan').closest('section');
        const before = generation;
        section.inert = el('clear').disabled = true;
        try {
            const job = await accountJob.follow(state => {
                el('status').textContent = 'Refreshing account · '+state.progress.length+'/'+state.total+' sources checked';
            });
            if (before !== generation || !job) return;
            await restoreReview();
            if (job.error) el('warnings').textContent = job.error+' Previous results may be stale.';
        } catch (error) {
            if (before !== generation) return;
            await restoreReview();
            el('warnings').textContent = error.message;
        } finally {
            section.inert = el('clear').disabled = false;
        }
    });
    window.addEventListener('pagehide', () => {
        rememberReview();
        review = null;
        clear();
    });
})();
