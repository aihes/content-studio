const normalize = (value = '') => String(value).toLowerCase().replaceAll('_', '-').trim();

export function classifyLicense({license = '', provider = '', commercialUse, modificationAllowed, attributionRequired} = {}) {
  const value = normalize(license);
  const source = normalize(provider);
  if (['giphy', 'adobe-stock', 'shutterstock'].includes(source)) return 'preview_only';
  if (commercialUse === false || /(^|-)nc($|-)|noncommercial|editorial|unknown/.test(value)) return 'preview_only';
  if (value === 'cc0' || /creativecommons\.org\/publicdomain\/zero|public domain|pexels license|pixabay content license|unsplash license/.test(value)) return 'usable';
  if (/cc-by|by-sa|attribution/.test(value) || attributionRequired || modificationAllowed === false) return 'conditional';
  return 'preview_only';
}

export function licenseFlags(license = '') {
  const value = normalize(license);
  return {
    attributionRequired: /cc-by|by-sa|attribution/.test(value),
    commercialUse: !/(^|-)nc($|-)|noncommercial|editorial/.test(value),
    modificationAllowed: !/no-derivatives|(^|-)nd($|-)/.test(value),
  };
}
