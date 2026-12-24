(() => {
    const groups = [...document.querySelectorAll('.group')];
    const query = document.getElementById('query');
    const kind = document.getElementById('kind');
    const schedule = [...document.getElementById('schedule').content.children].map(node => ({
        node, starts:node.dataset.starts.split(',').map(Number), text:node.textContent.toLowerCase()
    }));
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
        const search = query.value.trim().toLowerCase();
        const slots = [];
        schedule.forEach(({node, starts, text}, index) => {
            if ((kind.value && node.dataset.kind !== kind.value) || !text.includes(search)) return;
            const times = starts.map(m => midnight + m * 60);
            const next = times.findIndex(t => t > now);
            const last = next === 0 ? times.at(-1) - day : times[next < 0 ? times.length - 1 : next - 1];
            const start = next < 0 ? times[0] + day : times[next];
            if (now - last < 600) slots.push({node, index, at:last, group:0});
            slots.push({node, index, at:start, group:start - now <= 900 ? 1 : 2});
        });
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
        document.querySelectorAll('.rows b').forEach((clock,i) => {
            const delta = slots[i].at - now;
            clock.textContent = delta > 0 ? 'In ' + duration(delta) : duration(-delta) + ' ago';
        });
    }
    query.addEventListener('input', tick);
    kind.addEventListener('change', tick);
    window.addEventListener('pageshow', tick);
    document.addEventListener('visibilitychange', tick);
    tick();
    setInterval(tick, 1000);
})();
