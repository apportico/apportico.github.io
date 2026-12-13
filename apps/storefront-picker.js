const picker = document.querySelector('[data-storefront-app]');

if (picker) {
    const select = picker.querySelector('select');
    const link = picker.querySelector('a');
    const status = picker.querySelector('[role="status"]');
    const appId = picker.dataset.storefrontApp;
    let loading = false;

    select.addEventListener('change', () => {
        const storefront = select.value;
        if (storefront) {
            link.href = `https://apps.apple.com/${storefront}/app/id${appId}`;
        } else {
            link.removeAttribute('href');
        }
        link.hidden = !storefront;
    });

    picker.addEventListener('toggle', async () => {
        if (!picker.open || !select.disabled || loading) return;

        loading = true;
        status.textContent = 'Loading storefronts…';
        try {
            const response = await fetch('/apps/storefronts.json');
            if (!response.ok) throw new Error('Storefront lookup failed');
            const { apps, territories } = await response.json();
            if (!Array.isArray(apps[appId])) throw new Error('Missing app availability');
            const excluded = new Set(apps[appId]);
            const allowed = Object.entries(territories)
                .filter(([code]) => !excluded.has(code))
                .sort(([, first], [, second]) => first.localeCompare(second, 'en'));

            select.length = 1;
            for (const [code, name] of allowed) {
                select.add(new Option(name, code));
            }
            status.textContent = '';
            select.disabled = false;
        } catch {
            status.textContent = 'Storefront choices could not load. Use the main App Store link.';
        } finally {
            loading = false;
        }
    });
}
