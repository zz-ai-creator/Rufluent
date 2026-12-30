// Read actual activation events immediately before capturing the same viewport.
async function buttonHistory(page, separator) {
  return page.evaluate(separator => {
    const provider = document.querySelector('.fui-FluentProvider')
    provider.style.minHeight = '100vh'
    provider.style.boxSizing = 'border-box'
    let label = provider.querySelector('#button-history')
    if (!label) {
      label = document.createElement('span')
      label.id = 'button-history'
      label.style.alignSelf = 'flex-start'
      provider.appendChild(label)
    }
    label.textContent = 'Events ' + window.events.join(separator) + '.'
    const {x, y, width, height} = label.getBoundingClientRect()
    return {text: label.textContent, x, y, width, height}
  }, separator)
}
module.exports = {buttonHistory}
