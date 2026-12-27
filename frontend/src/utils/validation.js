/** Validations côté client (miroir des schémas Pydantic du backend). `t` = fonction de traduction. */

export function safeNext(next, fallback) {
  // Uniquement des chemins internes (évite les redirections ouvertes)
  return next && next.startsWith('/') && !next.startsWith('//') ? next : fallback
}

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export function validateRegister({ full_name, email, password }, t) {
  const errors = {}
  if (full_name.trim().length < 2) errors.full_name = t('validation.nameShort')
  if (!EMAIL_RE.test(email.trim())) errors.email = t('validation.emailInvalid')
  if (password.length < 8) errors.password = t('validation.pwdMin')
  else if (password.length > 72) errors.password = t('validation.pwdMax')
  else if (!/\d/.test(password) || !/[a-zA-Z]/.test(password))
    errors.password = t('validation.pwdMix')
  return errors
}

export function validateEvent(form, isEdit, t) {
  const errors = {}
  if (form.title.trim().length < 3) errors.title = t('validation.titleMin')
  if (form.location_name.trim().length < 2) errors.location_name = t('validation.placeRequired')
  const start = new Date(form.starts_at)
  const end = new Date(form.ends_at)
  if (Number.isNaN(start.getTime())) errors.starts_at = t('validation.dateInvalid')
  else if (!isEdit && start <= new Date()) errors.starts_at = t('validation.dateFuture')
  if (Number.isNaN(end.getTime()) || end <= start) errors.ends_at = t('validation.endAfter')

  const lat = form.latitude === '' ? null : Number(form.latitude)
  const lon = form.longitude === '' ? null : Number(form.longitude)
  if ((lat === null) !== (lon === null)) errors.latitude = t('validation.latLon')
  if (lat !== null && (Number.isNaN(lat) || lat < -90 || lat > 90))
    errors.latitude = t('validation.invalid')
  if (lon !== null && (Number.isNaN(lon) || lon < -180 || lon > 180))
    errors.longitude = t('validation.invalid')
  if (form.is_outdoor && lat === null) errors.latitude = t('validation.gps')

  const enabled = Object.entries(form.categories).filter(([, c]) => c.enabled)
  if (!enabled.length) errors.categories = t('validation.oneCategory')
  for (const [type, c] of enabled) {
    const cat = t(`cat.${type}`)
    const quota = Number(c.quota)
    if (!Number.isInteger(quota) || quota < 1 || quota > 10000)
      errors.categories = t('validation.quotaRange', { cat })
    else if (c.sold && quota < c.sold)
      errors.categories = t('validation.alreadySold', { cat, n: c.sold })
    if (c.price === '' || Number.isNaN(Number(c.price)) || Number(c.price) < 0)
      errors.categories = t('validation.price', { cat })
  }
  return errors
}
