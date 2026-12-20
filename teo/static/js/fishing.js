(() => {
    const rows = [...document.querySelectorAll('.fish-row')];
    const search = document.getElementById('search');
    const eligible = document.getElementById('eligible');
    const requested = new URLSearchParams(location.search).get('fish');
    let selected = requested || rows[0]?.dataset.id;
    function refresh() {
        const query = search.value.toLowerCase().trim();
        for (const row of rows) {
            row.hidden = !row.dataset.search.toLowerCase().includes(query) ||
                (eligible.checked && row.dataset.eligible !== '1');
        }
        const matches = rows.filter(row => !row.hidden);
        if (!matches.some(row => row.dataset.id === selected)) {
            selected = matches[0]?.dataset.id;
        }
        document.getElementById('count').textContent = matches.length + ' of ' + rows.length + ' species';
        document.getElementById('empty').hidden = matches.length > 0;
        for (const row of rows) {
            const active = row.dataset.id === selected;
            row.classList.toggle('active', active);
            row.setAttribute('aria-pressed', String(active));
            document.getElementById('fish-' + row.dataset.id).hidden = !active;
        }
    }
    rows.forEach(row => row.addEventListener('click', () => {
        selected = row.dataset.id;
        refresh();
    }));
    search.addEventListener('input', refresh);
    eligible.addEventListener('change', refresh);
    refresh();
    if (requested) {
        const active = document.querySelector('.fish-row.active');
        if (active?.dataset.id === requested) {
            active.scrollIntoView({block: 'nearest'});
            document.getElementById('fish-' + requested).scrollIntoView({block: 'nearest'});
        }
    }
})();
