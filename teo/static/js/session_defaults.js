(() => {
    const key = 'teo.session.defaults.v1';
    const fallback = {minutes:60, goal:'Balanced', repeat:true};
    const byId = id => document.getElementById(id);
    const status = byId('defaults-status');
    const load = byId('use-defaults');

    function read() {
        const raw = localStorage.getItem(key);
        if (raw === null) return fallback;
        const value = JSON.parse(raw);
        if (!Number.isInteger(value.minutes) || value.minutes < 1 || value.minutes > 480 ||
            ![...document.querySelector('#default-goal, #session [name=goal]').options]
                .some(o => o.value === value.goal) || typeof value.repeat !== 'boolean') {
            throw new Error('Invalid defaults');
        }
        return value;
    }

    function connect(apply, protectedState, collect, onSaved) {
        let last;
        function refresh(force = false, initial = false) {
            try {
                const value = read();
                const fingerprint = JSON.stringify(value);
                if (!force && fingerprint === last) return;
                last = fingerprint;
                if (!initial && !force && protectedState()) {
                    load.hidden = false;
                    status.textContent = 'New defaults available · ' + value.minutes + ' min · ' +
                        value.goal + ' · repeats ' + (value.repeat ? 'on' : 'off') +
                        '. Your current choices are unchanged.';
                    return;
                }
                apply(value, initial);
                load.hidden = true;
                status.textContent = initial ? '' : 'Saved defaults applied.';
            } catch {
                status.textContent = 'Unable to load defaults in this browser.';
            }
        }
        refresh(false, true);
        load.onclick = () => refresh(true);
        window.addEventListener('storage', event => {
            if (event.key === key || event.key === null) refresh();
        });
        window.addEventListener('pageshow', event => { if (event.persisted) refresh(); });
        if (collect) byId('save-defaults').onclick = () => {
            const value = collect();
            if (!value) {
                status.textContent = 'Choose a session length between 1 and 480 whole minutes.';
                return;
            }
            try {
                const raw = JSON.stringify(value);
                localStorage.setItem(key, raw);
                last = raw;
                load.hidden = true;
                status.textContent = 'Saved for Planner and Dashboard in this browser.';
                dirty = false;
            } catch {
                status.textContent = 'Unable to save. Check browser storage permissions.';
                return;
            }
            if (onSaved) onSaved();
        };
    }

    let dirty = false;
    const duration = byId('duration');
    if (!duration) {
        window.connectSessionDefaults = connect;
        return;
    }
    const goal = byId('default-goal');
    const repeat = byId('default-repeat');
    byId('defaults').oninput = () => {
        dirty = true;
        if (load.hidden) status.textContent = 'Unsaved changes';
    };
    connect(value => {
        duration.value = value.minutes;
        goal.value = value.goal;
        repeat.checked = value.repeat;
        dirty = false;
    }, () => dirty, () => duration.reportValidity() ?
        {minutes:duration.valueAsNumber, goal:goal.value, repeat:repeat.checked} : null);
})();
