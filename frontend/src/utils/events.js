export function publicCategories(event) {
  return event.categories.filter((c) => c.type !== 'STAFF')
}
