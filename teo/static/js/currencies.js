window.currencyDirectory = function (access) {
    const get = id => document.getElementById(id);
    const index = JSON.parse(get('directory').dataset.index);
    const list = get('currency-list');
    const query = get('currency-query');
    const view = get('currency-view');
    const exchange = new Set([2, 3, 23, 25, 27, 32, 34, 45]);
    const needs = {S3:['HeartOfThorns','S3'], S4:['PathOfFire','S4'], S5:['PathOfFire','S5']};
    const fmt = n => n.toLocaleString('en-US');
    const pair = n => String(n).padStart(2, '0');
    const coin = n => fmt(Math.floor(n/10000))+'g '+pair(Math.floor(n/100)%100)+'s '+pair(n%100)+'c';
    const node = (tag, text) => {
        const element = document.createElement(tag);
        element.textContent = text;
        return element;
    };
    let rows = index.wallet, amounts = null, live = false, pending = false;
    const button = get('refresh-items');
    const status = get('inventory-status');
    const reviewKey = 'teo.inventory.review.v1';
    const sourcesKey = 'teo.inventory.sources.v1';
    const filterKey = 'teo.wallet.catalogue.filter.v1';
    try {
        const saved = localStorage.getItem(filterKey);
        if ([...view.options].some(option => option.value === saved)) view.value = saved;
    } catch { /* Filtering also works without storage. */ }
    let scan, generation = 0;
    function selectedSources() {
        const stored = JSON.parse(sessionStorage.getItem(sourcesKey) || '[]');
        return ['bank','materials'].filter(id => stored.includes(id));
    }
    function describe(sources) {
        button.textContent = 'Refresh inventory';
        const labels = sources.map(id => id === 'bank' ? 'Bank' : 'Material Storage');
        if (scan?.characterCount) labels.push(scan.characterCount+' selected character'+(scan.characterCount === 1 ? '' : 's'));
        button.disabled = Boolean(scan?.oneTime || !labels.length);
        status.textContent = scan?.oneTime ? 'One-time scan · Refresh with the original key in Inventory.' :
            labels.length ? 'Inventory · '+labels.join(' + ')+' · Saved key' : 'Choose sources in Inventory to include map quantities.';
    }
    function expired(saved, sources) {
        forgetScan();
        if (saved.oneTime) {
            status.textContent = 'One-time review expired. Re-enter the key in Inventory.';
            return;
        }
        sessionStorage.removeItem(reviewKey);
        describe(sources);
        if (sources.length) {
            button.textContent = 'Scan with saved key';
            status.textContent = 'Review expired. '+status.textContent+' only. Reselect any characters in Inventory.';
        } else {
            status.textContent = 'Review expired. Choose sources or reselect characters in Inventory.';
        }
    }
    button.onclick = async () => {
        if (button.disabled || accountJob.current()) return;
        const current = ++generation;
        button.disabled = true;
        status.textContent = 'Refreshing selected sources…';
        try {
            const saved = JSON.parse(sessionStorage.getItem(reviewKey) || '{}');
            const sources = selectedSources();
            const response = await fetch('/wallet/inventory', {
                method:'POST', credentials:'omit', cache:'no-store', redirect:'error',
                headers:{'Content-Type':'application/json','X-TEO':'wallet'},
                body:JSON.stringify({action:saved.review ? 'refreshMap' : 'scan', sources, review:saved.review})
            });
            const data = await response.json();
            if (generation !== current) return;
            if (response.status === 409 && saved.review) {
                await restoreScan();
                return;
            }
            if (!response.ok || !data.review) throw Error();
            sessionStorage.setItem(reviewKey, JSON.stringify({...saved, review:data.review, sales:false}));
            await restoreScan();
        } catch {
            if (generation === current) {
                status.textContent = 'Refresh failed. Check your saved key and sources in Inventory. Earlier quantities may be stale.';
                button.disabled = false;
            }
        }
    };
    function forgetScan() {
        generation++;
        scan = null;
        button.disabled = true;
        status.textContent = '';
        render();
    }
    async function restoreScan() {
        const current = ++generation;
        try {
            const saved = JSON.parse(sessionStorage.getItem(reviewKey) || '{}');
            const review = saved?.review;
            const sources = selectedSources();
            if (!review) { describe(sources); return; }
            const response = await fetch('/wallet/inventory/review', {
                method:'POST', credentials:'omit', cache:'no-store', redirect:'error',
                headers:{'Content-Type':'application/json','X-TEO':'wallet'},
                body:JSON.stringify({review, sources, mapOnly:true})
            });
            if (current !== generation) return;
            if (response.status === 410) {
                expired(saved, sources);
                return;
            }
            if (!response.ok) throw Error();
            const summary = await response.json();
            if (current === generation) {
                scan = summary;
                if (summary.oneTime && !saved.oneTime) {
                    sessionStorage.setItem(reviewKey, JSON.stringify({...saved, oneTime:true}));
                }
                describe(sources);
                render();
            }
        } catch {
            if (current === generation) {
                forgetScan();
                status.textContent = 'Open Inventory to renew the review.';
            }
        }
    }
    window.addEventListener('pageshow', restoreScan);
    window.addEventListener('pagehide', forgetScan);
    if (typeof BroadcastChannel === 'function') {
        const channel = new BroadcastChannel('teo.inventory.rules');
        channel.onmessage = event => { if (event.data === 'account') forgetScan(); };
    }
    const signed = n => (n < 0 ? '−' : '') + coin(Math.abs(n));
    const range = (a,b) => a === b ? signed(a) : signed(Math.min(a,b))+' – '+signed(Math.max(a,b));
    function prices() {
        for (const target of list.querySelectorAll('[data-magic]')) {
            const quotes = [...document.querySelectorAll('#results [data-box]')]
                .filter(row => row.dataset.box === target.dataset.magic);
            target.replaceChildren();
            if (!quotes.length) {
                target.append(node('p', 'No current estimate. Check content access and compare all currencies for fresh bids.'));
                continue;
            }
            for (const quote of quotes) {
                target.append(node('p', quote.textContent));
                const cost = Number(quote.dataset.price);
                if (target.dataset.low) {
                    const low = Math.floor(Number(target.dataset.low)/cost);
                    const high = Math.floor(Number(target.dataset.high)/cost);
                    const fee = Number(quote.dataset.fee);
                    const unit = Number(quote.dataset.unit);
                    const cap = Math.floor(Number(quote.dataset.budget)/fee);
                    const count = low === high ? low : low+'–'+high;
                    target.append(node('p', 'This stack · '+count+' whole boxes · Upfront '+range(low*fee,high*fee)));
                    if (high) {
                        target.append(node('strong', 'Potential net · '+range(low*unit,high*unit)));
                        if (!scan?.oneTime && cap < high) {
                            target.append(node('p', 'After your reserve · Up to '+cap+' boxes · Estimated net '+
                                range(Math.min(cap,low)*unit,cap*unit)));
                        }
                    }
                }
            }
            target.append(node('p', 'Compare each option separately. Random loot varies. Keep items needed for crafting or collections.'));
        }
    }
    function details(row, r, count, available) {
        row.append(node('p', r.gather+' in '+r.zone+'. '+r.description));
        row.append(node('p', 'Vendor example · '+r.spend+'. Additional costs or unlocks may apply.'));
        if (!r.yieldRange) {
            row.append(node('p', 'No direct magic conversion. In Bjora Marches, trade 75 shards and 2,688 Karma for 10 Difluorite Crystals. Consuming those yields 150–250 Volatile Magic. Check vendor access first.'));
            return;
        }
        const magic = r.season === 'S3' ? 'Unbound Magic' : 'Volatile Magic';
        const [low, high] = r.yieldRange;
        const total = count ? ' · '+fmt(count*low)+'–'+fmt(count*high)+' for the scanned quantity' : '';
        row.append(node('p', 'Consume for '+low+'–'+high+' '+magic+' each'+total+'.'));
        if (available) {
            const target = document.createElement('div');
            target.dataset.magic = magic;
            if (count) {
                target.dataset.low = count*low;
                target.dataset.high = count*high;
            }
            row.append(target);
        }
    }
    function render() {
        const season = window.mapSeason(query.value) || window.mapSeason(view.value);
        const items = Boolean(season) || ['items','access'].includes(view.value);
        const selected = access();
        const matches = window.mapSeason(query.value) ? '' : query.value.trim().toLowerCase().replace(/^#/, '');
        const known = new Map(rows.map(r => [r.id, r]));
        for (const id of Object.keys(amounts || {}).map(Number)) {
            if (!known.has(id)) known.set(id, {id, order:9999});
        }
        const wallet = [...known.values()].sort((a,b) =>
            Number(!!amounts?.[b.id])-Number(!!amounts?.[a.id]) || a.order-b.order || a.id-b.id);
        get('currency-count').textContent = wallet.length+' wallet · '+index.items.length+' map items';
        get('currency-note').textContent = items ?
            (scan ? (scan.oneTime ? 'Separate one-time scan · Account may differ from Wallet. ' : '') +
                'Scanned sources only · '+new Date(scan.checked).toLocaleString() +
                (scan.partial ? ' · Partial scan. Missing amounts are unknown.' : '') :
                'Use the inventory controls above to load quantities. A dash means unknown.') :
            (amounts ? 'Last import · A dash means no amount was returned. Manual comparison edits are separate.' :
                'Import a wallet to see balances.') +
            (live ? ' GW2 descriptions may include retired rewards.' : pending ? ' Updating public details…' : ' Using bundled names and icons.');
        list.replaceChildren();
        for (const r of items ? index.items : wallet) {
            const value = amounts?.[r.id];
            if (view.value === 'held' && !value) continue;
            if (view.value === 'exchange' && !exchange.has(r.id)) continue;
            const available = items && needs[r.season].every(key => selected.includes(key));
            if (season && r.season !== season) continue;
            if (view.value === 'access' && !selected.includes(r.season)) continue;
            const name = r.name || 'Currency';
            if (!([name,r.zone,r.season].join(' ').toLowerCase().includes(matches) || String(r.id) === matches)) continue;
            const row = document.createElement('details');
            const head = document.createElement('summary');
            const icon = document.createElement('img');
            icon.alt = '';
            icon.loading = 'lazy';
            icon.width = icon.height = 28;
            icon.onerror = () => icon.hidden = true;
            if (r.icon) icon.src = r.icon;
            const count = scan?.counts[r.id] ?? (scan && !scan.partial ? 0 : null);
            const amount = items ? r.zone+' · '+(count == null ? '—' : fmt(count)+' owned') : value == null ? '—' : r.id === 1 ? coin(value) : fmt(value);
            head.append(icon, node('span', name+' · #'+r.id), node('b', amount));
            row.append(head);
            if (items) row.append(node('p', 'Season '+r.season.slice(1)+' · '+(available ? 'Content selected' : 'Check expansion and season access in Advanced Settings')));
            if (items) details(row, r, count, available);
            else if (r.description) row.append(node('p', r.description));
            if (r.name) {
                const wiki = node('a', 'Acquisition & uses ↗');
                wiki.href = 'https://wiki.guildwars2.com/wiki/Special:Search?search='+encodeURIComponent(r.name);
                wiki.target = '_blank';
                wiki.rel = 'noopener noreferrer';
                row.append(wiki);
            }
            if (items || exchange.has(r.id)) {
                const link = node('a', items ? 'Open Item Finder →' : 'Compare in Exchange →');
                link.href = items ? '/wallet/inventory' : '/exchange';
                row.append(link);
            }
            list.append(row);
        }
        if (items) prices();
        get('currency-info').textContent = list.childElementCount ?
            list.childElementCount+' results · Expand a row for details' : items ?
            'No matches. Choose All map currencies or check your season selection.' :
            'No matches. Check your filters or import a wallet.';
    }
    const refresh = () => {
        try { localStorage.setItem(filterKey, view.value); } catch { /* Optional preference. */ }
        render();
        list.scrollTop = 0;
    };
    window.bindSeasonFilter(query, view, refresh);
    const panel = get('directory').querySelector('details');
    async function loadMetadata() {
        if (!panel.open || live || pending) return;
        pending = true;
        render();
        try {
            const response = await fetch('/wallet/currencies', {credentials:'omit'});
            const data = await response.json();
            if (data.rows?.length) {
                rows = data.rows;
                live = true;
            }
        } catch { /* Bundled index remains available. */ }
        pending = false;
        render();
    }
    panel.ontoggle = loadMetadata;
    loadMetadata();
    return {render, prices, forgetScan, restoreScan, update(values) { amounts = values || null; render(); }};
};
