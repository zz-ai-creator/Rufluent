const assert = require('node:assert/strict')
const fs = require('node:fs')
const {webLightTheme, webDarkTheme} = require('@fluentui/react-components')
const provider = fs.readFileSync('../../crates/rufluent/src/provider.css', 'utf8')
const declared = new Set([...provider.matchAll(/--([\w-]+):/g)].map(match => match[1]))

// Keep the upstream token name so nested providers and live changes work.
// Without a provider, retain the two web defaults used by the original palettes.
module.exports = function paletteToken(name) {
  const light = webLightTheme[name], dark = webDarkTheme[name]
  assert(light && dark, name)
  assert(declared.has(name), 'Missing provider token: ' + name)
  const fallback = light === dark ? light : `light-dark(${light},${dark})`
  return `var(--${name}, ${fallback})`
}
