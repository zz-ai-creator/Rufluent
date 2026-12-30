// Run from tools/reference with the locked install.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const React = require('react')
const {renderToStaticMarkup} = require('react-dom/server')
const {ProhibitedFilled} = require('@fluentui/react-icons')
const kit = process.argv[2] || '../../crates/rufluent'
const root = './node_modules/@fluentui/react-swatch-picker'
assert.equal(require(root+'/package.json').version,'9.6.4')
assert.deepEqual(fs.readFileSync(kit+'/licenses/react-swatch-picker.txt'),fs.readFileSync(root+'/LICENSE'))
assert.equal(require('./node_modules/@fluentui/react-icons/package.json').version,'2.0.344')
assert.match(fs.readFileSync(kit+'/licenses/fluent-icons.txt','utf8'), /MIT License/)
const source = fs.readFileSync(kit+'/src/RColorSwatch.rv','utf8')
const expected = renderToStaticMarkup(React.createElement(ProhibitedFilled))
for (const pattern of [/viewBox="[^"]+"/g, / d="[^"]+"/g]) {
  assert.equal(source.match(pattern)?.length,1)
  assert.deepEqual(source.match(pattern),expected.match(pattern))
}
