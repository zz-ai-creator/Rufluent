// Include the demo's visible event history in the same viewport as the controls.
// Use actual event payloads, including requests rejected by a controlled field.
async function observeStatus(page, radio) {
  return page.evaluate(isRadio => {
    const root = document.querySelector('.fui-FluentProvider')
    let line = root.querySelector('#choice-history')
    if (!line) {
      line = document.createElement('span')
      line.id = 'choice-history'
      root.appendChild(line)
    }
    if (isRadio) {
      const size = root.querySelector('input[name="size"]:checked').value
      const rejected = window.events.filter(([name, value]) => name === 'mode' && value === 'edit').length
      const values = window.events.map(([,value]) => ' ' + value).join('')
      line.textContent = size + ' ' + rejected + values + '|end'
    } else {
      const updates = root.querySelector('input[type="checkbox"]').checked
      const log = window.events.map(([name, checked]) =>
        (name === 'Locked' ? (checked ? 'T' : 'F') : '') + (checked ? '+' : '-')).join('')
      line.textContent = 'Updates ' + updates + ' ' + log + '|end'
    }
    const {x, y, width, height} = line.getBoundingClientRect()
    return {text: line.textContent, x, y, width, height}
  }, radio)
}
module.exports = {observeStatus}
