const localeLinks = new Map(Array.from(document.querySelectorAll('[data-locale]'), link => [link.dataset.locale.toLowerCase(), link]));

function preferredSupportLocale(preferredLanguages, supported) {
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

const requested = new URLSearchParams(location.search).get('lang')?.toLowerCase();
const { lang, dataset } = document.documentElement;
const currentLocale = lang.toLowerCase();
const languages = navigator.languages || [navigator.language];
const family = dataset.supportFamily;
const candidates = family ? languages.filter(code => code.toLowerCase().split(/[-_]/, 1)[0] === family) : languages;
const preferred = family && candidates.length === 0 ? currentLocale : preferredSupportLocale(candidates, localeLinks);
const match = localeLinks.has(requested) ? requested : preferred;
const selectedLink = match !== currentLocale ? localeLinks.get(match) : undefined;
const destination = new URL(selectedLink?.href || location.href);
if (destination.hostname === 'apportico.com' && destination.protocol === 'http:') {
  destination.protocol = 'https:';
}
if (destination.href !== location.href) {
  location.replace(destination.href);
}
