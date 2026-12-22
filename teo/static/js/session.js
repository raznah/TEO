(() => {
    const form = document.getElementById('session');
    const result = document.getElementById('itinerary');
    const f = form.elements;
    const message = document.getElementById('message');
    const params = new URLSearchParams(location.search);
    try {
        const saved = JSON.parse(localStorage.getItem('teo.session.defaults.v1'));
        if (saved && Number.isInteger(saved.minutes) && saved.minutes >= 1 && saved.minutes <= 480) {
            if (!params.has('time')) {
                f.time.value = [30,60,120].includes(saved.minutes) ? String(saved.minutes) : 'custom';
                f.hours.value = Math.floor(saved.minutes / 60);
                f.minutes.value = saved.minutes % 60;
            }
            if ([...f.goal.options].some(o => o.value === saved.goal)) f.goal.value = saved.goal;
            if (result && typeof saved.repeat === 'boolean') f.repeat.checked = saved.repeat;
        }
    } catch { /* Storage is optional. */ }
    if (result && ['#settings','#conversion'].includes(location.hash)) {
        document.querySelector(location.hash).open = true;
    }
    if (result) {
        for (const key of ['time','hours','minutes','goal']) {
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
    const blocks = [...form.querySelectorAll('fieldset')];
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
    function invalidate() {
        active?.abort();
        result.replaceChildren();
        message.textContent = 'Settings changed. Recalculate to update your plan.';
    }
    form.oninput = invalidate;
    async function plan() {
        invalidate();
        const minutes = f.time.value === 'custom' ? Number(f.hours.value)*60 + Number(f.minutes.value) : Number(f.time.value);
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
            for (const field of ['gross','cost','extra','units','currency','bushes','sampleMinutes','sampleCount']) {
                const value = block.querySelector('.'+field)?.value ?? '';
                if (value !== '') values[field] = Number(value);
            }
            if (Object.keys(values).length) data.estimates[key] = values;
        }
        active = new AbortController();
        const signal = active.signal;
        message.textContent = 'Comparing activities…';
        try {
            const response = await fetch('/planner', {method:'POST', signal,
                headers:{'Content-Type':'application/json','X-TEO':'wallet'},body:JSON.stringify(data)});
            if (!response.ok) throw new Error();
            const html = await response.text();
            if (signal.aborted) return;
            result.innerHTML = html;
            for (const t of result.querySelectorAll('time[datetime]')) {
                const local = new Date(t.dateTime).toLocaleTimeString([], {
                    hour:'2-digit', minute:'2-digit', timeZoneName:'short'});
                t.textContent = local + ' / ' + t.textContent;
            }
            message.textContent = '';
        } catch {
            if (!signal.aborted) message.textContent = 'Could not build a plan. Check settings and try again.';
        }
    }
    form.onsubmit = event => {
        event.preventDefault();
        document.getElementById('settings').open = false;
        document.getElementById('conversion').open = false;
        plan();
    };
    result.onclick = event => {
        const edit = event.target.dataset.edit;
        if (edit) {
            const block = blocks.find(b => b.dataset.key === edit);
            if (!block) return;
            document.getElementById('settings').open = true;
            (block.querySelector('.ready:not(:checked)') || block.querySelector('input')).focus({preventScroll:true});
            block.scrollIntoView({block:'center'});
            return;
        }
        const key = event.target.dataset.replace;
        if (!key) return;
        blocks.find(b => b.dataset.key === key).querySelector('.skip').checked = true;
        plan();
    };
    plan();
})();
