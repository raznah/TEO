(() => {
    const form = document.getElementById('interests');
    const notice = document.getElementById('notice');
    async function send(data) {
        const response = await fetch(location.pathname, {
            method: 'POST', headers: {'Content-Type': 'application/json', 'X-TEO': 'wallet'},
            body: JSON.stringify(data)
        });
        if (!response.ok) throw new Error();
        return response.text();
    }
    if (form) {
        document.getElementById('neutral').onclick = () => {
            for (const select of form.querySelectorAll('select')) select.value = '';
            notice.textContent = 'Save to reset your preferences.';
        };
        form.onsubmit = async event => {
            event.preventDefault();
            try {
                await send(Object.fromEntries(new FormData(form)));
                location.assign('/activities');
            } catch {
                notice.textContent = 'Preferences were not saved. Please try again.';
            }
        };
    } else {
        window.addEventListener('pageshow', async () => {
            let access = [];
            try {
                const stored = JSON.parse(localStorage.getItem('teo.wallet.content.v1') || '[]');
                if (Array.isArray(stored)) access = stored;
            } catch {
                notice.textContent = 'Could not read content settings. Showing core activities only.';
            }
            const list = document.getElementById('catalogue');
            list.textContent = 'Checking preferences…';
            try {
                list.innerHTML = await send(access);
                const picks = list.querySelectorAll('[data-pick]');
                let current = 0;
                list.querySelector('#another')?.addEventListener('click', () => {
                    picks[current].hidden = true;
                    current = (current + 1) % picks.length;
                    picks[current].hidden = false;
                });
            } catch {
                list.textContent = 'Could not load suggestions. Reload to try again.';
            }
        });
    }
})();
