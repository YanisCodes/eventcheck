/** Génère un fichier .ics (iCalendar, RFC 5545) pour ajouter l'événement à un agenda. */

const toIcsDate = (iso) =>
  new Date(iso)
    .toISOString()
    .replace(/[-:]/g, '')
    .replace(/\.\d{3}/, '')

const escapeIcs = (text = '') =>
  text.replace(/\\/g, '\\\\').replace(/\n/g, '\\n').replace(/,/g, '\\,').replace(/;/g, '\\;')

export function buildIcs(ticket, url) {
  return [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//EventCheck//Billetterie//FR',
    'CALSCALE:GREGORIAN',
    'BEGIN:VEVENT',
    `UID:${ticket.code}@eventcheck`,
    `DTSTAMP:${toIcsDate(new Date().toISOString())}`,
    `DTSTART:${toIcsDate(ticket.event.starts_at)}`,
    `DTEND:${toIcsDate(ticket.event.ends_at)}`,
    `SUMMARY:${escapeIcs(ticket.event.title)}`,
    `LOCATION:${escapeIcs(ticket.event.location_name)}`,
    `DESCRIPTION:${escapeIcs(`Billet ${ticket.category.label} — ${url}`)}`,
    'BEGIN:VALARM',
    'TRIGGER:-PT1H',
    'ACTION:DISPLAY',
    'DESCRIPTION:Rappel EventCheck',
    'END:VALARM',
    'END:VEVENT',
    'END:VCALENDAR',
  ].join('\r\n')
}

export function downloadFile(content, filename, type) {
  const blob = content instanceof Blob ? content : new Blob([content], { type })
  const href = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = href
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(href), 1000)
}
