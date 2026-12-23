(() => {
    const form = document.getElementById('session');
    const result = document.getElementById('itinerary');
    const f = form.elements;
    const message = document.getElementById('message');
    const params = new URLSearchParams(location.search);
    const names = ['time','hours','minutes','goal'];
    let customized = Boolean(result && names.some(name => params.has(name)));
    function clearSessionQuery() {
        if (!result || !names.some(name => params.has(name))) return;
        const url = new URL(location.href);
        for (const name of names) url.searchParams.delete(name);
        history.replaceState(history.state, '', url);
    }
    const duration = () => f.time.value === 'custom' ?
        Number(f.hours.value)*60 + Number(f.minutes.value) : Number(f.time.value);
    form.addEventListener('input', () => {
        customized = true;
        if (document.getElementById('use-defaults').hidden) {
            document.getElementById('defaults-status').textContent = '';
        }
    });
    form.addEventListener('submit', () => { customized = true; });
    window.connectSessionDefaults((value, initial) => {
        f.time.value = [30,60,120].includes(value.minutes) ? String(value.minutes) : 'custom';
        f.hours.value = Math.floor(value.minutes / 60);
        f.minutes.value = value.minutes % 60;
        f.goal.value = value.goal;
        if (result) f.repeat.checked = value.repeat;
        if (!initial) {
            sync();
            if (result) {
                clearSessionQuery();
                customized = true;
                if (options.hidden) plan();
                else {
                    invalidate();
                    current.textContent = duration() + ' min · ' + f.goal.value;
                }
            } else customized = false;
        }
    }, () => customized || Boolean(result && (joined.size ||
        document.getElementById('auto-events').checked || result.querySelector('.event-timer'))),
    result ? () => {
        const minutes = duration();
        if (!f.hours.reportValidity() || !f.minutes.reportValidity() ||
            !Number.isInteger(minutes) || minutes < 1 || minutes > 480) return null;
        return {minutes, goal:f.goal.value, repeat:f.repeat.checked};
    } : null, clearSessionQuery);
    if (result) {
        for (const key of names) {
            const value = params.get(key);
            if (value && f[key].options && [...f[key].options].some(o => o.value === value)) f[key].value = value;
            if (value && f[key].type === 'number' && /^\d{1,2}$/.test(value)) f[key].value = value;
        }
    }
    function sync() {
        for (const field of [f.hours, f.minutes]) {
            field.disabled = f.time.value !== 'custom';
            field.parentElement.hidden = field.disabled;
        }
        if (result) document.getElementById('progress').hidden = f.goal.value !== 'Progression';
    }
    form.onchange = sync;
    sync();
    if (!result) return;
    let active;
    // Share one form so switching views preserves unsaved choices and running timers.
    const options = document.getElementById('advanced');
    const current = document.getElementById('current-choice');
    function showOptions(open) {
        options.hidden = !open;
        document.getElementById('advanced-heading').hidden = !open;
        document.getElementById('quick-heading').hidden = open;
        document.getElementById('quick').hidden = open;
        result.hidden = open;
        current.textContent = duration() + ' min · ' + f.goal.value;
        document.title = open ? 'Session options · Advanced Settings · TEO' : 'Planner · TEO';
        for (const link of document.querySelectorAll('#sections a')) {
            if (link.pathname === (open ? '/settings' : '/planner')) link.setAttribute('aria-current', 'page');
            else link.removeAttribute('aria-current');
        }
    }
    function switchView(open) {
        const alreadyOpen = !options.hidden;
        if (alreadyOpen === open) return;
        const path = open ? '/settings/session' : '/planner';
        history.pushState(null, '', path + location.search);
        showOptions(open);
        window.scrollTo(0, 0);
    }
    function restoreView() {
        const panel = ['#settings','#conversion'].includes(location.hash);
        showOptions(panel || location.pathname === '/settings/session');
        if (panel) {
            const section = document.querySelector(location.hash);
            section.open = true;
            section.scrollIntoView();
        }
    }
    restoreView();
    window.addEventListener('popstate', () => {
        restoreView();
        if (options.hidden && !result.children.length && form.checkValidity()) plan();
    });
    document.getElementById('options-link').onclick = event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey) return;
        event.preventDefault();
        if (form.reportValidity() && duration() >= 1 && duration() <= 480) switchView(true);
        else message.textContent = 'Choose 1–480 minutes first.';
    };
    form.addEventListener('invalid', event => {
        switchView(options.contains(event.target));
        for (let node = event.target.parentElement; node; node = node.parentElement) {
            if (node.tagName === 'DETAILS') node.open = true;
        }
    }, true);
    const blocks = [...form.querySelectorAll('fieldset')];
    // Keep temporary Kourna readiness through navigation without changing the saved equipment profile.
    const kourna = form.querySelector('[data-tab-ready]');
    if (kourna) {
        const key = 'teo.planner.kourna.ready.v1';
        const hint = document.getElementById('kourna-state');
        const warn = () => { hint.textContent = 'Tab storage unavailable. Recheck readiness after navigation.'; };
        try {
            kourna.checked = sessionStorage.getItem(key) === 'yes';
            if (kourna.checked) hint.textContent = 'Restored for this tab. Uncheck when your setup changes.';
        } catch { warn(); }
        kourna.addEventListener('change', () => {
            try {
                if (kourna.checked) sessionStorage.setItem(key, 'yes');
                else sessionStorage.removeItem(key);
                hint.textContent = kourna.checked ? 'Remembered in this tab. Uncheck when your setup changes.' :
                    'Kourna readiness cleared for this tab.';
            } catch { warn(); }
        });
    }
    document.getElementById('remember').onclick = async () => {
        const visible = blocks.filter(b => b.querySelector('[data-save]')).map(b => b.dataset.key);
        const keys = blocks.filter(b => b.querySelector('[data-save]:checked')).map(b => b.dataset.key);
        const status = document.getElementById('remembered');
        try {
            const response = await fetch('/planner/equipment', {method:'POST',
                headers:{'Content-Type':'application/json','X-TEO':'wallet'},body:JSON.stringify({keys,visible})});
            if (!response.ok) throw new Error();
            status.textContent = 'Saved. Recalculate to update your plan.';
        } catch { status.textContent = 'Could not save selections.'; }
    };
    const auto = document.getElementById('auto-events');
    const joined = new Set();
    function skip(key) {
        const box = blocks.find(b => b.dataset.key === key)?.querySelector('.skip');
        if (box) box.checked = true;
    }
    function remaining() {
        return Number(result.querySelector('[data-deadline]')?.dataset.deadline);
    }
    function tick() {
        const now = Date.now();
        const missed = [];
        for (const timer of result.querySelectorAll('.event-timer')) {
            const key = timer.dataset.event;
            const start = Date.parse(timer.dataset.start);
            const leave = Date.parse(timer.dataset.leave);
            const button = timer.nextElementSibling;
            if (joined.has(key)) {
                timer.textContent = 'Joined · mark Done after completion';
                button.textContent = 'Undo';
                continue;
            }
            if (now >= start) {
                timer.textContent = 'Scheduled start passed';
                missed.push(key);
                continue;
            }
            const countdown = time => {
                const seconds = Math.ceil((time - now) / 1000);
                return Math.floor(seconds / 60) + 'm ' + String(seconds % 60).padStart(2, '0') + 's';
            };
            timer.textContent = (now < leave ? 'Leave in ' + countdown(leave) : 'Leave now') +
                ' · Starts in ' + countdown(start);
        }
        if (auto.checked && missed.length && !joined.size) {
            for (const key of missed) skip(key);
            plan(remaining(), 'Missed event skipped. ');
        }
    }
    setInterval(tick, 1000);
    document.addEventListener('visibilitychange', tick);
    auto.onchange = tick;
    function invalidate() {
        joined.clear();
        active?.abort();
        result.replaceChildren();
        message.textContent = 'Settings changed. Recalculate to update your plan.';
    }
    form.oninput = event => {
        if (event.target !== auto) invalidate();
    };
    async function plan(deadline, note = "") {
        invalidate();
        const minutes = duration();
        if (!form.reportValidity() || minutes < 1 || minutes > 480) {
            message.textContent = 'Choose 1–480 minutes and check the values in settings.';
            return;
        }
        let access = [];
        try {
            const saved = JSON.parse(localStorage.getItem('teo.wallet.content.v1'));
            if (Array.isArray(saved)) access = saved;
        } catch { /* Treat unconfirmed expansions as unavailable. */ }
        const data = {minutes, goal:f.goal.value, target:f.target.value, access, ore:Number(f.ore.value),
            repeat:f.repeat.checked,ready:[],skip:[],estimates:{}};
        if (deadline) data.deadline = deadline;
        data.conversion = {
            vendors:[...form.querySelectorAll('.vendor:checked')].map(box => box.value),
            minutes:Number(f.visit.value), orbs:Number(f.orbs.value),
            vm:Number(f.vm.value), um:Number(f.um.value), consume:f.consume.checked,
            karma:Boolean(f.karma?.checked), used:Number(f.used?.value || 0)
        };
        for (const block of blocks) {
            const key = block.dataset.key;
            for (const flag of ['ready','skip']) if (block.querySelector('.'+flag)?.checked) data[flag].push(key);
            const values = {};
            for (const field of ['gross','cost','extra','units','currency','bushes','sampleMinutes','sampleCount','runsObserved','lootObserved']) {
                const value = block.querySelector('.'+field)?.value ?? '';
                if (value !== '') values[field] = Number(value);
            }
            if (values.gross === undefined && ((values.runsObserved === undefined) !== (values.lootObserved === undefined))) {
                switchView(true);
                document.getElementById('settings').open = true;
                const missing = block.querySelector(values.runsObserved === undefined ? '.runsObserved' : '.lootObserved');
                missing.closest('details').open = true;
                missing.focus();
                message.textContent = 'Enter both sample fields or leave both blank.';
                return;
            }
            if (Object.keys(values).length) data.estimates[key] = values;
        }
        switchView(false);
        active = new AbortController();
        const signal = active.signal;
        message.textContent = 'Comparing activities…';
        try {
            const response = await fetch('/planner', {method:'POST', signal,
                headers:{'Content-Type':'application/json','X-TEO':'wallet'},body:JSON.stringify(data)});
            if (signal.aborted) return;
            if (response.status === 409) {
                message.textContent = 'Session ended. Plan a new session to continue.';
                return;
            }
            if (!response.ok) throw new Error();
            const html = await response.text();
            if (signal.aborted) return;
            result.innerHTML = html;
            for (const t of result.querySelectorAll('time[datetime]')) {
                const local = new Date(t.dateTime).toLocaleTimeString([], {
                    weekday:'short', hour:'2-digit', minute:'2-digit', timeZoneName:'short'});
                t.textContent = local + ' / ' + t.textContent;
            }
            message.textContent = note + (deadline ? 'Replanned to the original end time.' : '');
            tick();
        } catch {
            if (!signal.aborted) message.textContent = 'Could not build a plan. Check settings and try again.';
        }
    }
    form.onsubmit = event => {
        event.preventDefault();
        document.getElementById('settings').open = false;
        document.getElementById('conversion').open = false;
        if (!options.hidden && result.children.length) switchView(false);
        else plan();
    };
    document.querySelector('#sections a[href="/planner"]').addEventListener('click', event => {
        if (options.hidden || event.ctrlKey || event.metaKey || event.shiftKey) return;
        event.preventDefault();
        document.querySelector('.teo-menu button').setAttribute('aria-expanded', 'false');
        form.requestSubmit();
    });
    async function copyWaypoint(button) {
        const status = document.getElementById('travel-status');
        const code = button.dataset.waypoint;
        try {
            await navigator.clipboard.writeText(code);
            button.textContent = 'Copied';
            status.textContent = 'Copied ' + code + ' · Paste into GW2 chat.';
            setTimeout(() => { button.textContent = 'Copy'; }, 1800);
        } catch {
            if (!button.isConnected) return;
            const range = document.createRange();
            range.selectNodeContents(button.previousElementSibling);
            const selection = window.getSelection();
            selection.removeAllRanges();
            selection.addRange(range);
            status.textContent = 'Copy the selected waypoint manually.';
            button.textContent = 'Press Ctrl+C';
            setTimeout(() => { button.textContent = 'Copy'; }, 3500);
        }
    }
    result.onclick = event => {
        const copy = event.target.closest('[data-waypoint]');
        if (copy) {
            copyWaypoint(copy);
            return;
        }
        customized = true;
        const join = event.target.dataset.join;
        if (join) {
            if (joined.has(join)) {
                joined.delete(join);
                event.target.textContent = 'Joined';
            } else joined.add(join);
            tick();
            return;
        }
        const done = event.target.dataset.done;
        if (done) {
            skip(done);
            joined.delete(done);
            if (joined.size) {
                event.target.disabled = true;
                event.target.textContent = 'Completed';
                message.textContent = 'Saved for this plan. Finish joined events to replan.';
                return;
            }
            plan(remaining(), 'Completed route excluded. ');
            return;
        }
        const edit = event.target.dataset.edit;
        if (edit) {
            const block = blocks.find(b => b.dataset.key === edit);
            if (!block) return;
            switchView(true);
            document.getElementById('settings').open = true;
            (block.querySelector('.ready:not(:checked)') || block.querySelector('.gross')).focus({preventScroll:true});
            block.scrollIntoView({block:'center'});
            return;
        }
        const key = event.target.dataset.replace;
        if (!key) return;
        blocks.find(b => b.dataset.key === key).querySelector('.skip').checked = true;
        plan();
    };
    if (options.hidden) plan();
})();
