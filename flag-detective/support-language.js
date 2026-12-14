const localeLinks = new Map(Array.from(document.querySelectorAll('[data-locale]'), link => [link.dataset.locale.toLowerCase(), link]));

function flagSupportLocale(preferredLanguages, supported) {
  for (const language of preferredLanguages) {
    let locale;
    try {
      locale = new Intl.Locale(language.replaceAll('_', '-'));
    } catch {
      continue;
    }
    const exact = locale.baseName.toLowerCase();
    if (supported.has(exact)) return exact;

    const { language: code, region, script } = locale;
    if (code === 'zh') {
      const traditional = script === 'Hant' || (!script && ['HK', 'MO', 'TW'].includes(region));
      return traditional ? 'zh-hant' : 'zh-hans';
    }
    if (code === 'pt') return region === 'PT' ? 'pt-pt' : 'pt-br';
    if (code === 'fr') return region === 'CA' ? 'fr-ca' : 'fr-fr';
    if (code === 'es') return region && region !== 'ES' ? 'es-mx' : 'es-es';
    if (code === 'nb') return 'no';
    if (supported.has(code)) return code;
    const regional = [...supported.keys()].find(candidate => candidate.startsWith(`${code}-`));
    if (regional) return code === 'en' ? 'en-us' : regional;
  }
  return 'en-us';
}

const match = flagSupportLocale(navigator.languages || [navigator.language], localeLinks);
if (match !== 'en-us' && localeLinks.has(match)) {
  location.replace(localeLinks.get(match).href);
}
