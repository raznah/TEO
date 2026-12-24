// Only the opaque job reference travels with this tab. The local app owns the work.
window.accountJob = (() => {
    const key = 'teo.refresh.job';
    let generation = 0;
    function current() {
        try { return sessionStorage.getItem(key); } catch { return null; }
    }
    function stop() { generation++; }
    window.addEventListener('pagehide', stop);
    async function follow(update, selection) {
        const run = ++generation;
        let token = current();
        let start = false;
        if (!token && selection) {
            token = Array.from(crypto.getRandomValues(new Uint8Array(16)),
                n => n.toString(16).padStart(2,'0')).join('');
            sessionStorage.setItem(key, token);
            start = true;
        }
        let attempts = 0;
        while (token && generation === run && token === current()) {
            let response, job;
            try {
                response = await fetch('/wallet/background', {
                    method:'POST', credentials:'omit', cache:'no-store', redirect:'error', keepalive:start,
                    headers:{'Content-Type':'application/json','X-TEO':'wallet'},
                    body:JSON.stringify(start ? {...selection, token, start:true} : {token})
                });
                job = await response.json();
            } catch {
                if (++attempts > 3) throw Error('Connection interrupted. Reload to resume checking.');
                await new Promise(resolve => setTimeout(resolve, 750));
                continue;
            }
            if (generation !== run || token !== current()) return;
            start = false;
            if (!response.ok) {
                sessionStorage.removeItem(key);
                throw Error(job.error || 'Unable to refresh.');
            }
            update(job);
            if (job.done) {
                if (job.review) {
                    sessionStorage.setItem('teo.inventory.sources.v1', JSON.stringify(job.sources));
                    sessionStorage.setItem('teo.inventory.review.v1', JSON.stringify({review:job.review, finder:true}));
                }
                if (job.ticket) sessionStorage.setItem('teo.wallet.ticket', job.ticket);
                sessionStorage.removeItem(key);
                return job;
            }
            await new Promise(resolve => setTimeout(resolve, 500));
        }
    }
    return {current, follow, stop};
})();
